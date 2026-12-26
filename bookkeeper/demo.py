"""Realistic demo year for a small eBay/Etsy reseller."""
from .ledger import add_lot, add_mileage, add_transaction, record_sale

def load_demo(data):
    data["settings"]["business_name"] = "Demo Reselling Co"
    # Inventory bought at thrift/wholesale, two lots of one SKU (FIFO matters).
    add_lot(data, sku="VINTAGE-DENIM-JACKET", qty=4, unit_cost_cents=1200, date_s="2026-01-05", source="Thrift store")
    add_lot(data, sku="VINTAGE-DENIM-JACKET", qty=6, unit_cost_cents=1800, date_s="2026-03-02", source="Wholesale")
    add_lot(data, sku="RETRO-GAME-CONSOLE", qty=3, unit_cost_cents=4500, date_s="2026-01-12", source="Estate sale")
    add_lot(data, sku="CERAMIC-VASE", qty=10, unit_cost_cents=600, date_s="2026-02-01", source="Craft fair")
    add_lot(data, sku="PHONE-CASE-BULK", qty=50, unit_cost_cents=150, date_s="2026-01-20", source="Supplier")
    sales = [
        ("2026-01-15", "ebay", "VINTAGE-DENIM-JACKET", 1, 6499, 891, 950),
        ("2026-01-28", "etsy", "CERAMIC-VASE", 2, 7800, 741, 1100),
        ("2026-02-10", "ebay", "RETRO-GAME-CONSOLE", 1, 14999, 2012, 1400),
        ("2026-02-22", "ebay", "PHONE-CASE-BULK", 5, 4995, 692, 650),
        ("2026-03-08", "ebay", "VINTAGE-DENIM-JACKET", 2, 12498, 1687, 1500),
        ("2026-03-19", "etsy", "CERAMIC-VASE", 3, 11700, 1112, 1300),
        ("2026-04-04", "ebay", "RETRO-GAME-CONSOLE", 1, 13999, 1882, 1400),
        ("2026-04-18", "facebook", "VINTAGE-DENIM-JACKET", 1, 5500, 0, 0),
        ("2026-05-06", "ebay", "PHONE-CASE-BULK", 8, 7992, 1089, 800),
        ("2026-05-21", "etsy", "CERAMIC-VASE", 2, 8200, 779, 1100),
        ("2026-06-11", "ebay", "VINTAGE-DENIM-JACKET", 1, 5999, 825, 950),
        ("2026-06-25", "ebay", "RETRO-GAME-CONSOLE", 1, 15999, 2145, 1450),
    ]
    for d, ch, sku, qty, amt, fee, ship in sales:
        record_sale(data, date_s=d, channel=ch, sku=sku, qty=qty, amount_cents=amt,
                    fee_cents=fee, shipping_cents=ship, description=f"{sku} sale")
    add_transaction(data, date_s="2026-03-25", type_="refund", channel="etsy",
                    sku="CERAMIC-VASE", amount_cents=3900, description="Vase arrived cracked")
    add_transaction(data, date_s="2026-06-25", type_="tax_collected", channel="ebay",
                    amount_cents=5210, description="Marketplace-collected sales tax (not income)")
    for d, cat, amt, desc, receipt in [
            ("2026-01-08", "packaging", 4200, "Boxes and bubble mailers", True),
            ("2026-02-03", "software", 1999, "Listing tool subscription", True),
            ("2026-03-15", "promoted_listings", 3500, "eBay Promoted Listings", True),
            ("2026-04-09", "storage", 7500, "Storage unit (April)", False),
            ("2026-05-02", "supplies", 2600, "Tape, labels, scale batteries", True),
            ("2026-06-02", "software", 1999, "Listing tool subscription", True)]:
        add_transaction(data, date_s=d, type_="expense", category=cat, amount_cents=amt,
                        description=desc, receipt=receipt)
    add_mileage(data, date_s="2026-01-05", miles=42, purpose="Thrift sourcing run")
    add_mileage(data, date_s="2026-02-14", miles=68, purpose="Estate sales")
    add_mileage(data, date_s="2026-04-20", miles=25, purpose="Post office + storage")
    return data
