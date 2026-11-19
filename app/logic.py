import itertools
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

MENU = {
    1: {"id": 1, "name": "Margherita pizza", "category": "pizza", "price": 2890},
    2: {"id": 2, "name": "Songoku pizza", "category": "pizza", "price": 3290},
    3: {"id": 3, "name": "Dupla sajtburger", "category": "burger", "price": 3490},
    4: {"id": 4, "name": "BBQ oldalas", "category": "főétel", "price": 4590},
    5: {"id": 5, "name": "Gyros tál", "category": "főétel", "price": 3190},
    6: {"id": 6, "name": "Hasábburgonya", "category": "köret", "price": 990},
    7: {"id": 7, "name": "Coca-Cola 0,5 l", "category": "ital", "price": 650},
}

DELIVERY_FEE = 590
FREE_DELIVERY_FROM = 6000
MAX_QTY = 20
COUPONS = {"DIAK10": 10, "ELSO20": 20}

STATUSES = ["fogadva", "készül", "úton", "kiszállítva"]
CANCELLED = "törölve"


class OrderError(ValueError):
    pass


@dataclass
class Order:
    id: int
    customer: str
    address: str
    lines: list
    subtotal: int
    discount: int
    delivery_fee: int
    total: int
    coupon: str = None
    status: str = "fogadva"
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )

    def to_dict(self):
        return dict(self.__dict__)


def calculate(items, coupon=None):
    if not isinstance(items, list) or not items:
        raise OrderError("Üres rendelés.")

    qtys = {}
    for item in items:
        if not isinstance(item, dict):
            raise OrderError("Hibás tétel.")
        item_id = item.get("item_id")
        qty = item.get("qty", 1)
        if type(item_id) is not int or item_id not in MENU:
            raise OrderError(f"Nincs ilyen étel: {item_id}")
        if type(qty) is not int or qty < 1:
            raise OrderError("Hibás mennyiség.")
        qtys[item_id] = qtys.get(item_id, 0) + qty
        if qtys[item_id] > MAX_QTY:
            raise OrderError(f"Max {MAX_QTY} db rendelhető egy ételből.")

    lines = []
    for item_id, qty in qtys.items():
        dish = MENU[item_id]
        lines.append({
            "item_id": item_id,
            "name": dish["name"],
            "unit_price": dish["price"],
            "qty": qty,
            "line_total": dish["price"] * qty,
        })
    subtotal = sum(line["line_total"] for line in lines)

    code = None
    discount = 0
    if coupon:
        code = coupon.strip().upper()
        if code not in COUPONS:
            raise OrderError(f"Rossz kuponkód: {coupon}")
        discount = round(subtotal * COUPONS[code] / 100)

    delivery_fee = 0 if subtotal >= FREE_DELIVERY_FROM else DELIVERY_FEE

    return {
        "lines": lines,
        "subtotal": subtotal,
        "discount": discount,
        "delivery_fee": delivery_fee,
        "total": subtotal - discount + delivery_fee,
        "coupon": code,
    }


class OrderStore:
    def __init__(self):
        self.orders = {}
        self.ids = itertools.count(1)
        self.lock = threading.Lock()

    def create(self, customer, address, items, coupon=None):
        customer = customer.strip() if isinstance(customer, str) else ""
        address = address.strip() if isinstance(address, str) else ""
        if not customer:
            raise OrderError("Add meg a neved.")
        if not address:
            raise OrderError("Add meg a címet.")
        result = calculate(items, coupon)
        with self.lock:
            order = Order(id=next(self.ids), customer=customer, address=address, **result)
            self.orders[order.id] = order
        return order

    def get(self, order_id):
        return self.orders.get(order_id)

    def all(self):
        return list(self.orders.values())

    def set_status(self, order_id, new_status):
        order = self.get(order_id)
        if order is None:
            raise KeyError(order_id)
        with self.lock:
            if order.status in (CANCELLED, "kiszállítva"):
                raise OrderError("Ez a rendelés már le van zárva.")
            if new_status == CANCELLED:
                if order.status != "fogadva":
                    raise OrderError("Csak fogadott rendelést lehet törölni.")
            elif new_status in STATUSES:
                if STATUSES.index(new_status) != STATUSES.index(order.status) + 1:
                    raise OrderError(f"Nem lehet {order.status} -> {new_status}")
            else:
                raise OrderError(f"Nincs ilyen állapot: {new_status}")
            order.status = new_status
        return order
