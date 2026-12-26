"""CSV import with header aliases (eBay/Etsy payout exports + generic)."""
from __future__ import annotations
import csv, io
from .ledger import add_transaction
from .money import parse_money

ALIASES = {
    "date": ["date", "transaction date", "sale date", "order date", "created"],
    "type": ["type", "transaction type", "kind"],
    "amount": ["amount", "gross amount", "total", "net amount", "price", "sold for"],
    "description": ["description", "item title", "title", "memo", "notes"],
    "channel": ["channel", "marketplace", "platform"],
    "category": ["category"],
    "sku": ["sku", "custom label", "item id"],
    "qty": ["qty", "quantity", "units"],
}
TYPE_MAP = {"order": "sale", "sale": "sale", "sold": "sale", "refund": "refund",
            "return": "refund", "fee": "fee", "final value fee": "fee",
            "shipping": "shipping", "shipping label": "shipping",
            "expense": "expense", "purchase": "purchase", "payout": "payout",
            "transfer": "payout", "other income": "other_income",
            "sales tax": "tax_collected", "tax": "tax_collected"}

def _norm(h): return " ".join(str(h).strip().lower().replace("_", " ").split())

def import_csv(data, text, default_channel="ebay", default_type="sale"):
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return {"imported": 0, "skipped": 0, "errors": ["no header row"]}
    colmap = {}
    for field in reader.fieldnames:
        n = _norm(field)
        for key, names in ALIASES.items():
            if n in names and key not in colmap:
                colmap[key] = field
    if "date" not in colmap or "amount" not in colmap:
        return {"imported": 0, "skipped": 0,
                "errors": [f"need date + amount columns, found {reader.fieldnames}"]}
    imported = skipped = 0
    errors = []
    for i, row in enumerate(reader, start=2):
        try:
            raw_type = _norm(row.get(colmap.get("type", ""), "") or default_type)
            type_ = TYPE_MAP.get(raw_type, default_type)
            add_transaction(
                data, date_s=(row[colmap["date"]] or "").strip()[:10], type_=type_,
                amount_cents=abs(parse_money(row[colmap["amount"]])),
                channel=_norm(row.get(colmap.get("channel", ""), "") or default_channel).replace(" ", ""),
                category=_norm(row.get(colmap.get("category", ""), "")).replace(" ", "_"),
                description=(row.get(colmap.get("description", ""), "") or "").strip(),
                sku=(row.get(colmap.get("sku", ""), "") or "").strip(),
                qty=int(float(row.get(colmap.get("qty", ""), "") or 0)))
            imported += 1
        except Exception as exc:  # row-level tolerance: never lose the file
            skipped += 1
            errors.append(f"row {i}: {exc}")
    return {"imported": imported, "skipped": skipped, "errors": errors}

def export_csv(data):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "type", "channel", "category", "amount", "sku", "qty", "description"])
    for tx in data["transactions"]:
        w.writerow([tx["date"], tx["type"], tx["channel"], tx["category"],
                    f"{tx['amount_cents'] / 100:.2f}", tx["sku"], tx["qty"], tx["description"]])
    return buf.getvalue()
