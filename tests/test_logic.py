import pytest

from app.logic import (
    CANCELLED, DELIVERY_FEE, OrderError, OrderStore, calculate,
)


def test_subtotal_and_delivery_fee_below_threshold():
    r = calculate([{"item_id": 1, "qty": 1}])
    assert r["subtotal"] == 2890
    assert r["delivery_fee"] == DELIVERY_FEE
    assert r["total"] == 2890 + DELIVERY_FEE


def test_free_delivery_above_threshold():
    r = calculate([{"item_id": 4, "qty": 2}])
    assert r["delivery_fee"] == 0
    assert r["total"] == 9180


def test_same_item_lines_are_merged():
    r = calculate([{"item_id": 6, "qty": 1}, {"item_id": 6, "qty": 2}])
    assert len(r["lines"]) == 1
    assert r["lines"][0]["qty"] == 3


def test_coupon_discount_case_insensitive():
    r = calculate([{"item_id": 4, "qty": 2}], coupon=" diak10 ")
    assert r["coupon"] == "DIAK10"
    assert r["discount"] == 918
    assert r["total"] == 9180 - 918


@pytest.mark.parametrize("items", [
    [],
    None,
    [{"item_id": 999, "qty": 1}],
    [{"item_id": 1, "qty": 0}],
    [{"item_id": 1, "qty": -2}],
    [{"item_id": 1, "qty": "3"}],
    [{"item_id": 1, "qty": True}],
    [{"item_id": 1, "qty": 21}],
])
def test_invalid_items_rejected(items):
    with pytest.raises(OrderError):
        calculate(items)


def test_invalid_coupon_rejected():
    with pytest.raises(OrderError):
        calculate([{"item_id": 1, "qty": 1}], coupon="INGYEN")


def test_store_requires_customer_and_address():
    store = OrderStore()
    with pytest.raises(OrderError):
        store.create("", "Kistarcsa", [{"item_id": 1, "qty": 1}])
    with pytest.raises(OrderError):
        store.create("Teszt Elek", "  ", [{"item_id": 1, "qty": 1}])


def test_status_flow_forward_only():
    store = OrderStore()
    o = store.create("Teszt Elek", "Kistarcsa", [{"item_id": 1, "qty": 1}])
    assert o.status == "fogadva"
    with pytest.raises(OrderError):
        store.set_status(o.id, "úton")
    for s in ["készül", "úton", "kiszállítva"]:
        assert store.set_status(o.id, s).status == s
    with pytest.raises(OrderError):
        store.set_status(o.id, "készül")


def test_cancel_only_when_received():
    store = OrderStore()
    a = store.create("A", "cím", [{"item_id": 1, "qty": 1}])
    assert store.set_status(a.id, CANCELLED).status == CANCELLED
    b = store.create("B", "cím", [{"item_id": 1, "qty": 1}])
    store.set_status(b.id, "készül")
    with pytest.raises(OrderError):
        store.set_status(b.id, CANCELLED)


def test_ids_are_sequential():
    store = OrderStore()
    ids = [store.create("X", "Y", [{"item_id": 7, "qty": 1}]).id for _ in range(3)]
    assert ids == [1, 2, 3]
