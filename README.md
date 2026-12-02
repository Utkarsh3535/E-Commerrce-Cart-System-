# Everyday Market - E-commerce Cart System

FastAPI + Jinja2 + vanilla JS store: 192 products, cart, promo codes, checkout, orders, login/signup and AI suggestions
(Apriori "bought together", upsell, purchase likelihood). Prices in INR.

## Run (one command)
```bash
python run.py
```
It installs the requirements on first run and starts the site at http://localhost:8000 (on Mac/Linux you can also use `./run.sh`, on Windows double-click `run.bat`).

## What was fixed
- **Wrong pictures/names/logos:** photos were picked from a shared pool by position, so Maggi could get a rice photo and a Nike hoodie a PUMA label. Each product picture is now generated from the product's own name, brand and colour (`backend/app/product_art.py`), served at `/product-image/<id>.svg`. Works offline.
- Product detail page was an empty file - now complete.
- Login/signup pages had stray code-fence text - rebuilt.
- Logout did nothing (missing function) - fixed.
- Size required for shoes/clothes; stock check includes items already in cart.
- Guest carts are per-browser and merge into your account on login.
- Checkout places real orders (address, payment choice, stock re-check), empties the cart; see **My orders**.
- Users and orders persist in `backend/data/`. Passwords use PBKDF2.
- AI suggestions show real product cards; upsell only offers the same kind of product.
- Redis optional (in-memory cart without `REDIS_URL`).
- New responsive interface.

## Pages
`/` shop · `/product/<id>` · `/cart` · `/checkout` · `/orders` · `/login` · `/signup` · `/docs`

## Promo codes
`SAVE10` = 10% off, `FLAT5` = flat ₹425 off. Free delivery above ₹999, tax 8%.

## Recent fixes

- Product search now checks product name, brand, category, colour, fit, sizes and description. Search works while typing and when pressing Enter; the query stays in the address bar so the result can be refreshed or shared.
- **192 products now** (79 new packaged-food items): biscuits (Parle-G, Oreo, Good Day...), chocolates (Dairy Milk, KitKat, Snickers...), chips & namkeen (Pringles, Doritos, Haldiram's...), instant food & sauces, cereals & spreads, cooking staples, spices, juices, tea & coffee, health drinks.
- **Every product has its own picture.** The old shared Unsplash photos (many products showed the same image) are gone. Each image is drawn from the product's own name, brand and flavour colour as a pack-style illustration (biscuit packet, chocolate wrapper, chips tube, cereal box, jar, can, juice carton, tin...) with the product name printed under it, served at `/product-image/<id>.svg`. Works offline.
- To use real photos for any item, replace the `image_url` of that product in `backend/app/catalog.py` (final loop) with your own image URL or a file in `frontend/static/`.

## Real product photos (optional, needs internet)
```bash
cd backend
python download_images.py
```
Downloads real pack photos (Open Food Facts for food/drinks, Wikimedia Commons for others) into `frontend/static/products/`. The shop uses a photo automatically when it exists and falls back to the generated picture otherwise. Restart the server and press Ctrl+F5.

## Seller Centre (shopkeeper portal)
Sellers get their own portal with a different look from the customer shop: its own login page, a side-menu dashboard and product tools.

| | Default |
|---|---|
| Seller sign up page | http://localhost:8000/seller/signup |
| Seller login page | http://localhost:8000/seller/login |
| Email | `shop@everydaymarket.com` |
| Password | `shop@123` |

New sellers can register themselves at `/seller/signup` (name, shop name, email, password) and are signed in straight away. A default demo seller account is also created automatically the first time the app starts. **Change the password** before showing the project to anyone:
```powershell
$env:SHOP_EMAIL="owner@mystore.com"; $env:SHOP_PASSWORD="my-strong-password"
cd ..; python run.py
```
(When `SHOP_PASSWORD` is set, the seller password is reset to it on every start.)

What the seller can do (`/seller`):
- **Dashboard:** orders, sales, products in shop, low-stock list with a Restock button.
- **Orders:** see every customer's order and set the status (Confirmed, Packed, Shipped, Delivered, Cancelled). Cancelling puts the items back in stock. Customers see the new status on *My orders*.
- **Products:** search/filter, edit name, brand, description, price, stock and **photo**, switch a product hidden/shown, delete products they added.
- **Add product:** upload a photo (JPEG/PNG/WebP, resized in the browser), name, brand, category (existing or new), price, stock, colour, sizes (none / clothing / shoes / own sizes) and description, with a live "how customers will see it" preview. The new product appears in the shop straight away.

Placing an order reduces stock. Seller changes are saved in `backend/data/products.json`, uploaded photos in `backend/data/uploads/`, users and orders in `backend/data/`. Customers cannot open `/seller` or the `/api/shop/...` endpoints (they are redirected or get 403).

Tests: `python tests/test_core.py` and `python tests/test_shopkeeper.py` (both use a temporary data folder).


## Seller Centre extras
- **Prices** show exactly as the seller sets them (500 shows as ₹500, 499.5 as ₹499.50).
- **Add quantity:** in Edit product, type a number (or press +5 / +10 / +50) under "Add more quantity"; it is added on top of the current stock.
- **Order notifications:** when a customer places an order, the seller sees a pop-up, a bell with a count and a NEW tag on the order, without refreshing. Stock also goes down at once.
