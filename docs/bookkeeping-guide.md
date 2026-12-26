# Reseller bookkeeping guide

## Weekly habit (10 minutes)
1. Export transactions from eBay Seller Hub / Etsy and `import` the CSV.
2. Record inventory purchases as lots the day you buy them (`lot`).
3. Log sourcing miles the same day (`mileage`) — the IRS wants a contemporaneous log.
4. Run `alerts` and fix uncategorized rows and missing receipts.

## Why FIFO COGS matters
If you buy the same item at $12 in January and $18 in March, the January
units are treated as sold first. Guessing an "average cost" overstates or
understates profit and will not match your inventory count at year end.

## 1099-K forms
The gross amount on a 1099-K includes refunds you later paid, platform fees
and sales tax the marketplace collected for the state. It is never your
profit. Run `reconcile-1099k --reported <form amount>` to see the bridge
from the form to your books.

## Quarterly taxes
`report` estimates self-employment tax (15.3% on 92.35% of profit) plus a
flat income-tax rate you configure. It is a planning aid, not tax advice —
confirm figures with a tax professional.
