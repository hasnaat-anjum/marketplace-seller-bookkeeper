"""Ledger, FIFO inventory, mileage, P&L, tax and 1099-K reconciliation."""
from __future__ import annotations
import hashlib
from collections import defaultdict
from datetime import date

TX_TYPES = {"sale", "refund", "fee", "shipping", "expense", "purchase",
            "payout", "other_income", "tax_collected"}
# Schedule C (US sole proprietor) line mapping for common reseller categories.
SCHEDULE_C = {
    "advertising": "Line 8 Advertising", "promoted_listings": "Line 8 Advertising",
    "office": "Line 18 Office expenses", "supplies": "Line 22 Supplies",
    "packaging": "Line 22 Supplies", "shipping": "Line 27a Other expenses (shipping)",
    "fees": "Line 10 Commissions and fees", "platform_fees": "Line 10 Commissions and fees",
    "software": "Line 27a Other expenses (software/subscriptions)",
    "phone": "Line 25 Utilities", "internet": "Line 25 Utilities",
    "storage": "Line 20b Rent (other business property)",
    "equipment": "Line 13 Depreciation / Section 179",
    "education": "Line 27a Other expenses (education)",
    "mileage": "Line 44 Vehicle / standard mileage",
    "cogs": "Line 4 Cost of goods sold", "inventory": "Line 35 Inventory",
    "uncategorized": "Needs review",
}
CHANNELS = {"ebay", "etsy", "amazon", "facebook", "mercari", "poshmark",
            "depop", "vinted", "whatnot", "other", "direct"}

def _d(s: str) -> date:
    return date.fromisoformat(str(s)[:10])

def tx_hash(tx: dict) -> str:
    raw = "|".join(str(tx.get(k, "")) for k in
                   ("date", "type", "channel", "amount_cents", "description", "sku"))
    return hashlib.sha256(raw.encode()).hexdigest()[:16]

def add_transaction(data: dict, *, date_s, type_, amount_cents, channel="other",
                    category="", description="", sku="", qty=0, receipt=False) -> dict:
    if type_ not in TX_TYPES:
        raise ValueError(f"unknown type {type_!r}; choose from {sorted(TX_TYPES)}")
    _d(date_s)  # validate
    if not category:
        category = {"fee": "platform_fees", "shipping": "shipping",
                    "purchase": "inventory", "sale": "sales",
                    "refund": "refunds", "tax_collected": "sales_tax", "payout": "payouts", "other_income": "other_income"}.get(type_, "uncategorized")
    tx = {"date": str(date_s)[:10], "type": type_, "channel": channel.lower(),
          "category": category.lower(), "amount_cents": int(amount_cents),
          "description": description, "sku": sku, "qty": int(qty),
          "receipt": bool(receipt)}
    tx["id"] = tx_hash(tx)
    if any(t["id"] == tx["id"] for t in data["transactions"]):
        raise ValueError("duplicate transaction (same date/type/amount/description)")
    data["transactions"].append(tx)
    data["transactions"].sort(key=lambda t: t["date"])
    return tx

# --- FIFO inventory -------------------------------------------------------
def add_lot(data, *, sku, qty, unit_cost_cents, date_s, source=""):
    if qty <= 0:
        raise ValueError("lot qty must be positive")
    lot = {"sku": sku, "qty": int(qty), "remaining": int(qty),
           "unit_cost_cents": int(unit_cost_cents), "date": str(date_s)[:10],
           "source": source}
    data["lots"].append(lot)
    data["lots"].sort(key=lambda l: l["date"])
    return lot

def consume_fifo(data, sku, qty):
    """Consume oldest lots first. Returns (cogs_cents, shortfall_qty)."""
    need, cogs = int(qty), 0
    for lot in sorted(data["lots"], key=lambda l: l["date"]):
        if lot["sku"] != sku or need == 0:
            continue
        take = min(need, lot["remaining"])
        lot["remaining"] -= take
        cogs += take * lot["unit_cost_cents"]
        need -= take
    return cogs, need

def inventory_value(data):
    by_sku = defaultdict(lambda: {"units": 0, "value_cents": 0})
    for lot in data["lots"]:
        if lot["remaining"]:
            by_sku[lot["sku"]]["units"] += lot["remaining"]
            by_sku[lot["sku"]]["value_cents"] += lot["remaining"] * lot["unit_cost_cents"]
    return dict(by_sku)

# --- Mileage --------------------------------------------------------------
def add_mileage(data, *, date_s, miles, purpose="", rate_cents=None):
    _d(date_s)
    if miles <= 0:
        raise ValueError("miles must be positive")
    rate = rate_cents if rate_cents is not None else data["settings"]["mileage_rate_cents"]
    entry = {"date": str(date_s)[:10], "miles": float(miles), "purpose": purpose,
             "rate_cents": int(rate),
             "deduction_cents": round(float(miles) * int(rate))}
    data["mileage"].append(entry)
    data["mileage"].sort(key=lambda m: m["date"])
    return entry

# --- Profit & loss --------------------------------------------------------
def _in_range(d, start, end):
    return (start is None or d >= start) and (end is None or d <= end)

def profit_and_loss(data, start=None, end=None):
    """COGS comes from explicit 'cogs' expense rows recorded at sale time
    (see record_sale) so P&L is a pure function of the ledger."""
    t = defaultdict(int)
    for tx in data["transactions"]:
        if not _in_range(tx["date"], start, end):
            continue
        a = abs(tx["amount_cents"])
        if tx["type"] == "sale":
            t["gross_sales"] += a
        elif tx["type"] == "refund":
            t["refunds"] += a
        elif tx["type"] == "other_income":
            t["other_income"] += a
        elif tx["type"] == "fee":
            t["fees"] += a
        elif tx["type"] == "shipping":
            t["shipping"] += a
        elif tx["type"] == "expense":
            if tx["category"] == "cogs":
                t["cogs"] += a
            else:
                t["expenses"] += a
                t[f"exp:{tx['category']}"] += a
        elif tx["type"] == "tax_collected":
            t["tax_collected"] += a
    mileage = sum(m["deduction_cents"] for m in data["mileage"]
                  if _in_range(m["date"], start, end))
    miles = sum(m["miles"] for m in data["mileage"] if _in_range(m["date"], start, end))
    net_revenue = t["gross_sales"] - t["refunds"] + t["other_income"]
    gross_profit = net_revenue - t["cogs"]
    net_profit = gross_profit - t["fees"] - t["shipping"] - t["expenses"] - mileage
    return {"gross_sales_cents": t["gross_sales"], "refunds_cents": t["refunds"],
            "other_income_cents": t["other_income"], "net_revenue_cents": net_revenue,
            "cogs_cents": t["cogs"], "gross_profit_cents": gross_profit,
            "fees_cents": t["fees"], "shipping_cents": t["shipping"],
            "expenses_cents": t["expenses"], "mileage_deduction_cents": mileage,
            "miles": miles, "tax_collected_cents": t["tax_collected"],
            "net_profit_cents": net_profit,
            "net_margin_pct": round(100 * net_profit / net_revenue, 2) if net_revenue else 0.0,
            "expense_by_category": {k[4:]: v for k, v in t.items() if k.startswith("exp:")}}

def record_sale(data, *, date_s, amount_cents, channel="ebay", sku="", qty=1,
                description="", fee_cents=0, shipping_cents=0):
    """One call books a sale + its FIFO COGS + fee + shipping rows."""
    tx = add_transaction(data, date_s=date_s, type_="sale", amount_cents=amount_cents,
                         channel=channel, sku=sku, qty=qty, description=description)
    cogs, shortfall = (consume_fifo(data, sku, qty) if sku and qty else (0, 0))
    if cogs:
        add_transaction(data, date_s=date_s, type_="expense", category="cogs",
                        amount_cents=cogs, channel=channel, sku=sku, qty=qty,
                        description=f"COGS (FIFO) {sku} x{qty}")
    if fee_cents:
        add_transaction(data, date_s=date_s, type_="fee", amount_cents=fee_cents,
                        channel=channel, sku=sku, description=f"Platform fee {sku}")
    if shipping_cents:
        add_transaction(data, date_s=date_s, type_="shipping", amount_cents=shipping_cents,
                        channel=channel, sku=sku, description=f"Shipping label {sku}")
    return {"sale": tx, "cogs_cents": cogs, "cogs_shortfall_qty": shortfall}

def monthly_pnl(data, year):
    return {m: profit_and_loss(data, f"{year}-{m:02d}-01", f"{year}-{m:02d}-31")
            for m in range(1, 13)}

def quarterly_pnl(data, year):
    out = {}
    for q in range(1, 5):
        sm, em = (q - 1) * 3 + 1, q * 3
        out[q] = profit_and_loss(data, f"{year}-{sm:02d}-01", f"{year}-{em:02d}-31")
    return out

def estimated_tax(net_profit_cents, income_tax_rate_pct=12.0):
    """Rough US estimate: SE tax 15.3% on 92.35% of profit + flat income tax.
    Planning aid only, not tax advice."""
    if net_profit_cents <= 0:
        return {"se_tax_cents": 0, "income_tax_cents": 0, "total_cents": 0,
                "quarterly_cents": 0}
    se = round(net_profit_cents * 0.9235 * 0.153)
    taxable = net_profit_cents - round(se / 2)  # half of SE tax is deductible
    income = round(max(taxable, 0) * income_tax_rate_pct / 100)
    total = se + income
    return {"se_tax_cents": se, "income_tax_cents": income, "total_cents": total,
            "quarterly_cents": round(total / 4)}

def sku_profitability(data):
    agg = defaultdict(lambda: {"revenue": 0, "cogs": 0, "fees": 0, "shipping": 0, "units": 0})
    for tx in data["transactions"]:
        if not tx["sku"]:
            continue
        a = abs(tx["amount_cents"])
        if tx["type"] == "sale":
            agg[tx["sku"]]["revenue"] += a; agg[tx["sku"]]["units"] += tx["qty"]
        elif tx["type"] == "refund":
            agg[tx["sku"]]["revenue"] -= a
        elif tx["type"] == "fee":
            agg[tx["sku"]]["fees"] += a
        elif tx["type"] == "shipping":
            agg[tx["sku"]]["shipping"] += a
        elif tx["type"] == "expense" and tx["category"] == "cogs":
            agg[tx["sku"]]["cogs"] += a
    out = {}
    for sku, v in agg.items():
        profit = v["revenue"] - v["cogs"] - v["fees"] - v["shipping"]
        out[sku] = {**v, "profit_cents": profit,
                    "margin_pct": round(100 * profit / v["revenue"], 2) if v["revenue"] else 0.0}
    return dict(sorted(out.items(), key=lambda kv: kv[1]["profit_cents"]))

def reconcile_1099k(data, reported_gross_cents, channel=None, year=None):
    """1099-K gross is NOT profit: it includes refunds, fees and sales tax
    the marketplace collected. Show exactly how books explain the form."""
    gross = refunds = fees = tax = 0
    for tx in data["transactions"]:
        if channel and tx["channel"] != channel:
            continue
        if year and not tx["date"].startswith(str(year)):
            continue
        a = abs(tx["amount_cents"])
        if tx["type"] == "sale": gross += a
        elif tx["type"] == "refund": refunds += a
        elif tx["type"] == "fee": fees += a
        elif tx["type"] == "tax_collected": tax += a
    explained = gross + tax  # marketplaces include collected tax in gross
    diff = reported_gross_cents - explained
    return {"reported_gross_cents": reported_gross_cents, "book_gross_cents": gross,
            "tax_collected_cents": tax, "refunds_cents": refunds, "fees_cents": fees,
            "unexplained_diff_cents": diff,
            "matches": abs(diff) <= 100,
            "net_after_refunds_fees_tax_cents": reported_gross_cents - refunds - fees - tax}

def alerts(data):
    out = []
    for tx in data["transactions"]:
        if tx["category"] == "uncategorized":
            out.append(("warning", f"Uncategorized {tx['type']} on {tx['date']}: {tx['description'] or tx['id']}"))
        if tx["type"] in ("expense", "purchase") and abs(tx["amount_cents"]) >= 7500 and not tx["receipt"]:
            out.append(("warning", f"No receipt noted for {tx['date']} {tx['description'] or tx['category']} (>= $75)"))
    sold_skus = {t["sku"] for t in data["transactions"] if t["type"] == "sale" and t["sku"]}
    cogs_skus = {t["sku"] for t in data["transactions"]
                 if t["type"] == "expense" and t["category"] == "cogs"}
    for sku in sorted(sold_skus - cogs_skus):
        out.append(("critical", f"Sales of {sku} have no COGS recorded — profit is overstated"))
    for sku, v in sku_profitability(data).items():
        if v["revenue"] and v["profit_cents"] < 0:
            out.append(("critical", f"{sku} loses money after COGS/fees/shipping"))
    inv = inventory_value(data)
    for sku, v in inv.items():
        if v["value_cents"] >= 50000:
            out.append(("info", f"{sku}: {v['units']} units tied up in inventory"))
    return out

def schedule_c_summary(data, year=None):
    lines = defaultdict(int)
    for tx in data["transactions"]:
        if year and not tx["date"].startswith(str(year)):
            continue
        if tx["type"] in ("expense", "fee", "shipping"):
            lines[SCHEDULE_C.get(tx["category"], "Line 27a Other expenses")] += abs(tx["amount_cents"])
    mileage = sum(m["deduction_cents"] for m in data["mileage"]
                  if not year or m["date"].startswith(str(year)))
    if mileage:
        lines[SCHEDULE_C["mileage"]] += mileage
    return dict(sorted(lines.items()))
