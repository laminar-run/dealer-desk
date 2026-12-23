import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import db.connection
import ui.deals
import ui.repair_orders

RO_FIELDS = [
    "type",
    "advisor",
    "status",
    "mileage",
    "concern",
    "cause",
    "correction",
    "recommendations",
]
DEAL_FIELDS = ["salesperson", "deal_type", "sale_price", "trade_in", "status"]


class Text:
    def __init__(self, value):
        self.value = value

    def get(self, *index):
        return self.value


class NumberingTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        patch = mock.patch.object(
            db.connection, "DB_PATH", os.path.join(directory.name, "dms.db")
        )
        patch.start()
        self.addCleanup(patch.stop)
        db.connection.init_db()
        self.sql(
            "INSERT INTO customers (id, customer_no, first_name, last_name) VALUES (1, 'C1', 'A', 'B')"
        )

    def sql(self, statement, parameters=()):
        conn = db.connection.get_connection()
        values = [row[0] for row in conn.execute(statement, parameters)]
        conn.commit()
        conn.close()
        return values

    def save(self, dialog, fields, **extra):
        """Call the form's real _save with a blank form that has only a customer and a date."""
        values = {key: Text("") for key in fields} | {"date": Text("2026-12-23")}
        form = SimpleNamespace(
            _resolved_cid=1,
            _resolved_vid=None,
            _row=None,
            master=None,
            _vars=values,
            on_save=lambda: None,
            destroy=lambda: None,
            **extra,
        )
        dialog._save(form)

    def test_new_repair_order_saves_after_a_delete(self):
        for number in ("RO50001", "RO50002", "RO50003"):
            self.sql(
                "INSERT INTO repair_orders (ro_number, customer_id, date) VALUES (?, 1, '')",
                (number,),
            )
        self.sql("DELETE FROM repair_orders WHERE ro_number = 'RO50002'")

        with mock.patch.object(ui.repair_orders, "_show_ro_saved"):
            self.save(ui.repair_orders.RepairOrderFormDialog, RO_FIELDS)

        numbers = self.sql("SELECT ro_number FROM repair_orders ORDER BY id")
        self.assertEqual(numbers, ["RO50001", "RO50003", "RO50004"])

    def test_new_deal_saves_after_a_delete(self):
        for number in ("D8000", "D8001", "D8002"):
            self.sql(
                "INSERT INTO deals (deal_number, customer_id, date) VALUES (?, 1, '')",
                (number,),
            )

        with mock.patch.object(ui.deals, "messagebox"):
            self.save(ui.deals.DealFormDialog, DEAL_FIELDS, _notes_txt=Text(""))
            self.sql("DELETE FROM deals WHERE deal_number = 'D8001'")
            self.save(ui.deals.DealFormDialog, DEAL_FIELDS, _notes_txt=Text(""))

        numbers = self.sql("SELECT deal_number FROM deals ORDER BY id")
        self.assertEqual(numbers, ["D8000", "D8002", "D8004", "D8005"])
