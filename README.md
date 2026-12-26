# Marketplace Seller Bookkeeper

**Free, local bookkeeping built for eBay, Etsy and marketplace resellers** —
FIFO cost of goods, mileage log, Schedule C categories, quarterly tax
estimates and 1099-K reconciliation, in one Python CLI with zero
dependencies and no account. Your sales data never leaves your computer.

## The problem it fills

Resellers constantly search for a simple way to know their real profit and
survive tax season. The tools that understand marketplace selling are paid
SaaS (Seller Ledger, A2X, Link My Books, QuickBooks — roughly $15–40/month),
general accounting apps do not understand FIFO inventory lots, sourcing
mileage or why a 1099-K gross amount is not profit, and spreadsheets break
the moment the same item is bought twice at different prices. This tool is
the free, local, reseller-shaped middle ground.

## Who it helps

- eBay / Etsy / Mercari / Poshmark / Facebook Marketplace resellers
- Thrift, estate-sale and wholesale flippers tracking inventory lots
- Freelance marketplace sellers who need clean books for a tax preparer
- Anyone who received a 1099-K and panicked at the gross amount

## Features

- **Ledger** — sales, refunds, fees, shipping, expenses, purchases, payouts
  and marketplace-collected tax, in exact integer cents (no float drift)
- **FIFO inventory** — buy the same SKU at different prices; oldest lots are
  sold first, COGS is booked automatically with every sale
- **One-command sales** — `sale` books revenue + FIFO COGS + platform fee +
  shipping label together, and warns if units have no inventory lot
- **Profit & loss** — monthly, quarterly and yearly, with net margin
- **Mileage log** — contemporaneous sourcing-trip log at a configurable
  standard-mileage rate
- **Estimated tax** — self-employment tax (15.3% on 92.35% of profit) plus a
  configurable income-tax rate, split into quarterly payments
- **Schedule C mapping** — expenses grouped onto US Schedule C lines
- **1099-K reconciliation** — shows exactly how refunds, fees and collected
  sales tax bridge the form's gross amount back to your books
- **SKU profitability** — worst-performing products first, after COGS, fees
  and shipping
- **CSV import/export** — eBay/Etsy-style headers auto-detected, duplicate
  rows refused, bad rows reported without losing the file
- **Alerts** — uncategorized rows, expenses ≥ $75 with no receipt noted,
  sales with no COGS, money-losing SKUs, cash tied up in inventory
- **Reports** — terminal, Markdown, self-contained HTML and JSON
- **Safe storage** — atomic JSON file with automatic `.bak` backup

## Quick start

Requires Python 3.9+. No packages to install.

```bash
git clone https://github.com/hasnaat-anjum/marketplace-seller-bookkeeper.git
cd marketplace-seller-bookkeeper

# See it work with demo data
python3 main.py --db demo.json demo
python3 main.py --db demo.json pnl
python3 main.py --db demo.json report --year 2026

# Start your real books
python3 main.py lot --sku DENIM-JACKET --qty 4 --unit-cost 12.00 --date 2026-01-05 --source "Thrift store"
python3 main.py sale --date 2026-01-15 --amount 64.99 --channel ebay --sku DENIM-JACKET --fee 8.91 --shipping 9.50
python3 main.py mileage --date 2026-01-05 --miles 42 --purpose "Thrift sourcing run"
python3 main.py add --date 2026-01-08 --type expense --category packaging --amount 42.00 --description "Boxes and mailers" --receipt
python3 main.py import examples/ebay-transactions.csv --channel ebay
python3 main.py alerts
python3 main.py reconcile-1099k --reported 1214.90 --year 2026
python3 main.py report --year 2026 --format html --out report-2026.html
```

## Demo numbers

The built-in demo (a small eBay/Etsy reseller, Jan–Jun 2026) produces:
gross sales **$1,161.80**, COGS **$262.50**, fees **$138.55**, shipping
**$126.00**, mileage deduction **$94.50** (135 miles), net profit
**$283.27** at a **25.23%** margin. See `examples/sample-report.md`.

## Project structure

```
bookkeeper/
  money.py      integer-cent parsing/formatting
  store.py      atomic JSON store with backup
  ledger.py     transactions, FIFO lots, mileage, P&L, tax, 1099-K, alerts
  importer.py   CSV import (header aliases) and export
  reports.py    terminal / Markdown / HTML / JSON reports
  demo.py       realistic demo dataset
  cli.py        command-line interface
tests/          unittest suite (24 tests)
examples/       sample CSV, ledger export and generated report
docs/           reseller bookkeeping guide
```

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## Notes

- Tax figures are planning estimates, not tax advice. Confirm with a
  qualified tax professional; mileage and fee rates change over time and
  are configurable in the data file's `settings`.
- Amounts are stored as positive cents with the transaction type giving the
  direction, so imports from different marketplaces stay comparable.

## Author

Built by [Hasnaat Anjum](https://github.com/hasnaat-anjum) — AI Automation,
Digital Marketing, SEO, eBay Dropshipping and Frontend Development.
Part of a daily open-source project series for freelancers, sellers and
small businesses.

## License

MIT — see [LICENSE](LICENSE).
