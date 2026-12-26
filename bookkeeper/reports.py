"""Terminal / Markdown / JSON / self-contained HTML reports."""
from __future__ import annotations
import html, json
from .ledger import (profit_and_loss, quarterly_pnl, estimated_tax,
                     sku_profitability, inventory_value, alerts, schedule_c_summary)
from .money import fmt

def _rows(p):
    return [("Gross sales", p["gross_sales_cents"]), ("Refunds", -p["refunds_cents"]),
            ("Other income", p["other_income_cents"]), ("Net revenue", p["net_revenue_cents"]),
            ("Cost of goods sold", -p["cogs_cents"]), ("Gross profit", p["gross_profit_cents"]),
            ("Platform fees", -p["fees_cents"]), ("Shipping", -p["shipping_cents"]),
            ("Expenses", -p["expenses_cents"]),
            ("Mileage deduction", -p["mileage_deduction_cents"]),
            ("NET PROFIT", p["net_profit_cents"])]

def pnl_text(data, start=None, end=None):
    p = profit_and_loss(data, start, end)
    lines = [f"Profit & Loss {start or 'all time'} to {end or 'today'}", "-" * 44]
    lines += [f"{name:<24}{fmt(v):>14}" for name, v in _rows(p)]
    lines.append(f"Net margin: {p['net_margin_pct']}%   Miles: {p['miles']}")
    return "\n".join(lines)

def full_report_md(data, year):
    p = profit_and_loss(data, f"{year}-01-01", f"{year}-12-31")
    tax = estimated_tax(p["net_profit_cents"], data["settings"]["income_tax_rate_pct"])
    out = [f"# {data['settings']['business_name']} — {year} Bookkeeping Report", "",
           "## Profit & Loss", "", "| Item | Amount |", "|---|---|"]
    out += [f"| {n} | {fmt(v)} |" for n, v in _rows(p)]
    out += [f"\nNet margin **{p['net_margin_pct']}%**.", "", "## Quarters", "",
            "| Quarter | Revenue | Net profit |", "|---|---|---|"]
    for q, qp in quarterly_pnl(data, year).items():
        out.append(f"| Q{q} | {fmt(qp['net_revenue_cents'])} | {fmt(qp['net_profit_cents'])} |")
    out += ["", "## Estimated tax (planning aid, not tax advice)", "",
            f"- Self-employment tax: {fmt(tax['se_tax_cents'])}",
            f"- Income tax estimate: {fmt(tax['income_tax_cents'])}",
            f"- Total: **{fmt(tax['total_cents'])}** ({fmt(tax['quarterly_cents'])} per quarter)",
            "", "## Schedule C lines", "", "| Line | Amount |", "|---|---|"]
    out += [f"| {k} | {fmt(v)} |" for k, v in schedule_c_summary(data, year).items()]
    out += ["", "## SKU profitability (worst first)", "",
            "| SKU | Units | Revenue | Profit | Margin |", "|---|---|---|---|---|"]
    for sku, v in sku_profitability(data).items():
        out.append(f"| {sku} | {v['units']} | {fmt(v['revenue'])} | {fmt(v['profit_cents'])} | {v['margin_pct']}% |")
    inv = inventory_value(data)
    out += ["", "## Inventory on hand (FIFO cost)", ""]
    out += [f"- {s}: {v['units']} units, {fmt(v['value_cents'])}" for s, v in inv.items()] or ["- none"]
    out += ["", "## Alerts", ""]
    out += [f"- [{sev}] {msg}" for sev, msg in alerts(data)] or ["- none"]
    return "\n".join(out) + "\n"

def full_report_html(data, year):
    md = full_report_md(data, year)
    body = []
    for line in md.splitlines():
        if line.startswith("# "):
            body.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("|") and "---" not in line:
            cells = [c.strip() for c in line.strip("|").split("|")]
            body.append("<div class='row'>" + "".join(
                f"<span>{html.escape(c)}</span>" for c in cells) + "</div>")
        elif line.strip():
            body.append(f"<p>{html.escape(line.lstrip('- '))}</p>")
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{year} Bookkeeping Report</title><style>"
            "body{font-family:system-ui,sans-serif;max-width:820px;margin:2rem auto;padding:0 1rem;color:#14213d}"
            "h1{color:#0a1931}h2{border-bottom:3px solid #ffc400;padding-bottom:.3rem}"
            ".row{display:flex;justify-content:space-between;border-bottom:1px solid #ddd;padding:.35rem 0}"
            "</style></head><body>" + "\n".join(body) + "</body></html>\n")

def report_json(data, year):
    p = profit_and_loss(data, f"{year}-01-01", f"{year}-12-31")
    return json.dumps({"year": year, "pnl": p,
                       "estimated_tax": estimated_tax(p["net_profit_cents"],
                                                      data["settings"]["income_tax_rate_pct"]),
                       "sku_profitability": sku_profitability(data),
                       "inventory": inventory_value(data),
                       "schedule_c": schedule_c_summary(data, year),
                       "alerts": alerts(data)}, indent=2)
