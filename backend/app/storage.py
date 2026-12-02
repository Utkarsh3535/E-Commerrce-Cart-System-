
import json
import os
import time
import hashlib
import hmac
import secrets
import threading
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

try:  # Redis is optional: the app runs fine with the in-memory store.
    from redis import Redis
except Exception:  # pragma: no cover
    Redis = None  # type: ignore


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# =========================================================
# CART
# =========================================================

@dataclass
class CartState:
    cart_id: str
    owner_id: str
    currency: str
    items_map: dict[str, int]
    version: int
    updated_at: datetime


class CartStore:
    def get(self, owner_id: str) -> CartState:
        raise NotImplementedError

    def upsert_item(
        self,
        owner_id: str,
        product_id: str,
        new_quantity: int,
        *,
        mode: str,
        idempotency_key: str | None,
        expected_version: int | None,
    ) -> CartState:
        raise NotImplementedError

    def remove_item(
        self,
        owner_id: str,
        product_id: str,
        *,
        idempotency_key: str | None,
        expected_version: int | None,
    ) -> CartState:
        raise NotImplementedError


class InMemoryCartStore(CartStore):

    def __init__(
        self,
        default_currency: str = "INR",
        ttl_seconds: int = 60 * 60 * 24
    ):
        self.default_currency = default_currency
        self.ttl_seconds = ttl_seconds
        self.carts: dict[str, dict[str, Any]] = {}
        self.idem: dict[tuple[str, str], CartState] = {}

    def _purge(self, owner_id: str) -> None:
        row = self.carts.get(owner_id)

        if row and (
            time.time() - float(row["updated_ts"])
            > self.ttl_seconds
        ):
            self.carts.pop(owner_id, None)

    def get(self, owner_id: str) -> CartState:

        self._purge(owner_id)

        row = self.carts.get(owner_id)

        if not row:
            state = CartState(
                f"cart_{owner_id}",
                owner_id,
                self.default_currency,
                {},
                0,
                utcnow()
            )

            self._save(owner_id, state)

            return state

        return CartState(
            row["cart_id"],
            owner_id,
            row["currency"],
            dict(row["items_map"]),
            int(row["version"]),
            datetime.fromisoformat(row["updated_at"]),
        )

    def _save(
        self,
        owner_id: str,
        state: CartState
    ) -> None:

        self.carts[owner_id] = {
            "cart_id": state.cart_id,
            "currency": state.currency,
            "items_map": dict(state.items_map),
            "version": state.version,
            "updated_at": state.updated_at.isoformat(),
            "updated_ts": time.time(),
        }

    def upsert_item(
        self,
        owner_id: str,
        product_id: str,
        new_quantity: int,
        *,
        mode: str,
        idempotency_key: str | None,
        expected_version: int | None,
    ) -> CartState:

        if idempotency_key and (
            owner_id,
            idempotency_key
        ) in self.idem:

            return self.idem[
                (owner_id, idempotency_key)
            ]

        state = self.get(owner_id)

        if (
            expected_version is not None
            and expected_version != state.version
        ):
            raise ValueError("CART_VERSION_MISMATCH")

        items = dict(state.items_map)

        if mode == "increment":

            items[product_id] = (
                int(items.get(product_id, 0))
                + int(new_quantity)
            )

        elif mode == "set":

            items[product_id] = int(new_quantity)

        else:
            raise ValueError("INVALID_MODE")

        new_state = CartState(
            state.cart_id,
            owner_id,
            state.currency,
            items,
            state.version + 1,
            utcnow()
        )

        self._save(owner_id, new_state)

        if idempotency_key:

            self.idem[
                (owner_id, idempotency_key)
            ] = new_state

        return new_state

    def remove_item(
        self,
        owner_id: str,
        product_id: str,
        *,
        idempotency_key: str | None,
        expected_version: int | None,
    ) -> CartState:

        if idempotency_key and (
            owner_id,
            idempotency_key
        ) in self.idem:

            return self.idem[
                (owner_id, idempotency_key)
            ]

        state = self.get(owner_id)

        if (
            expected_version is not None
            and expected_version != state.version
        ):
            raise ValueError("CART_VERSION_MISMATCH")

        items = dict(state.items_map)

        items.pop(product_id, None)

        new_state = CartState(
            state.cart_id,
            owner_id,
            state.currency,
            items,
            state.version + 1,
            utcnow()
        )

        self._save(owner_id, new_state)

        if idempotency_key:

            self.idem[
                (owner_id, idempotency_key)
            ] = new_state

        return new_state


# =========================================================
# REDIS CART
# =========================================================

class RedisCartStore(CartStore):

    def __init__(
        self,
        redis: Redis,
        default_currency: str = "INR",
        ttl_seconds: int = 60 * 60 * 24
    ):

        self.redis = redis
        self.default_currency = default_currency
        self.ttl_seconds = ttl_seconds

    def _key(self, owner_id: str) -> str:
        return f"cart:{owner_id}"

    def _idem_key(
        self,
        owner_id: str,
        idem: str
    ) -> str:

        return f"cart:idem:{owner_id}:{idem}"

    def get(self, owner_id: str) -> CartState:

        raw = self.redis.get(
            self._key(owner_id)
        )

        if not raw:

            state = CartState(
                f"cart_{owner_id}",
                owner_id,
                self.default_currency,
                {},
                0,
                utcnow()
            )

            self.redis.setex(
                self._key(owner_id),
                self.ttl_seconds,
                json.dumps(
                    self._encode(state)
                )
            )

            return state

        return self._decode(
            owner_id,
            json.loads(raw)
        )

    def upsert_item(
        self,
        owner_id: str,
        product_id: str,
        new_quantity: int,
        *,
        mode: str,
        idempotency_key: str | None,
        expected_version: int | None,
    ) -> CartState:

        if idempotency_key:

            cached = self.redis.get(
                self._idem_key(
                    owner_id,
                    idempotency_key
                )
            )

            if cached:

                return self._decode(
                    owner_id,
                    json.loads(cached)
                )

        state = self.get(owner_id)

        if (
            expected_version is not None
            and expected_version != state.version
        ):
            raise ValueError(
                "CART_VERSION_MISMATCH"
            )

        items = dict(state.items_map)

        if mode == "increment":

            items[product_id] = (
                int(items.get(product_id, 0))
                + int(new_quantity)
            )

        elif mode == "set":

            items[product_id] = int(
                new_quantity
            )

        else:
            raise ValueError(
                "INVALID_MODE"
            )

        updated = CartState(
            state.cart_id,
            owner_id,
            state.currency,
            items,
            state.version + 1,
            utcnow()
        )

        self.redis.setex(
            self._key(owner_id),
            self.ttl_seconds,
            json.dumps(
                self._encode(updated)
            )
        )

        if idempotency_key:

            self.redis.setex(
                self._idem_key(
                    owner_id,
                    idempotency_key
                ),
                600,
                json.dumps(
                    self._encode(updated)
                )
            )

        return updated

    def remove_item(
        self,
        owner_id: str,
        product_id: str,
        *,
        idempotency_key: str | None,
        expected_version: int | None,
    ) -> CartState:

        if idempotency_key:

            cached = self.redis.get(
                self._idem_key(
                    owner_id,
                    idempotency_key
                )
            )

            if cached:

                return self._decode(
                    owner_id,
                    json.loads(cached)
                )

        state = self.get(owner_id)

        if (
            expected_version is not None
            and expected_version != state.version
        ):
            raise ValueError(
                "CART_VERSION_MISMATCH"
            )

        items = dict(state.items_map)

        items.pop(product_id, None)

        updated = CartState(
            state.cart_id,
            owner_id,
            state.currency,
            items,
            state.version + 1,
            utcnow()
        )

        self.redis.setex(
            self._key(owner_id),
            self.ttl_seconds,
            json.dumps(
                self._encode(updated)
            )
        )

        if idempotency_key:

            self.redis.setex(
                self._idem_key(
                    owner_id,
                    idempotency_key
                ),
                600,
                json.dumps(
                    self._encode(updated)
                )
            )

        return updated

    def _encode(
        self,
        state: CartState
    ) -> dict[str, Any]:

        return {
            "cart_id": state.cart_id,
            "currency": state.currency,
            "items_map": state.items_map,
            "version": state.version,
            "updated_at": state.updated_at.isoformat()
        }

    def _decode(
        self,
        owner_id: str,
        data: dict[str, Any]
    ) -> CartState:

        return CartState(
            data["cart_id"],
            owner_id,
            data.get(
                "currency",
                self.default_currency
            ),
            {
                str(k): int(v)
                for k, v in data.get(
                    "items_map",
                    {}
                ).items()
            },
            int(
                data.get("version", 0)
            ),
            datetime.fromisoformat(
                data["updated_at"]
            )
        )


# =========================================================
# USER LOGIN SYSTEM
# =========================================================

@dataclass
class User:
    user_id: str
    name: str
    email: str
    password_hash: str
    role: str = "customer"      # "customer" or "shopkeeper"
    shop_name: str = ""         # sellers only


DATA_DIR = Path(os.getenv("DATA_DIR") or Path(__file__).resolve().parents[2] / "data")


def _read_json(name: str, default):
    try:
        return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(name: str, payload) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = DATA_DIR / (name + ".tmp")
        tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        tmp.replace(DATA_DIR / name)
    except Exception:
        pass  # persistence is best-effort; the app keeps working from memory


class UserStore:
    """Users + sessions. Saved to backend/data/users.json so accounts survive restarts."""

    def __init__(self, persist: bool = True):
        self.persist = persist
        self._lock = threading.Lock()
        self.users: dict[str, User] = {}
        self.sessions: dict[str, str] = {}
        if persist:
            raw = _read_json("users.json", {})
            for u in raw.get("users", []):
                self.users[u["user_id"]] = User(**u)
            self.sessions = dict(raw.get("sessions", {}))

    def _save(self) -> None:
        if self.persist:
            _write_json("users.json", {
                "users": [u.__dict__ for u in self.users.values()],
                "sessions": self.sessions,
            })

    @staticmethod
    def _hash(password: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()

    def _hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        return f"{salt}:{self._hash(password, salt)}"

    def _check_password(self, password: str, stored_hash: str) -> bool:
        try:
            salt, digest = stored_hash.split(":")
            return hmac.compare_digest(self._hash(password, salt), digest)
        except Exception:
            return False

    def create_user(self, name: str, email: str, password: str, role: str = "customer",
                    shop_name: str = "") -> User:
        email = email.strip().lower()
        with self._lock:
            if any(u.email == email for u in self.users.values()):
                raise ValueError("EMAIL_ALREADY_EXISTS")
            user = User(
                user_id="user_" + secrets.token_hex(6),
                name=name.strip(),
                email=email,
                password_hash=self._hash_password(password),
                role=role,
                shop_name=shop_name.strip(),
            )
            self.users[user.user_id] = user
            self._save()
            return user

    def ensure_shopkeeper(self, email: str, password: str, name: str = "Shopkeeper",
                          reset_password: bool = False) -> User:
        """Make sure the shopkeeper account exists (created once, at start-up).

        With reset_password=True (used when SHOP_PASSWORD is set in the environment) the stored
        password is replaced, so the shopkeeper can change it by editing the setting and restarting.
        """
        email = email.strip().lower()
        with self._lock:
            for u in self.users.values():
                if u.email == email:
                    changed = False
                    if u.role != "shopkeeper":
                        u.role = "shopkeeper"
                        changed = True
                    if reset_password:
                        u.password_hash = self._hash_password(password)
                        changed = True
                    if changed:
                        self._save()
                    return u
        return self.create_user(name, email, password, role="shopkeeper")

    def login(self, email: str, password: str) -> tuple[User, str] | None:
        email = email.strip().lower()
        for user in self.users.values():
            if user.email == email:
                if not self._check_password(password, user.password_hash):
                    return None
                token = secrets.token_urlsafe(32)
                with self._lock:
                    self.sessions[token] = user.user_id
                    self._save()
                return user, token
        return None

    def get_user_by_session(self, session_token: str | None) -> User | None:
        if not session_token:
            return None
        user_id = self.sessions.get(session_token)
        return self.users.get(user_id) if user_id else None

    def logout(self, session_token: str | None) -> None:
        if session_token:
            with self._lock:
                self.sessions.pop(session_token, None)
                self._save()


class OrderStore:
    """Placed orders, saved to backend/data/orders.json."""

    def __init__(self, persist: bool = True):
        self.persist = persist
        self._lock = threading.Lock()
        self.orders: list[dict[str, Any]] = _read_json("orders.json", []) if persist else []

    def add(self, order: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self.orders.append(order)
            if self.persist:
                _write_json("orders.json", self.orders)
        return order

    def for_owner(self, owner_id: str) -> list[dict[str, Any]]:
        return [o for o in reversed(self.orders) if o.get("ownerId") == owner_id]

    def all(self) -> list[dict[str, Any]]:
        """Every order, newest first (shopkeeper view)."""
        return list(reversed(self.orders))

    def find(self, order_id: str) -> dict[str, Any] | None:
        for o in self.orders:
            if o.get("orderId") == order_id:
                return o
        return None

    def set_status(self, order_id: str, status: str) -> dict[str, Any] | None:
        with self._lock:
            o = self.find(order_id)
            if o is None:
                return None
            now = datetime.now(timezone.utc).isoformat()
            o["status"] = status
            o["statusUpdatedAt"] = now
            o.setdefault("statusHistory", []).append({"status": status, "at": now})
            if self.persist:
                _write_json("orders.json", self.orders)
            return o

    def get(self, order_id: str, owner_id: str) -> dict[str, Any] | None:
        for o in self.orders:
            if o.get("orderId") == order_id and o.get("ownerId") == owner_id:
                return o
        return None

    def unseen(self) -> list[dict[str, Any]]:
        """Orders the seller has not looked at yet, newest first.
        Old orders saved before this feature have no flag and count as seen."""
        return [o for o in reversed(self.orders) if o.get("sellerSeen") is False]

    def mark_all_seen(self) -> int:
        with self._lock:
            n = 0
            for o in self.orders:
                if o.get("sellerSeen") is False:
                    o["sellerSeen"] = True
                    n += 1
            if n and self.persist:
                _write_json("orders.json", self.orders)
            return n


# =========================================================
# STORE CREATION
# =========================================================

def build_cart_store() -> CartStore:

    url = os.getenv("REDIS_URL")

    if not url or Redis is None:
        return InMemoryCartStore()

    try:

        redis = Redis.from_url(
            url,
            decode_responses=True
        )

        redis.ping()

        return RedisCartStore(redis)

    except Exception:

        return InMemoryCartStore()

