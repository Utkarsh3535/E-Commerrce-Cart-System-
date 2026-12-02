"""Shopkeeper-feature tests. Needs the project requirements installed (FastAPI).

Run from the backend folder:   python tests/test_shopkeeper.py        (or:  pytest tests)
Uses a temporary data folder, so your real users, orders and products are not touched.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

DATA = tempfile.mkdtemp(prefix="em_test_")
os.environ["DATA_DIR"] = DATA
os.environ.pop("SHOP_PASSWORD", None)
BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from fastapi import HTTPException  # noqa: E402

import app.main as m  # noqa: E402
from app.catalog import PRODUCTS, get_product, list_products, usd_to_inr  # noqa: E402

SHOP_EMAIL, SHOP_PASS = "shop@everydaymarket.com", "shop@123"


PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def _token(email, password):
    return m.users.login(email, password)[1]


def _code(fn, *a, **k):
    try:
        fn(*a, **k)
    except HTTPException as e:
        return e.status_code
    return 200


def _customer(email="cust@example.com"):
    try:
        m.signup({"name": "Test Customer", "email": email, "password": "pass1234"})
    except HTTPException:
        pass
    user, tok = m.users.login(email, "pass1234")
    return user, tok


def _order(user, pid, qty):
    for key in list(m.store.get(user.user_id).items_map):        # start from an empty cart
        m.store.remove_item(user.user_id, key, idempotency_key=None, expected_version=None)
    m.store.upsert_item(user.user_id, pid, qty, mode="set", idempotency_key=os.urandom(4).hex(), expected_version=None)
    return m.place_order({"name": "Test", "phone": "9876543210", "address": "1 Main Rd", "city": "Jammu",
                          "pincode": "180001", "paymentMethod": "cod"}, ownerId=user.user_id)


def test_01_shopkeeper_account_exists_with_role():
    u = m.users.login(SHOP_EMAIL, SHOP_PASS)[0]
    assert u.role == "shopkeeper"


def test_02_customers_have_customer_role_and_cannot_use_shop_api():
    user, tok = _customer()
    assert user.role == "customer"
    assert _code(m.shop_summary, session_token=tok) == 403
    assert _code(m.shop_orders, session_token=tok) == 403
    assert _code(m.shop_summary, session_token=None) == 401


def test_03_seller_pages_are_for_sellers_only():
    _, ctok = _customer()
    assert m.seller_page(None, session_token=ctok).url == "/seller/login"
    assert m.seller_page(None, session_token=None).url == "/seller/login"
    stok = _token(SHOP_EMAIL, SHOP_PASS)
    page = m.seller_page(None, session_token=stok)
    assert "Seller Centre" in page and "Add product" in page
    assert "Seller login" in m.seller_login_page(None, session_token=None)
    assert m.seller_login_page(None, session_token=stok).url == "/seller"      # already logged in
    assert m.shopkeeper_redirect().url == "/seller"                             # old address still works


def test_04_signup_cannot_take_the_shopkeeper_email():
    assert _code(m.signup, {"name": "X", "email": SHOP_EMAIL, "password": "abcd1"}) == 409


def test_05_edit_price_and_stock():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    r = m.shop_update_product("bi001", {"price": 100, "stock": 10}, session_token=tok)
    assert r["priceInr"] == 100.0 and r["stock"] == 10
    assert usd_to_inr(get_product("bi001").price_usd) == 100.0 and get_product("bi001").available_quantity == 10
    assert _code(m.shop_update_product, "bi001", {"price": -5}, session_token=tok) == 400
    assert _code(m.shop_update_product, "bi001", {"stock": "abc"}, session_token=tok) == 400
    assert _code(m.shop_update_product, "nope", {"stock": 1}, session_token=tok) == 404


def test_06_order_reduces_stock_and_checks_it():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_update_product("bi001", {"stock": 10}, session_token=tok)
    user, _ = _customer()
    order = _order(user, "bi001", 3)
    assert order["status"] == "Confirmed" and get_product("bi001").available_quantity == 7
    assert _code(_order, user, "bi001", 8) == 409          # more than the 7 left
    assert get_product("bi001").available_quantity == 7


def test_07_status_changes_and_cancel_restores_stock():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_update_product("bi002", {"stock": 10}, session_token=tok)
    user, _ = _customer()
    o = _order(user, "bi002", 4)
    assert get_product("bi002").available_quantity == 6
    assert m.shop_set_status(o["orderId"], {"status": "Packed"}, session_token=tok)["status"] == "Packed"
    assert m.shop_set_status(o["orderId"], {"status": "Cancelled"}, session_token=tok)["status"] == "Cancelled"
    assert get_product("bi002").available_quantity == 10
    assert _code(m.shop_set_status, o["orderId"], {"status": "Shipped"}, session_token=tok) == 409
    assert _code(m.shop_set_status, o["orderId"], {"status": "Bogus"}, session_token=tok) == 400
    assert _code(m.shop_set_status, "ORD-NONE", {"status": "Packed"}, session_token=tok) == 404


def test_08_delivered_order_cannot_be_cancelled():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_update_product("bi003", {"stock": 5}, session_token=tok)
    user, _ = _customer()
    o = _order(user, "bi003", 1)
    m.shop_set_status(o["orderId"], {"status": "Delivered"}, session_token=tok)
    assert _code(m.shop_set_status, o["orderId"], {"status": "Cancelled"}, session_token=tok) == 409


def test_09_customer_sees_new_status_in_own_orders():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_update_product("bi004", {"stock": 5}, session_token=tok)
    user, _ = _customer()
    o = _order(user, "bi004", 1)
    m.shop_set_status(o["orderId"], {"status": "Shipped"}, session_token=tok)
    mine = m.list_orders(ownerId=user.user_id)["orders"]
    assert [x for x in mine if x["orderId"] == o["orderId"]][0]["status"] == "Shipped"


def test_10_hide_and_show_product():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    n = len(list_products())
    m.shop_update_product("bi005", {"active": False}, session_token=tok)
    assert get_product("bi005") is None and len(list_products()) == n - 1
    rows = m.shop_products(session_token=tok)["products"]
    assert [r for r in rows if r["productId"] == "bi005"][0]["active"] is False
    m.shop_update_product("bi005", {"active": True}, session_token=tok)
    assert get_product("bi005") is not None and len(list_products()) == n


def test_11_add_and_delete_own_product():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    r = m.shop_add_product({"name": "Test Biscuit Pack", "brand": "TestCo", "category": "biscuits",
                            "price": 25, "stock": 12, "description": "demo"}, session_token=tok)
    pid = r["productId"]
    p = get_product(pid)
    assert p.name == "Test Biscuit Pack" and usd_to_inr(p.price_usd) == 25.0 and p.kind == "biscuit"
    assert _code(m.shop_add_product, {"name": "", "category": "x", "price": 5, "stock": 1}, session_token=tok) == 400
    assert m.shop_delete_product(pid, session_token=tok)["success"] is True and get_product(pid) is None
    assert _code(m.shop_delete_product, "bi001", session_token=tok) == 400     # built-in: hide, not delete


def test_12_summary_numbers():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    s = m.shop_summary(session_token=tok)
    live = [o for o in m.orders.all() if o["status"] != "Cancelled"]
    assert s["orders"] == len(m.orders.all()) and s["revenue"] == round(sum(o["pricing"]["grandTotal"] for o in live), 2)
    assert set(s["byStatus"]) == set(m.ORDER_STATUSES)


def test_13_changes_survive_a_restart():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_update_product("bi006", {"price": 77, "stock": 9}, session_token=tok)
    added = m.shop_add_product({"name": "Persist Item", "brand": "P", "category": "snacks", "price": 11, "stock": 3},
                               session_token=tok)["productId"]
    code = ("import sys; sys.path.insert(0, %r); from app.catalog import get_product, usd_to_inr; "
            "p=get_product('bi006'); q=get_product(%r); "
            "print(usd_to_inr(p.price_usd), p.available_quantity, q.name if q else None)") % (str(BACKEND), added)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env={**os.environ, "DATA_DIR": DATA}).stdout.split()
    assert out[:2] == ["77.0", "9"] and " ".join(out[2:]) == "Persist Item", out


def test_14_shopkeeper_password_can_be_reset_from_settings():
    m.users.ensure_shopkeeper(SHOP_EMAIL, "newpass99", reset_password=True)
    assert m.users.login(SHOP_EMAIL, SHOP_PASS) is None and m.users.login(SHOP_EMAIL, "newpass99")
    m.users.ensure_shopkeeper(SHOP_EMAIL, SHOP_PASS, reset_password=True)


def test_15_add_product_with_photo_sizes_and_colour():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    r = m.shop_add_product({"name": "Cotton Kurta", "brand": "Local", "category": "kurtas", "price": 799, "stock": 6,
                            "color": "Blue", "sizes": ["M", "L", "XL"], "description": "Soft cotton", "image": PNG}, session_token=tok)
    p = get_product(r["productId"])
    assert p.sizes == ("M", "L", "XL") and p.color == "Blue" and p.image_url.startswith("/uploads/" + p.product_id + ".png")
    assert r["imageUrl"] == p.image_url and r["sizes"] == ["M", "L", "XL"]
    assert m.uploaded_picture(p.product_id + ".png").path.is_file()


def test_16_bad_pictures_are_refused():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    base = {"name": "Bad Pic", "category": "x", "price": 5, "stock": 1}
    before = len(m.shop_products(session_token=tok)["products"])
    assert _code(m.shop_add_product, {**base, "image": "not a picture"}, session_token=tok) == 400
    assert _code(m.shop_add_product, {**base, "image": "data:image/png;base64,SGVsbG8gd29ybGQ="}, session_token=tok) == 400   # text, not PNG
    big = "data:image/png;base64," + __import__("base64").b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 2_600_000).decode()
    assert _code(m.shop_add_product, {**base, "image": big}, session_token=tok) == 400
    assert len(m.shop_products(session_token=tok)["products"]) == before            # nothing half-added


def test_17_uploads_route_blocks_bad_names():
    for bad in ("../products.json", "..%2Fusers.json", "a/b.png", "x.exe", "missing.png"):
        assert _code(m.uploaded_picture, bad) == 404


def test_18_edit_name_description_and_replace_photo():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    r = m.shop_update_product("bi007", {"name": "Hide & Seek Family Pack", "brand": "Parle", "description": "Bigger pack",
                                        "image": PNG}, session_token=tok)
    p = get_product("bi007")
    assert p.name == "Hide & Seek Family Pack" and p.description == "Bigger pack" and p.image_url.startswith("/uploads/bi007.png")
    assert _code(m.shop_update_product, "bi007", {"name": "  "}, session_token=tok) == 400
    assert get_product("bi007").name == "Hide & Seek Family Pack"


def test_19_sellers_size_rule_reaches_the_cart_rules():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    pid = m.shop_add_product({"name": "Juice 3 sizes", "category": "juices", "price": 30, "stock": 9,
                              "sizes": "250ml, 500ml 1L"}, session_token=tok)["productId"]
    assert get_product(pid).sizes == ("250ml", "500ml", "1L")
    assert _code(m.shop_add_product, {"name": "Too many", "category": "x", "price": 1, "stock": 1,
                                      "sizes": [str(i) for i in range(20)]}, session_token=tok) == 400


def test_20_photo_and_edits_survive_a_restart():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    pid = m.shop_add_product({"name": "Restart Pic", "category": "snacks", "price": 9, "stock": 2, "image": PNG}, session_token=tok)["productId"]
    code = ("import sys; sys.path.insert(0, %r); from app.catalog import get_product; p=get_product(%r); "
            "print(p.name.replace(' ', '_'), p.image_url.split('?')[0], get_product('bi007').name.replace(' ', '_'))") % (str(BACKEND), pid)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**os.environ, "DATA_DIR": DATA}).stdout.split()
    assert out == ["Restart_Pic", f"/uploads/{pid}.png", "Hide_&_Seek_Family_Pack"], out


def test_21_seller_can_add_quantity_on_top_of_stock():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_update_product("bi004", {"stock": 10}, session_token=tok)
    out = m.shop_update_product("bi004", {"addStock": 15}, session_token=tok)
    assert out["stock"] == 25 and get_product("bi004").available_quantity == 25
    out = m.shop_update_product("bi004", {"stock": 4, "addStock": "6"}, session_token=tok)   # set, then add
    assert out["stock"] == 10
    assert _code(m.shop_update_product, "bi004", {"addStock": -3}, session_token=tok) == 400
    assert _code(m.shop_update_product, "bi004", {"addStock": 2.5}, session_token=tok) == 400
    assert get_product("bi004").available_quantity == 10


def test_22_prices_show_as_the_seller_set_them():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_update_product("bi005", {"price": 500}, session_token=tok)
    assert m._money(get_product("bi005").price_usd) == "500"
    m.shop_update_product("bi005", {"price": 499.5}, session_token=tok)
    assert m._money(get_product("bi005").price_usd) == "499.50"
    assert usd_to_inr(get_product("bi005").price_usd) == 499.5
    m.shop_update_product("bi005", {"price": 12345}, session_token=tok)
    assert m._money(get_product("bi005").price_usd) == "12,345"


def test_23_new_order_shows_as_seller_notification():
    tok = _token(SHOP_EMAIL, SHOP_PASS)
    m.shop_orders_seen(session_token=tok)                      # clear anything from earlier tests
    assert m.shop_notifications(session_token=tok)["unread"] == 0
    m.shop_update_product("bi006", {"stock": 10}, session_token=tok)
    user, _ = _customer()
    o = _order(user, "bi006", 2)
    n = m.shop_notifications(session_token=tok)
    assert n["unread"] == 1 and n["latest"][0]["orderId"] == o["orderId"] and n["latest"][0]["items"] == 2
    assert n["total"] == len(m.orders.orders)
    assert m.shop_orders_seen(session_token=tok)["cleared"] == 1
    assert m.shop_notifications(session_token=tok)["unread"] == 0


def test_24_notifications_need_a_seller_login():
    user, tok = _customer()
    assert _code(m.shop_notifications, session_token=tok) == 403
    assert _code(m.shop_orders_seen, session_token=None) in (401, 403)


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print("PASS", name)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print("FAIL", name, "->", repr(e))
    print(f"\n{len(tests) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
