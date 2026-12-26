import copy, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bookkeeper.money import parse_money, fmt, pct
from bookkeeper.store import Store, DEFAULT
from bookkeeper import ledger
from bookkeeper.importer import import_csv, export_csv
from bookkeeper.demo import load_demo
from bookkeeper import reports

def fresh(): return copy.deepcopy(DEFAULT)

class Money(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_money("$1,234.56"), 123456)
        self.assertEqual(parse_money("(12.00)"), -1200)
        self.assertEqual(parse_money("-3.5"), -350)
        self.assertEqual(parse_money(12), 1200)
        self.assertEqual(parse_money("0.005"), 1)  # half-up
        with self.assertRaises(ValueError): parse_money("abc")
        with self.assertRaises(ValueError): parse_money("")
    def test_fmt(self):
        self.assertEqual(fmt(123456), "$1,234.56"); self.assertEqual(fmt(-50), "-$0.50")
        self.assertEqual(pct(1, 4), 25.0); self.assertEqual(pct(1, 0), 0.0)

class Ledger(unittest.TestCase):
    def test_fifo_across_lots(self):
        d = fresh()
        ledger.add_lot(d, sku="A", qty=2, unit_cost_cents=100, date_s="2026-01-01")
        ledger.add_lot(d, sku="A", qty=2, unit_cost_cents=300, date_s="2026-02-01")
        cogs, short = ledger.consume_fifo(d, "A", 3)
        self.assertEqual((cogs, short), (2*100+300, 0))
        self.assertEqual(ledger.inventory_value(d)["A"], {"units": 1, "value_cents": 300})
    def test_fifo_shortfall(self):
        d = fresh(); ledger.add_lot(d, sku="A", qty=1, unit_cost_cents=100, date_s="2026-01-01")
        self.assertEqual(ledger.consume_fifo(d, "A", 3), (100, 2))
    def test_duplicate_rejected(self):
        d = fresh()
        ledger.add_transaction(d, date_s="2026-01-01", type_="expense", amount_cents=500, description="tape")
        with self.assertRaises(ValueError):
            ledger.add_transaction(d, date_s="2026-01-01", type_="expense", amount_cents=500, description="tape")
    def test_bad_type_and_date(self):
        d = fresh()
        with self.assertRaises(ValueError):
            ledger.add_transaction(d, date_s="2026-01-01", type_="nope", amount_cents=1)
        with self.assertRaises(ValueError):
            ledger.add_transaction(d, date_s="not-a-date", type_="sale", amount_cents=1)
    def test_record_sale_books_everything(self):
        d = fresh(); ledger.add_lot(d, sku="A", qty=5, unit_cost_cents=200, date_s="2026-01-01")
        r = ledger.record_sale(d, date_s="2026-01-10", amount_cents=2000, sku="A", qty=2,
                               fee_cents=270, shipping_cents=500)
        self.assertEqual(r["cogs_cents"], 400)
        p = ledger.profit_and_loss(d)
        self.assertEqual(p["net_profit_cents"], 2000-400-270-500)
    def test_pnl_range_and_quarters(self):
        d = load_demo(fresh())
        year = ledger.profit_and_loss(d, "2026-01-01", "2026-12-31")
        q = ledger.quarterly_pnl(d, 2026)
        self.assertEqual(sum(x["net_profit_cents"] for x in q.values()), year["net_profit_cents"])
        m = ledger.monthly_pnl(d, 2026)
        self.assertEqual(sum(x["gross_sales_cents"] for x in m.values()), year["gross_sales_cents"])
    def test_demo_numbers(self):
        p = ledger.profit_and_loss(load_demo(fresh()))
        self.assertEqual(p["gross_sales_cents"], 116180)
        self.assertEqual(p["cogs_cents"], 26250)
        self.assertEqual(p["net_profit_cents"], 28327)
        self.assertEqual(p["miles"], 135.0)
    def test_mileage(self):
        d = fresh(); e = ledger.add_mileage(d, date_s="2026-01-01", miles=10, purpose="sourcing")
        self.assertEqual(e["deduction_cents"], 700)
        with self.assertRaises(ValueError): ledger.add_mileage(d, date_s="2026-01-01", miles=0)
    def test_estimated_tax(self):
        self.assertEqual(ledger.estimated_tax(0)["total_cents"], 0)
        self.assertEqual(ledger.estimated_tax(-500)["total_cents"], 0)
        t = ledger.estimated_tax(1000000, 12.0)  # $10,000 profit
        self.assertEqual(t["se_tax_cents"], round(1000000*0.9235*0.153))
        self.assertGreater(t["total_cents"], t["se_tax_cents"])
        self.assertEqual(t["quarterly_cents"], round(t["total_cents"]/4))
    def test_1099k(self):
        d = load_demo(fresh())
        r = ledger.reconcile_1099k(d, 116180+5210)
        self.assertTrue(r["matches"]); self.assertEqual(r["unexplained_diff_cents"], 0)
        self.assertEqual(r["refunds_cents"], 3900)
        r2 = ledger.reconcile_1099k(d, 999999)
        self.assertFalse(r2["matches"])
    def test_alerts(self):
        d = fresh()
        ledger.add_transaction(d, date_s="2026-01-01", type_="sale", amount_cents=1000, sku="X", qty=1)
        msgs = [m for _, m in ledger.alerts(d)]
        self.assertTrue(any("no COGS" in m for m in msgs))
        demo_alerts = ledger.alerts(load_demo(fresh()))
        self.assertTrue(any("No receipt" in m for _, m in demo_alerts))
    def test_schedule_c(self):
        lines = ledger.schedule_c_summary(load_demo(fresh()), 2026)
        self.assertIn("Line 10 Commissions and fees", lines)
        self.assertIn("Line 4 Cost of goods sold", lines)
        self.assertIn("Line 44 Vehicle / standard mileage", lines)
    def test_sku_profitability_sorted_worst_first(self):
        skus = ledger.sku_profitability(load_demo(fresh()))
        profits = [v["profit_cents"] for v in skus.values()]
        self.assertEqual(profits, sorted(profits))

class ImportExport(unittest.TestCase):
    def test_ebay_style_headers(self):
        d = fresh()
        text = ("Transaction Date,Type,Gross Amount,Item Title,Custom Label,Quantity\n"
                "2026-01-05,Order,$64.99,Denim jacket,JKT-1,1\n"
                "2026-01-06,Final value fee,$8.91,Fee,JKT-1,0\n"
                "bad,row,here,x,y,z\n")
        r = import_csv(d, text)
        self.assertEqual(r["imported"], 2); self.assertEqual(r["skipped"], 1)
        self.assertEqual(d["transactions"][0]["sku"], "JKT-1")
    def test_reimport_dedup(self):
        d = fresh(); text = "date,type,amount,description\n2026-01-05,sale,10.00,thing\n"
        self.assertEqual(import_csv(d, text)["imported"], 1)
        self.assertEqual(import_csv(d, text)["imported"], 0)
    def test_missing_columns(self):
        self.assertEqual(import_csv(fresh(), "a,b\n1,2\n")["imported"], 0)
    def test_export_roundtrip(self):
        d = load_demo(fresh()); text = export_csv(d)
        d2 = fresh(); r = import_csv(d2, text)
        self.assertEqual(r["imported"], len(d["transactions"]))

class StoreReports(unittest.TestCase):
    def test_store_atomic_and_backup(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "db.json"); s = Store(path); load_demo(s.data); s.save()
            s.data["settings"]["business_name"] = "Changed"; s.save()
            self.assertTrue(os.path.exists(path + ".bak"))
            self.assertEqual(Store(path).data["settings"]["business_name"], "Changed")
    def test_reports(self):
        d = load_demo(fresh())
        md = reports.full_report_md(d, 2026)
        for needle in ["Profit & Loss", "Schedule C", "SKU profitability", "Estimated tax"]:
            self.assertIn(needle, md)
        self.assertIn("<h1>", reports.full_report_html(d, 2026))
        parsed = json.loads(reports.report_json(d, 2026))
        self.assertEqual(parsed["pnl"]["net_profit_cents"], 28327)
        self.assertIn("NET PROFIT", reports.pnl_text(d))

if __name__ == "__main__":
    unittest.main()
