import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bookkeeper.cli import main

class Cli(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.td.name, "db.json")
    def tearDown(self): self.td.cleanup()
    def run_cli(self, *a): return main(["--db", self.db, *a])
    def test_demo_then_pnl_and_report(self):
        self.assertEqual(self.run_cli("demo"), 0)
        self.assertEqual(self.run_cli("demo"), 1)  # refuses to double-load
        self.assertEqual(self.run_cli("pnl"), 0)
        out = os.path.join(self.td.name, "r.md")
        self.assertEqual(self.run_cli("report", "--year", "2026", "--out", out), 0)
        self.assertIn("NET PROFIT", open(out).read())
        out_html = os.path.join(self.td.name, "r.html")
        self.assertEqual(self.run_cli("report", "--year", "2026", "--format", "html", "--out", out_html), 0)
        self.assertIn("<html", open(out_html).read())
    def test_full_workflow(self):
        self.assertEqual(self.run_cli("lot", "--sku", "A", "--qty", "3", "--unit-cost", "5.00", "--date", "2026-01-01"), 0)
        self.assertEqual(self.run_cli("sale", "--date", "2026-01-10", "--amount", "25.00", "--sku", "A", "--fee", "3.38", "--shipping", "6.00"), 0)
        self.assertEqual(self.run_cli("mileage", "--date", "2026-01-11", "--miles", "20", "--purpose", "sourcing"), 0)
        self.assertEqual(self.run_cli("add", "--date", "2026-01-12", "--type", "expense", "--category", "packaging", "--amount", "9.99", "--description", "mailers", "--receipt"), 0)
        for cmd in (["alerts"], ["inventory"], ["skus"],
                    ["reconcile-1099k", "--reported", "25.00", "--year", "2026"]):
            self.assertEqual(self.run_cli(*cmd), 0)
        out = os.path.join(self.td.name, "ledger.csv")
        self.assertEqual(self.run_cli("export", "--out", out), 0)
        self.assertIn("sale", open(out).read())
    def test_import_and_errors(self):
        f = os.path.join(self.td.name, "in.csv")
        open(f, "w").write("date,type,amount,description\n2026-02-01,sale,10.00,thing\n")
        self.assertEqual(self.run_cli("import", f), 0)
        self.assertEqual(self.run_cli("import", os.path.join(self.td.name, "missing.csv")), 1)
        self.assertEqual(self.run_cli("add", "--date", "2026-01-01", "--type", "bogus", "--amount", "1"), 1)

if __name__ == "__main__":
    unittest.main()
