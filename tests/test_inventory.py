"""Unit tests for the inventory business logic (no GUI needed)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from inventory_app import InventoryManager, Item  # noqa: E402


def make_manager():
    m = InventoryManager()
    m.add_item(Item("001", "Clean Code", "Programming", 10, 5, 20, 32.99, "Pearson"))
    m.add_item(Item("002", "Dune", "Fiction", 6, 6, 15, 10.99, "Hodder"))
    return m


def test_add_item_rejects_duplicate_sku():
    m = make_manager()
    ok, msg = m.add_item(Item("001", "Other", "X", 1, 1, 1, 1.0))
    assert not ok and "exists" in msg


def test_sell_reduces_stock_and_logs_transaction():
    m = make_manager()
    ok, _ = m.update_stock("001", -3)
    assert ok
    assert m.items["001"].quantity == 7
    assert m.transactions[-1]["direction"] == "SELL"
    assert m.transactions[-1]["quantity"] == 3


def test_stock_cannot_go_negative():
    m = make_manager()
    ok, msg = m.update_stock("001", -11)
    assert not ok and "below zero" in msg
    assert m.items["001"].quantity == 10


def test_low_stock_triggers_pending_reorder():
    m = make_manager()
    ok, msg = m.update_stock("001", -5)          # 10 -> 5, threshold is 5
    assert ok and "REORDER" in msg
    assert m.items["001"] in m.get_pending_reorders()


def test_confirm_reorder_adds_reorder_amount():
    m = make_manager()
    m.update_stock("001", -5)
    ok, _ = m.confirm_reorder("001")
    assert ok
    assert m.items["001"].quantity == 25          # 5 + reorder amount 20
    assert not m.items["001"].on_order
    assert m.transactions[-1]["note"] == "AUTO-REORDER CONFIRMED"


def test_cancel_reorder_clears_flag():
    m = make_manager()
    m.update_stock("001", -5)
    ok, _ = m.cancel_reorder("001")
    assert ok and not m.items["001"].on_order


def test_search_matches_name_sku_and_category():
    m = make_manager()
    assert [i.sku for i in m.search_items("dune")] == ["002"]
    assert [i.sku for i in m.search_items("programming")] == ["001"]
    assert len(m.search_items("")) == 2


def test_save_and_load_round_trip(tmp_path):
    m = make_manager()
    m.update_stock("002", -1)
    path = tmp_path / "inv.json"
    m.save_to_file(str(path))
    m2 = InventoryManager()
    m2.load_from_file(str(path))
    assert m2.items["002"].quantity == 5
    assert m2.items["002"].on_order == m.items["002"].on_order
