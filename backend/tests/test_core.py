"""Core-logic tests for Everyday Market (no web server needed).

Run from the backend folder:   python tests/test_core.py        (or:  pytest tests)
"""
import os
import sys
import tempfile
from pathlib import Path
from xml.dom import minidom

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="em_core_")   # ignore the shopkeeper's saved product changes

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai import generate_rules, price_sensitivity, recommend_from_cart, upsell_suggestions  # noqa: E402
from app.catalog import PRODUCTS, product_image_svg, usd_to_inr  # noqa: E402
from app.pricing import compute_pricing  # noqa: E402
from app.storage import InMemoryCartStore, OrderStore, UserStore  # noqa: E402

BISCUIT = PRODUCTS["bi001"]   # Parle-G Gold Biscuits 800g  (Rs 84.15)
GHEE = PRODUCTS["ck003"]      # Amul Pure Ghee 1L           (Rs 619.65)


def test_01_subtotal_tax_and_shipping_below_threshold():
    r = compute_pricing([(BISCUIT, 2)])
    assert (r.subtotal, r.discount, r.tax, r.shipping, r.grand_total) == (168.30, 0.0, 13.46, 49.0, 230.76)


def test_02_save10_gives_ten_percent_off():
    r = compute_pricing([(BISCUIT, 2)], discount_codes=["save10"])      # lower-case accepted
    assert r.discount == 16.83 and r.grand_total == 212.59 and r.applied_discount_codes == ["SAVE10"]


def test_03_flat5_is_capped_at_subtotal():
    r = compute_pricing([(BISCUIT, 2)], discount_codes=["FLAT5"])
    assert r.discount == r.subtotal == 168.30 and r.tax == 0.0 and r.grand_total == 49.0


def test_04_free_shipping_from_999():
    r = compute_pricing([(GHEE, 2)])
    assert r.subtotal == 1239.30 and r.shipping == 0.0 and r.grand_total == 1338.44


def test_05_unknown_code_is_ignored():
    r = compute_pricing([(BISCUIT, 1)], discount_codes=["BADCODE"])
    assert r.discount == 0.0 and r.applied_discount_codes == []


def test_06_cart_increment_and_set():
    s = InMemoryCartStore()
    a = s.upsert_item("o1", "bi001", 2, mode="increment", idempotency_key="k1", expected_version=None)
    b = s.upsert_item("o1", "bi001", 3, mode="set", idempotency_key="k2", expected_version=a.version)
    assert a.items_map == {"bi001": 2} and b.items_map == {"bi001": 3} and b.version == a.version + 1


def test_07_repeated_request_with_same_idempotency_key_is_not_applied_twice():
    s = InMemoryCartStore()
    a = s.upsert_item("o1", "bi001", 2, mode="increment", idempotency_key="same", expected_version=None)
    b = s.upsert_item("o1", "bi001", 2, mode="increment", idempotency_key="same", expected_version=None)
    assert b.items_map == {"bi001": 2} and b.version == a.version


def test_08_stale_cart_version_is_rejected():
    s = InMemoryCartStore()
    s.upsert_item("o1", "bi001", 1, mode="increment", idempotency_key="k1", expected_version=None)
    try:
        s.upsert_item("o1", "bi001", 1, mode="increment", idempotency_key="k2", expected_version=0)
        assert False, "stale version was accepted"
    except ValueError as e:
        assert str(e) == "CART_VERSION_MISMATCH"


def test_09_remove_item_empties_cart():
    s = InMemoryCartStore()
    a = s.upsert_item("o1", "bi001", 2, mode="increment", idempotency_key="k1", expected_version=None)
    b = s.remove_item("o1", "bi001", idempotency_key="k2", expected_version=a.version)
    assert b.items_map == {}


def test_10_password_is_stored_as_salted_pbkdf2_hash():
    u = UserStore(persist=False).create_user("Test User", "Test@Mail.com", "secret123")
    assert u.email == "test@mail.com" and "secret123" not in u.password_hash and ":" in u.password_hash


def test_11_duplicate_email_is_rejected():
    users = UserStore(persist=False)
    users.create_user("A", "a@x.com", "pw12345")
    try:
        users.create_user("B", "A@X.com", "other")
        assert False, "duplicate accepted"
    except ValueError as e:
        assert str(e) == "EMAIL_ALREADY_EXISTS"


def test_12_login_session_and_logout():
    users = UserStore(persist=False)
    users.create_user("A", "a@x.com", "pw12345")
    assert users.login("a@x.com", "wrong") is None
    user, token = users.login("a@x.com", "pw12345")
    assert users.get_user_by_session(token).email == "a@x.com"
    users.logout(token)
    assert users.get_user_by_session(token) is None


def test_13_orders_are_visible_only_to_their_owner():
    o = OrderStore(persist=False)
    o.add({"orderId": "ORD-1", "ownerId": "u1"})
    assert len(o.for_owner("u1")) == 1 and o.get("ORD-1", "u2") is None and o.for_owner("u2") == []


def test_14_catalogue_size_and_unique_ids():
    assert len(PRODUCTS) == 192 and len({p.product_id for p in PRODUCTS.values()}) == 192
    assert len({p.category for p in PRODUCTS.values()}) == 25


def test_15_every_product_has_its_own_valid_picture():
    svgs = {pid: product_image_svg(pid) for pid in PRODUCTS}
    assert len(set(svgs.values())) == len(PRODUCTS)
    for svg in svgs.values():
        minidom.parseString(svg)            # raises if the SVG is malformed


def test_16_apriori_generates_rules():
    rules = generate_rules()
    assert len(rules) == 133 and all(r.support >= 0.02 and r.confidence >= 0.2 for r in rules)


def test_17_recommendation_for_rice_in_cart():
    rec = recommend_from_cart({"gr001": 1})            # Fortune Basmati Rice
    assert rec["recommendations"] == ["gr005", "gr003"]   # Moong Dal, Atta


def test_18_upsell_is_same_kind_and_dearer():
    out = upsell_suggestions({"gr001": 1, "snk001": 1})["suggestions"]
    assert out
    for s in out:
        base, top = PRODUCTS[s["baseProductId"]], PRODUCTS[s["suggestedProductId"]]
        assert top.kind == base.kind and top.category == base.category and top.price_usd > base.price_usd


def test_19_buy_probability_is_a_probability():
    r = price_sensitivity({"bi001": 2}, 168.3, 0.0)
    assert 0.0 <= r["buyProbability"] <= 1.0 and r["segment"] in {"highSensitivity", "neutral", "lowSensitivity"}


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
