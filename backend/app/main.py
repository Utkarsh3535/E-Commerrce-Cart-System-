from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response, Cookie
import os
import secrets
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.ai import price_sensitivity, recommend_from_cart, upsell_suggestions
from app.catalog import (get_product, list_products, usd_to_inr, base_product_id, selected_size, category_label,
                         product_image_svg, CLOTHING_SIZES, SHOE_SIZES, SLIPPER_SIZES, ALL_SIZE_OPTIONS,
                         all_managed_products, update_product, add_product, delete_custom_product, adjust_stock, is_custom,
                         upload_path, SIZE_PRESETS)
from app.pricing import compute_pricing
from app.schemas import (
    CartItemInput,
    CartItemUpdateInput,
    CartMutationResult,
    CartView,
    CheckoutRequest,
    CheckoutResponse,
    PriceSensitivityResponse,
    RecommendationsResponse,
    UpsellResponse,
)
from app.storage import build_cart_store, UserStore, OrderStore


APP_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = APP_ROOT / "frontend"


app = FastAPI(title="E-commerce Cart System")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


templates = Jinja2Templates(
    directory=str(FRONTEND_DIR / "templates")
)

templates.env.globals["category_label"] = category_label
templates.env.globals["inr"] = lambda usd: usd_to_inr(usd)


def _money(usd) -> str:
    """Price exactly as the seller set it: 500 shows as 500, 499.5 shows as 499.50."""
    v = usd_to_inr(usd)
    return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"


templates.env.globals["money"] = _money

app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR / "static")),
    name="static"
)


store = build_cart_store()

# LOGIN / USER STORE
users = UserStore()
orders = OrderStore()

# SHOPKEEPER ACCOUNT. Created once at start-up. Change the defaults by setting SHOP_EMAIL / SHOP_PASSWORD
# (when SHOP_PASSWORD is set, the shopkeeper password is reset to it on every start).
SHOP_EMAIL = os.getenv("SHOP_EMAIL", "shop@everydaymarket.com")
SHOP_PASSWORD = os.getenv("SHOP_PASSWORD")
users.ensure_shopkeeper(SHOP_EMAIL, SHOP_PASSWORD or "shop@123", name="Shopkeeper",
                        reset_password=bool(SHOP_PASSWORD))

ORDER_STATUSES = ["Confirmed", "Packed", "Shipped", "Delivered", "Cancelled"]


def _shopkeeper(session_token):
    user = users.get_user_by_session(session_token)
    if not user:
        raise HTTPException(status_code=401, detail="Please log in as the shopkeeper")
    if user.role != "shopkeeper":
        raise HTTPException(status_code=403, detail="Shopkeeper access only")
    return user


METRICS = {
    "cart_add_success": 0,
    "checkout_fail_stock": 0,
    "checkout_ok": 0
}


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    code = str(exc)
    status = 409 if code == "CART_VERSION_MISMATCH" else 400
    return JSONResponse(status_code=status, content={"detail": code})


def _base_items(items_map: dict[str, int]) -> dict[str, int]:
    out: dict[str, int] = {}
    for key, qty in items_map.items():
        base = base_product_id(key)
        out[base] = out.get(base, 0) + qty
    return out


def _merge_carts(from_owner: str, to_owner: str) -> None:
    """Move items a visitor added as a guest into their account cart after login."""
    guest = store.get(from_owner)
    for key, qty in list(guest.items_map.items()):
        product = get_product(key)
        if not product or qty <= 0:
            continue
        have = store.get(to_owner).items_map.get(key, 0)
        take = min(qty, max(product.available_quantity - have, 0))
        if take > 0:
            store.upsert_item(to_owner, key, take, mode="increment",
                              idempotency_key=None, expected_version=None)
        store.remove_item(from_owner, key, idempotency_key=None, expected_version=None)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _owner(owner_id: str | None) -> str:
    return owner_id or "guest_default"


def _read_expected_version(header_value: str | None) -> int | None:

    if header_value is None:
        return None

    try:
        return int(header_value)

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid X-Cart-Version header"
        ) from exc


def _cart_view(
    owner_id: str,
    *,
    discount_codes: list[str] | None = None,
    estimated: bool = True
) -> CartView:

    state = store.get(owner_id)

    enriched = []
    priced_items = []

    for pid, qty in state.items_map.items():

        product = get_product(pid)

        if not product:
            continue

        priced_items.append((product, qty))

        size = selected_size(pid)
        enriched.append(
            {
                "productId": pid,
                "baseProductId": product.product_id,
                "brand": product.brand,
                "size": size,
                "quantity": qty,
                "name": f"{product.name} (Size {size})" if size else product.name,
                "imageUrl": product.image_url,
                "unitPrice": {
                    "currency": "INR",
                    "amount": usd_to_inr(product.price_usd)
                },
                "lineTotal": {
                    "currency": "INR",
                    "amount": round(
                        usd_to_inr(product.price_usd) * qty,
                        2
                    )
                },
                "inStock": product.in_stock,
                "availableQuantity": product.available_quantity,
            }
        )

    pricing = compute_pricing(
        priced_items,
        discount_codes=discount_codes or []
    )

    # AI operates on base product IDs, while the cart keeps size-specific keys.
    ai_items_map: dict[str, int] = {}
    for cart_key, quantity in state.items_map.items():
        base_id = base_product_id(cart_key)
        ai_items_map[base_id] = ai_items_map.get(base_id, 0) + quantity
    rec = recommend_from_cart(ai_items_map)

    ups = upsell_suggestions(ai_items_map)

    sens = price_sensitivity(
        ai_items_map,
        pricing.subtotal / 85.0,
        (
            pricing.discount / pricing.subtotal
            if pricing.subtotal
            else 0.0
        )
    )

    return CartView(

        cartId=state.cart_id,

        ownerId=owner_id,

        currency="INR",

        items=enriched,

        itemsMap=state.items_map,

        cartVersion=state.version,

        updatedAt=state.updated_at,

        pricing={

            "subtotal": {
                "currency": "INR",
                "amount": pricing.subtotal
            },

            "discount": {
                "currency": "INR",
                "amount": pricing.discount
            },

            "tax": {
                "currency": "INR",
                "amount": pricing.tax
            },

            "shipping": {
                "currency": "INR",
                "amount": pricing.shipping
            },

            "grandTotal": {
                "currency": "INR",
                "amount": pricing.grand_total
            },

            "isEstimated": estimated,

            "appliedDiscountCodes":
                pricing.applied_discount_codes,
        },

        ai={

            "recommendations":
                rec["recommendations"],

            "upsell":
                ups["suggestions"],

            "priceSensitivity": {

                "buyProbability":
                    sens["buyProbability"],

                "segment":
                    sens["segment"],
            },

            "isCached":
                rec.get("isCached", False),
        },
    )


# =========================================================
# PAGE ROUTES
# =========================================================


@app.get("/", response_class=HTMLResponse)
def product_list_page(request: Request):

    products = list_products()

    return templates.TemplateResponse(
        request,
        "product_list.html",
        {
            "products": products,
            "categories": sorted({p.category for p in products}),
            "brands": sorted({p.brand for p in products}),
            "sizes": list(CLOTHING_SIZES),
            "shoe_sizes": list(SHOE_SIZES),
            "slipper_sizes": list(SLIPPER_SIZES),
        }
    )


@app.get("/product-image/{product_id}.svg")
def product_image(product_id: str):
    svg = product_image_svg(product_id)
    if svg is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=3600"},
    )


def _product_json(p) -> dict:
    return {
        "productId": p.product_id,
        "name": p.name,
        "brand": p.brand,
        "category": p.category,
        "categoryLabel": category_label(p.category),
        "price": usd_to_inr(p.price_usd),
        "imageUrl": p.image_url,
        "inStock": p.in_stock,
        "availableQuantity": p.available_quantity,
        "sizes": list(p.sizes),
        "fit": p.fit,
        "color": p.color,
        "rating": p.rating,
        "reviewCount": p.review_count,
    }


@app.get("/api/products")
def api_products():
    return {"products": [_product_json(p) for p in list_products()]}


@app.get("/product/{product_id}", response_class=HTMLResponse)
def product_detail_page(request: Request, product_id: str):

    product = get_product(product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    same_type = [
        p for p in list_products()
        if p.kind == product.kind and p.product_id != product.product_id
    ]
    same_cat = [
        p for p in list_products()
        if p.category == product.category
        and p.product_id != product.product_id
        and p not in same_type
    ]
    related = (same_type + same_cat)[:4]

    return templates.TemplateResponse(
        request,
        "product_detail.html",
        {
            "product": product,
            "related": related,
            "price_inr": usd_to_inr(product.price_usd),
        }
    )


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):

    return templates.TemplateResponse(
        request,
        "login.html",
        {}
    )


@app.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request):

    return templates.TemplateResponse(
        request,
        "signup.html",
        {}
    )


@app.get("/cart", response_class=HTMLResponse)
def cart_page(request: Request):

    return templates.TemplateResponse(
        request,
        "cart.html",
        {}
    )


@app.get("/checkout", response_class=HTMLResponse)
def checkout_page(request: Request):

    return templates.TemplateResponse(
        request,
        "checkout.html",
        {}
    )


@app.get("/orders", response_class=HTMLResponse)
def orders_page(request: Request):

    return templates.TemplateResponse(
        request,
        "orders.html",
        {}
    )


# =========================================================
# SELLER CENTRE  (separate look for the shopkeeper)
# =========================================================


@app.get("/seller/login", response_class=HTMLResponse)
def seller_login_page(request: Request, session_token: str | None = Cookie(default=None)):
    user = users.get_user_by_session(session_token)
    if user and user.role == "shopkeeper":
        return RedirectResponse("/seller", status_code=303)
    return templates.TemplateResponse(request, "seller_login.html", {})


@app.get("/seller/signup", response_class=HTMLResponse)
def seller_signup_page(request: Request, session_token: str | None = Cookie(default=None)):
    user = users.get_user_by_session(session_token)
    if user and user.role == "shopkeeper":
        return RedirectResponse("/seller", status_code=303)
    return templates.TemplateResponse(request, "seller_signup.html", {})


@app.get("/seller", response_class=HTMLResponse)
def seller_page(request: Request, session_token: str | None = Cookie(default=None)):
    user = users.get_user_by_session(session_token)
    if not user or user.role != "shopkeeper":
        return RedirectResponse("/seller/login", status_code=303)
    return templates.TemplateResponse(request, "seller.html", {"seller_name": user.shop_name or user.name, "size_presets": list(SIZE_PRESETS)})


@app.get("/shopkeeper")
def shopkeeper_redirect():
    return RedirectResponse("/seller", status_code=307)


@app.get("/uploads/{filename}")
def uploaded_picture(filename: str):
    path = upload_path(filename)
    if path is None:
        raise HTTPException(status_code=404, detail="Picture not found")
    return FileResponse(path)


# =========================================================
# LOGIN / SIGNUP SYSTEM
# =========================================================


@app.post("/signup")
def signup(payload: dict):

    name = str(payload.get("name", "")).strip()

    email = str(payload.get("email", "")).strip()

    password = str(payload.get("password", ""))


    if not name:
        raise HTTPException(
            status_code=400,
            detail="Name is required"
        )


    if not email:
        raise HTTPException(
            status_code=400,
            detail="Email is required"
        )


    if not password:
        raise HTTPException(
            status_code=400,
            detail="Password is required"
        )


    if len(password) < 4:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 4 characters"
        )


    try:

        user = users.create_user(
            name,
            email,
            password
        )

        return {
            "success": True,
            "message": "Account created successfully",
            "user": {
                "user_id": user.user_id,
                "name": user.name,
                "email": user.email
            }
        }

    except ValueError as exc:

        if str(exc) == "EMAIL_ALREADY_EXISTS":

            raise HTTPException(
                status_code=409,
                detail="Email already exists"
            )

        raise HTTPException(
            status_code=400,
            detail="Could not create account"
        )


@app.post("/seller/signup")
def seller_signup(payload: dict, response: Response):
    name = str(payload.get("name", "")).strip()
    shop_name = str(payload.get("shopName", "")).strip()
    email = str(payload.get("email", "")).strip()
    password = str(payload.get("password", ""))

    if not name:
        raise HTTPException(status_code=400, detail="Your name is required")
    if not shop_name:
        raise HTTPException(status_code=400, detail="Shop name is required")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Enter a valid email address")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    try:
        user = users.create_user(name, email, password, role="shopkeeper", shop_name=shop_name)
    except ValueError as exc:
        if str(exc) == "EMAIL_ALREADY_EXISTS":
            raise HTTPException(status_code=409, detail="This email is already registered")
        raise HTTPException(status_code=400, detail="Could not create seller account")

    # sign the new seller straight in
    result = users.login(email, password)
    if result:
        response.set_cookie(key="session_token", value=result[1], httponly=True,
                            samesite="lax", max_age=60 * 60 * 24 * 7)
    return {
        "success": True,
        "message": "Seller account created",
        "user": {"user_id": user.user_id, "name": user.name, "email": user.email,
                 "role": user.role, "shop_name": user.shop_name},
    }


@app.post("/login")
def login(payload: dict, response: Response):

    email = str(payload.get("email", "")).strip()

    password = str(payload.get("password", ""))


    if not email or not password:

        raise HTTPException(
            status_code=400,
            detail="Email and password are required"
        )


    result = users.login(
        email,
        password
    )


    if not result:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )


    user, session_token = result

    guest_id = str(payload.get("guestId", "")).strip()
    if guest_id and guest_id != user.user_id and guest_id.startswith("guest_"):
        _merge_carts(guest_id, user.user_id)


    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7
    )


    return {
        "success": True,
        "message": "Login successful",
        "user": {
            "user_id": user.user_id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    }


@app.post("/logout")
def logout(
    response: Response,
    session_token: str | None = Cookie(default=None)
):

    users.logout(session_token)

    response.delete_cookie(
        key="session_token"
    )

    return {
        "success": True,
        "message": "Logged out successfully"
    }


@app.get("/api/me")
def current_user(
    session_token: str | None = Cookie(default=None)
):

    user = users.get_user_by_session(
        session_token
    )


    if not user:

        raise HTTPException(
            status_code=401,
            detail="Not logged in"
        )


    return {
        "user_id": user.user_id,
        "name": user.name,
        "email": user.email,
        "role": user.role
    }


# =========================================================
# BASIC API
# =========================================================


@app.get("/health")
def health():

    return {
        "ok": True
    }


@app.get("/metrics")
def metrics():

    return METRICS


# =========================================================
# CART
# =========================================================


@app.post(
    "/cart/items",
    response_model=CartMutationResult
)
def add_item(
    payload: CartItemInput,
    ownerId: str | None = Query(default=None),
    idempotency_key: str | None = Header(
        default=None,
        alias="Idempotency-Key"
    ),
    cart_version: str | None = Header(
        default=None,
        alias="X-Cart-Version"
    ),
):

    owner_id = _owner(ownerId)

    product = get_product(
        payload.productId
    )


    if not product:

        raise HTTPException(
            status_code=404,
            detail="PRODUCT_NOT_FOUND"
        )


    if not product.in_stock:

        raise HTTPException(
            status_code=409,
            detail="OUT_OF_STOCK"
        )


    if payload.quantity > product.available_quantity:

        raise HTTPException(
            status_code=409,
            detail="Requested quantity exceeds available stock"
        )


    cart_product_id = product.product_id
    if product.sizes and not payload.size:
        raise HTTPException(status_code=400, detail="Please choose a size")
    if payload.size:
        if not product.sizes or payload.size not in product.sizes:
            raise HTTPException(status_code=400, detail="Invalid size for this product")
        cart_product_id = f"{product.product_id}::{payload.size}"

    already = store.get(owner_id).items_map.get(cart_product_id, 0)

    if already + payload.quantity > product.available_quantity:

        raise HTTPException(
            status_code=409,
            detail=f"Only {product.available_quantity} in stock (you already have {already} in your cart)"
        )

    state = store.upsert_item(

        owner_id,

        cart_product_id,

        payload.quantity,

        mode="increment",

        idempotency_key=idempotency_key,

        expected_version=
            _read_expected_version(cart_version),
    )


    METRICS["cart_add_success"] += 1


    return CartMutationResult(

        cartId=state.cart_id,

        cartVersion=state.version,

        updatedAt=state.updated_at
    )


@app.patch(
    "/cart/items/{product_id}",
    response_model=CartMutationResult
)
def update_quantity(

    product_id: str,

    payload: CartItemUpdateInput,

    ownerId: str | None = Query(default=None),

    idempotency_key: str | None = Header(
        default=None,
        alias="Idempotency-Key"
    ),

    cart_version: str | None = Header(
        default=None,
        alias="X-Cart-Version"
    ),
):

    owner_id = _owner(ownerId)

    product = get_product(product_id)


    if not product:

        raise HTTPException(
            status_code=404,
            detail="PRODUCT_NOT_FOUND"
        )


    if payload.quantity < 0:

        raise HTTPException(
            status_code=400,
            detail="INVALID_QUANTITY"
        )


    if payload.quantity == 0:

        state = store.remove_item(

            owner_id,

            product_id,

            idempotency_key=idempotency_key,

            expected_version=
                _read_expected_version(cart_version)
        )


        return CartMutationResult(

            cartId=state.cart_id,

            cartVersion=state.version,

            updatedAt=state.updated_at
        )


    if payload.quantity > product.available_quantity:

        raise HTTPException(
            status_code=409,
            detail="Requested quantity exceeds available stock"
        )


    state = store.upsert_item(

        owner_id,

        product_id,

        payload.quantity,

        mode="set",

        idempotency_key=idempotency_key,

        expected_version=
            _read_expected_version(cart_version),
    )


    return CartMutationResult(

        cartId=state.cart_id,

        cartVersion=state.version,

        updatedAt=state.updated_at
    )


@app.delete(
    "/cart/items/{product_id}",
    response_model=CartMutationResult
)
def remove_item(

    product_id: str,

    ownerId: str | None = Query(default=None),

    idempotency_key: str | None = Header(
        default=None,
        alias="Idempotency-Key"
    ),

    cart_version: str | None = Header(
        default=None,
        alias="X-Cart-Version"
    ),
):

    state = store.remove_item(

        _owner(ownerId),

        product_id,

        idempotency_key=idempotency_key,

        expected_version=
            _read_expected_version(cart_version)
    )


    return CartMutationResult(

        cartId=state.cart_id,

        cartVersion=state.version,

        updatedAt=state.updated_at
    )


@app.get(
    "/api/cart",
    response_model=CartView
)
def get_cart(
    ownerId: str | None = Query(default=None),
    codes: str | None = Query(default=None)
):

    return _cart_view(
        _owner(ownerId),
        discount_codes=[c for c in (codes or "").split(",") if c.strip()],
        estimated=True
    )


# =========================================================
# CHECKOUT
# =========================================================


@app.post(
    "/api/cart/checkout",
    response_model=CheckoutResponse
)
def checkout(

    payload: CheckoutRequest,

    ownerId: str | None = Query(default=None)
):

    owner_id = _owner(ownerId)

    state = store.get(owner_id)

    item_errors = []

    priced_items = []


    for pid, qty in state.items_map.items():

        product = get_product(pid)


        if not product:

            item_errors.append({

                "productId": pid,

                "reason":
                    "PRODUCT_NOT_FOUND",

                "message":
                    "Product no longer exists",

                "availableQuantity":
                    None
            })

            continue


        if qty <= 0:

            item_errors.append({

                "productId": pid,

                "reason":
                    "INVALID_QUANTITY",

                "message":
                    "Quantity must be > 0",

                "availableQuantity":
                    product.available_quantity
            })

            continue


        if (
            not product.in_stock
            or qty > product.available_quantity
        ):

            item_errors.append({

                "productId": pid,

                "reason":
                    "OUT_OF_STOCK",

                "message":
                    "Insufficient stock at checkout",

                "availableQuantity":
                    product.available_quantity
            })

            continue


        priced_items.append(
            (product, qty)
        )


    pricing = compute_pricing(

        priced_items,

        discount_codes=
            payload.discountCodes
    )


    if item_errors:

        METRICS[
            "checkout_fail_stock"
        ] += 1

    else:

        METRICS[
            "checkout_ok"
        ] += 1


    return CheckoutResponse(

        cartId=state.cart_id,

        cartVersion=state.version,

        pricing={

            "subtotal": {
                "currency": "INR",
                "amount": pricing.subtotal
            },

            "discount": {
                "currency": "INR",
                "amount": pricing.discount
            },

            "tax": {
                "currency": "INR",
                "amount": pricing.tax
            },

            "shipping": {
                "currency": "INR",
                "amount": pricing.shipping
            },

            "grandTotal": {
                "currency": "INR",
                "amount": pricing.grand_total
            },

            "isEstimated": False,

            "appliedDiscountCodes":
                pricing.applied_discount_codes,
        },

        itemErrors=item_errors,

        canProceedToPayment=
            len(item_errors) == 0,

        pricedAt=_now(),
    )


# =========================================================
# ORDERS
# =========================================================


@app.post("/api/orders")
def place_order(payload: dict, ownerId: str | None = Query(default=None)):

    owner_id = _owner(ownerId)
    state = store.get(owner_id)

    if not state.items_map:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    name = str(payload.get("name", "")).strip()
    phone = str(payload.get("phone", "")).strip()
    address = str(payload.get("address", "")).strip()
    city = str(payload.get("city", "")).strip()
    pincode = str(payload.get("pincode", "")).strip()
    payment = str(payload.get("paymentMethod", "cod")).strip().lower()

    if not name or not address or not city:
        raise HTTPException(status_code=400, detail="Please fill in name, address and city")
    if not (phone.isdigit() and len(phone) == 10):
        raise HTTPException(status_code=400, detail="Enter a valid 10-digit mobile number")
    if not (pincode.isdigit() and len(pincode) == 6):
        raise HTTPException(status_code=400, detail="Enter a valid 6-digit PIN code")
    if payment not in {"cod", "upi", "card"}:
        raise HTTPException(status_code=400, detail="Choose a payment method")

    codes = [str(c).strip().upper() for c in payload.get("discountCodes", []) if str(c).strip()]

    lines, priced, need = [], [], {}
    for key, qty in state.items_map.items():
        product = get_product(key)
        if not product or qty <= 0:
            raise HTTPException(status_code=409, detail=f"{key} is no longer available")
        need[product.product_id] = need.get(product.product_id, 0) + qty
        if not product.in_stock or need[product.product_id] > product.available_quantity:
            raise HTTPException(
                status_code=409,
                detail=f"{product.name}: only {product.available_quantity} left in stock",
            )
        size = selected_size(key)
        unit = usd_to_inr(product.price_usd)
        priced.append((product, qty))
        lines.append({
            "productId": key,
            "baseProductId": product.product_id,
            "name": product.name,
            "brand": product.brand,
            "size": size,
            "quantity": qty,
            "unitPrice": unit,
            "lineTotal": round(unit * qty, 2),
            "imageUrl": product.image_url,
        })

    pricing = compute_pricing(priced, discount_codes=codes)

    order = {
        "orderId": "ORD-" + secrets.token_hex(3).upper(),
        "ownerId": owner_id,
        "placedAt": _now().isoformat(),
        "status": "Confirmed",
        "sellerSeen": False,            # shows as a new-order notification in the Seller Centre
        "paymentMethod": payment,
        "shipping": {"name": name, "phone": phone, "address": address, "city": city, "pincode": pincode},
        "items": lines,
        "pricing": {
            "subtotal": pricing.subtotal,
            "discount": pricing.discount,
            "tax": pricing.tax,
            "shipping": pricing.shipping,
            "grandTotal": pricing.grand_total,
            "appliedDiscountCodes": pricing.applied_discount_codes,
        },
    }
    orders.add(order)
    for pid, units in need.items():
        adjust_stock(pid, -units)          # stock goes down when an order is placed

    # empty the cart now that the order is placed
    for key in list(state.items_map.keys()):
        store.remove_item(owner_id, key, idempotency_key=None, expected_version=None)

    METRICS["checkout_ok"] += 1
    return order


@app.get("/api/orders")
def list_orders(ownerId: str | None = Query(default=None)):
    return {"orders": orders.for_owner(_owner(ownerId))}


@app.get("/api/orders/{order_id}")
def get_order(order_id: str, ownerId: str | None = Query(default=None)):
    order = orders.get(order_id, _owner(ownerId))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


# =========================================================
# SHOPKEEPER API  (login as the shopkeeper account first)
# =========================================================


def _num(payload: dict, key: str, label: str):
    try:
        return float(payload[key])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=400, detail=f"Enter a valid {label}")


@app.get("/api/shop/summary")
def shop_summary(session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    all_orders = orders.all()
    live = [o for o in all_orders if o.get("status") != "Cancelled"]
    managed = all_managed_products()
    return {
        "orders": len(all_orders),
        "revenue": round(sum(o["pricing"]["grandTotal"] for o in live), 2),
        "byStatus": {st: sum(1 for o in all_orders if o.get("status") == st) for st in ORDER_STATUSES},
        "products": sum(1 for _, active in managed if active),
        "hidden": sum(1 for _, active in managed if not active),
        "lowStock": sum(1 for p, active in managed if active and p.available_quantity <= 5),
    }


@app.get("/api/shop/orders")
def shop_orders(session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    out = []
    for o in orders.all():
        owner = users.users.get(o.get("ownerId", ""))
        out.append({**o, "customerEmail": owner.email if owner else "guest"})
    return {"orders": out, "statuses": ORDER_STATUSES}


@app.get("/api/shop/notifications")
def shop_notifications(session_token: str | None = Cookie(default=None)):
    """Polled by the Seller Centre so new customer orders pop up without a page reload."""
    _shopkeeper(session_token)
    fresh = orders.unseen()
    return {
        "total": len(orders.orders),
        "unread": len(fresh),
        "latest": [
            {"orderId": o["orderId"], "name": o.get("shipping", {}).get("name", "Customer"),
             "items": sum(int(i.get("quantity", 0)) for i in o.get("items", [])),
             "total": o.get("pricing", {}).get("grandTotal", 0), "placedAt": o.get("placedAt")}
            for o in fresh[:5]
        ],
    }


@app.post("/api/shop/orders/seen")
def shop_orders_seen(session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    return {"cleared": orders.mark_all_seen()}


@app.post("/api/shop/orders/{order_id}/status")
def shop_set_status(order_id: str, payload: dict, session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    status = str(payload.get("status", "")).strip()
    if status not in ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Unknown status")
    order = orders.find(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    current = order.get("status")
    if current == "Cancelled":
        raise HTTPException(status_code=409, detail="A cancelled order cannot be changed")
    if status == "Cancelled" and current == "Delivered":
        raise HTTPException(status_code=409, detail="A delivered order cannot be cancelled")
    if status == current:
        return order
    if status == "Cancelled":
        for it in order.get("items", []):          # put the units back in stock
            adjust_stock(it.get("baseProductId", ""), int(it.get("quantity", 0)))
    return orders.set_status(order_id, status)


def _managed_json(p, active):
    return {
        "productId": p.product_id, "name": p.name, "brand": p.brand, "category": p.category,
        "categoryLabel": category_label(p.category), "priceInr": usd_to_inr(p.price_usd),
        "stock": p.available_quantity, "active": active, "custom": is_custom(p.product_id),
        "imageUrl": p.image_url, "description": p.description, "color": p.color, "sizes": list(p.sizes),
    }


@app.get("/api/shop/products")
def shop_products(session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    rows = [_managed_json(p, a) for p, a in all_managed_products()]
    rows.sort(key=lambda r: (r["categoryLabel"], r["name"]))
    return {"products": rows, "categories": sorted({r["category"] for r in rows})}


@app.post("/api/shop/products/{product_id}")
def shop_update_product(product_id: str, payload: dict, session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    kwargs = {}
    if "price" in payload:
        kwargs["price_inr"] = _num(payload, "price", "price")
    if "stock" in payload:
        kwargs["stock"] = _num(payload, "stock", "stock")
    if payload.get("addStock") not in (None, "", 0, "0"):
        extra = _num(payload, "addStock", "quantity to add")
        if int(extra) != extra or extra < 1:
            raise HTTPException(status_code=400, detail="Quantity to add must be a whole number of 1 or more")
        base = kwargs.get("stock")
        if base is None:
            cur = get_product(product_id)
            base = cur.available_quantity if cur else next(
                (q.available_quantity for q, _ in all_managed_products() if q.product_id == product_id), 0)
        kwargs["stock"] = int(base) + int(extra)
    if "active" in payload:
        kwargs["active"] = bool(payload["active"])
    for key in ("name", "brand", "description", "image"):
        if payload.get(key) is not None:
            kwargs[key] = payload[key]
    try:
        p = update_product(product_id, **kwargs)
    except KeyError:
        raise HTTPException(status_code=404, detail="Product not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    active = any(q.product_id == p.product_id and a for q, a in all_managed_products())
    return _managed_json(p, active)


@app.post("/api/shop/products")
def shop_add_product(payload: dict, session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    try:
        sizes = payload.get("sizes") or []
        if isinstance(sizes, str):
            sizes = [x for x in sizes.replace(",", " ").split() if x]
        if not isinstance(sizes, list):
            raise ValueError("Sizes must be a list")
        p = add_product(
            payload.get("name", ""), payload.get("brand", ""), payload.get("category", ""),
            _num(payload, "price", "price"), _num(payload, "stock", "stock"), payload.get("description", ""),
            color=payload.get("color", ""), sizes=sizes, image=payload.get("image") or None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _managed_json(p, True)


@app.delete("/api/shop/products/{product_id}")
def shop_delete_product(product_id: str, session_token: str | None = Cookie(default=None)):
    _shopkeeper(session_token)
    try:
        delete_custom_product(product_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"success": True}


# =========================================================
# AI FEATURES
# =========================================================


@app.get(
    "/ai/recommendations",
    response_model=RecommendationsResponse
)
def ai_recommendations(

    cartId: str | None = Query(default=None),

    ownerId: str | None = Query(default=None)
):

    state = store.get(
        _owner(ownerId)
    )

    rec = recommend_from_cart(
        _base_items(state.items_map)
    )


    return RecommendationsResponse(

        cartId=
            cartId or state.cart_id,

        recommendations=
            rec["recommendations"],

        explanations=
            rec["explanations"],

        generatedAt=
            rec["generatedAt"]
    )


@app.get(
    "/ai/upsell",
    response_model=UpsellResponse
)
def ai_upsell(

    cartId: str | None = Query(default=None),

    ownerId: str | None = Query(default=None)
):

    state = store.get(
        _owner(ownerId)
    )

    result = upsell_suggestions(
        _base_items(state.items_map)
    )


    return UpsellResponse(

        cartId=
            cartId or state.cart_id,

        suggestions=
            result["suggestions"],

        generatedAt=
            result["generatedAt"]
    )


@app.get(
    "/ai/price-sensitivity",
    response_model=PriceSensitivityResponse
)
def ai_price_sensitivity(

    cartId: str | None = Query(default=None),

    ownerId: str | None = Query(default=None)
):

    view = _cart_view(

        _owner(ownerId),

        estimated=True
    )


    result = price_sensitivity(

        _base_items(view.itemsMap),

        view.pricing.subtotal.amount / 85.0,

        (
            view.pricing.discount.amount
            /
            view.pricing.subtotal.amount
            if view.pricing.subtotal.amount
            else 0.0
        )
    )


    return PriceSensitivityResponse(

        cartId=
            cartId or view.cartId,

        buyProbability=
            result["buyProbability"],

        segment=
            result["segment"],

        generatedAt=
            result["generatedAt"]
    )