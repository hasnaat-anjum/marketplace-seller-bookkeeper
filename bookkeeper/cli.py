"""Command-line interface: python3 -m bookkeeper <command> ..."""
from __future__ import annotations
import argparse, json, sys
from .store import Store
from .money import parse_money, fmt
from . import ledger, reports
from .importer import import_csv, export_csv
from .demo import load_demo

def main(argv=None):
    ap = argparse.ArgumentParser(prog="bookkeeper",
        description="Marketplace Seller Bookkeeper — local bookkeeping for eBay/Etsy/marketplace resellers")
    ap.add_argument("--db", default="bookkeeper.json", help="data file (default bookkeeper.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="load demo data into an empty database")
    p = sub.add_parser("add", help="add a transaction")
    p.add_argument("--date", required=True); p.add_argument("--type", required=True)
    p.add_argument("--amount", required=True); p.add_argument("--channel", default="other")
    p.add_argument("--category", default=""); p.add_argument("--description", default="")
    p.add_argument("--sku", default=""); p.add_argument("--qty", type=int, default=0)
    p.add_argument("--receipt", action="store_true")
    p = sub.add_parser("sale", help="record a sale with FIFO COGS, fee and shipping")
    p.add_argument("--date", required=True); p.add_argument("--amount", required=True)
    p.add_argument("--channel", default="ebay"); p.add_argument("--sku", default="")
    p.add_argument("--qty", type=int, default=1); p.add_argument("--fee", default="0")
    p.add_argument("--shipping", default="0"); p.add_argument("--description", default="")
    p = sub.add_parser("lot", help="add an inventory purchase lot")
    p.add_argument("--sku", required=True); p.add_argument("--qty", type=int, required=True)
    p.add_argument("--unit-cost", required=True); p.add_argument("--date", required=True)
    p.add_argument("--source", default="")
    p = sub.add_parser("mileage", help="log business miles")
    p.add_argument("--date", required=True); p.add_argument("--miles", type=float, required=True)
    p.add_argument("--purpose", default="")
    p = sub.add_parser("import", help="import a CSV (eBay/Etsy/generic headers)")
    p.add_argument("file"); p.add_argument("--channel", default="ebay")
    p.add_argument("--type", default="sale")
    p = sub.add_parser("pnl", help="profit & loss")
    p.add_argument("--from", dest="start"); p.add_argument("--to", dest="end")
    p = sub.add_parser("report", help="full year report")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--format", choices=["md", "html", "json"], default="md")
    p.add_argument("--out")
    p = sub.add_parser("reconcile-1099k", help="explain a 1099-K gross amount from your books")
    p.add_argument("--reported", required=True); p.add_argument("--channel")
    p.add_argument("--year", type=int)
    sub.add_parser("alerts"); sub.add_parser("inventory"); sub.add_parser("skus")
    p = sub.add_parser("export", help="export ledger CSV"); p.add_argument("--out")
    args = ap.parse_args(argv)
    store, data = Store(args.db), None
    data = store.data
    try:
        if args.cmd == "demo":
            if data["transactions"]:
                print("Database already has data; demo not loaded."); return 1
            load_demo(data); store.save(); print("Demo data loaded.")
        elif args.cmd == "add":
            tx = ledger.add_transaction(data, date_s=args.date, type_=args.type,
                amount_cents=parse_money(args.amount), channel=args.channel,
                category=args.category, description=args.description, sku=args.sku,
                qty=args.qty, receipt=args.receipt)
            store.save(); print(f"Added {tx['type']} {fmt(tx['amount_cents'])} ({tx['id']})")
        elif args.cmd == "sale":
            r = ledger.record_sale(data, date_s=args.date, amount_cents=parse_money(args.amount),
                channel=args.channel, sku=args.sku, qty=args.qty,
                fee_cents=parse_money(args.fee), shipping_cents=parse_money(args.shipping),
                description=args.description)
            store.save()
            print(f"Sale recorded. FIFO COGS {fmt(r['cogs_cents'])}"
                  + (f" WARNING: {r['cogs_shortfall_qty']} units had no inventory lot"
                     if r["cogs_shortfall_qty"] else ""))
        elif args.cmd == "lot":
            ledger.add_lot(data, sku=args.sku, qty=args.qty,
                           unit_cost_cents=parse_money(args.unit_cost),
                           date_s=args.date, source=args.source)
            store.save(); print(f"Lot added: {args.qty} x {args.sku}")
        elif args.cmd == "mileage":
            e = ledger.add_mileage(data, date_s=args.date, miles=args.miles, purpose=args.purpose)
            store.save(); print(f"{e['miles']} miles = {fmt(e['deduction_cents'])} deduction")
        elif args.cmd == "import":
            with open(args.file, encoding="utf-8-sig") as fh:
                result = import_csv(data, fh.read(), args.channel, args.type)
            store.save(); print(json.dumps(result, indent=2))
        elif args.cmd == "pnl":
            print(reports.pnl_text(data, args.start, args.end))
        elif args.cmd == "report":
            text = {"md": reports.full_report_md, "html": reports.full_report_html,
                    "json": reports.report_json}[args.format](data, args.year)
            if args.out:
                open(args.out, "w", encoding="utf-8").write(text); print(f"Wrote {args.out}")
            else:
                print(text)
        elif args.cmd == "reconcile-1099k":
            r = ledger.reconcile_1099k(data, parse_money(args.reported), args.channel, args.year)
            for k, v in r.items():
                print(f"{k}: {fmt(v) if isinstance(v, int) and not isinstance(v, bool) else v}")
            print("1099-K gross is not profit — refunds, fees and collected tax come out of it.")
        elif args.cmd == "alerts":
            for sev, msg in ledger.alerts(data) or [("info", "No alerts — books look clean")]:
                print(f"[{sev}] {msg}")
        elif args.cmd == "inventory":
            for sku, v in ledger.inventory_value(data).items():
                print(f"{sku}: {v['units']} units, {fmt(v['value_cents'])} at cost")
        elif args.cmd == "skus":
            for sku, v in ledger.sku_profitability(data).items():
                print(f"{sku}: {v['units']} sold, revenue {fmt(v['revenue'])}, "
                      f"profit {fmt(v['profit_cents'])} ({v['margin_pct']}%)")
        elif args.cmd == "export":
            text = export_csv(data)
            if args.out:
                open(args.out, "w", encoding="utf-8").write(text); print(f"Wrote {args.out}")
            else:
                print(text, end="")
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr); return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
