"""What to read from each kind of document, how to ask for it, and which rules must hold."""
import re
from dataclasses import dataclass, field

from .gstin import is_valid


@dataclass(frozen=True)
class Schema:
    fields: dict            # name -> amount / date / id
    prompts: dict           # "A" plain, "B" reworded, "C" asks for the printed label too
    rules: tuple            # (name, fields it needs, fields it blames, test)
    labels: dict = field(default_factory=dict)  # field -> pattern the printed label must match
    need_label: tuple = ()  # never accepted without a fitting label: easy to mix up
    unchecked: tuple = ()   # no rule can catch a misread digit here, so a soft page goes to a person


# ---------------------------------------------------------------- shop receipts (CORD v2, Indonesia)
_R = "subtotal, tax, total, cash, change"
RECEIPT = Schema(
    fields=dict.fromkeys(("subtotal", "tax", "total", "cash", "change"), "amount"),
    prompts={
        "A": f"""Extract these fields from the receipt: {_R}.
Return only one JSON object with exactly these five keys. Copy each amount as a string, exactly as printed.
If a field is not printed on the receipt, use null.""",
        "B": """Look only at the summary lines at the bottom of this receipt, below the list of items.
Which amount is printed for each of these: change given back, cash paid by the customer, final total, tax, subtotal before tax?
Answer only as JSON with the keys "change", "cash", "total", "tax", "subtotal". Amounts are strings as printed. Write null for anything that is not there.""",
        "C": f"""For each of these fields, find the line on the receipt that prints it: {_R}.
Return only JSON. For each field give {{"label": the words printed on that line next to the amount, "amount": the amount as printed}}.
Use null for a field that has no line of its own. Do not calculate anything.""",
    },
    rules=(
        ("cash - change = total", ("cash", "change", "total"), ("cash", "change", "total"),
         lambda v: abs(v["cash"] - v["change"] - v["total"]) <= 1),
        ("tax is less than total", ("tax", "total"), ("tax",), lambda v: v["tax"] < v["total"] or v["total"] == 0),
    ),
    labels={
        "subtotal": r"sub|jumlah|before|dpp|net|item|total",
        "tax": r"tax|pajak|ppn|pb ?-?1|vat|gst|pjk",
        "total": r"total|jumlah|amount|tagihan|due|grand|ttl",
        "cash": r"cash|tunai|bayar|\bpaid|\bpayment|\bpay\b|tender|uang",
        "change": r"change|kembali|kmbl|chg",
    },
    need_label=("cash",),  # a card or wallet payment is often read as cash
)

# ---------------------------------------------------------------- Indian GST bills
_G = "invoice_no, date, seller_gstin, taxable_value, cgst, sgst, igst, total"


def _adds_up(v):
    # shops round the total to a whole rupee, so allow up to 1 rupee
    return abs(v["taxable_value"] + sum(v[k] for k in ("cgst", "sgst", "igst") if v.get(k)) - v["total"]) <= 1


GST_BILL = Schema(
    fields={"invoice_no": "id", "date": "date", "seller_gstin": "id", "taxable_value": "amount", "cgst": "amount",
            "sgst": "amount", "igst": "amount", "total": "amount"},
    prompts={
        "A": f"""Extract these fields from the bill: {_G}.
seller_gstin is the GSTIN of the shop that issued the bill. total is the final amount to pay.
Return only one JSON object with exactly these eight keys. Copy each value as a string, exactly as printed.
If a field is not printed on the bill, use null.""",
        "B": """Read this bill from the bottom to the top.
What is the final amount to pay, the IGST amount, the SGST amount, the CGST amount, the taxable value before GST, the GSTIN of the seller (not of the buyer), the bill date and the bill number?
Answer only as JSON with the keys "total", "igst", "sgst", "cgst", "taxable_value", "seller_gstin", "date", "invoice_no". Values are strings as printed. Write null for anything that is not there.""",
        "C": f"""For each of these fields, find the line on the bill that prints it: {_G}.
seller_gstin belongs to the shop that issued the bill.
Return only JSON. For each field give {{"label": the words printed next to the value, "amount": the value as printed}}.
Use null for a field that has no line of its own. Do not calculate anything.""",
    },
    rules=(
        ("taxable + GST = total", ("taxable_value", "total"), ("taxable_value", "cgst", "sgst", "igst", "total"), _adds_up),
        ("CGST = SGST", ("cgst", "sgst"), ("cgst", "sgst"), lambda v: abs(v["cgst"] - v["sgst"]) <= 0.011),
        ("GSTIN check digit", ("seller_gstin",), ("seller_gstin",), lambda v: is_valid(v["seller_gstin"])),
        ("GST is at most 40%", ("taxable_value",), ("taxable_value", "cgst", "sgst", "igst"),
         lambda v: sum(v[k] for k in ("cgst", "sgst", "igst") if v.get(k)) <= 0.4 * v["taxable_value"] + 1),
    ),
    labels={
        "invoice_no": r"inv|bill|memo|no", "date": r"date|dt|dated", "seller_gstin": r"gst",
        "taxable_value": r"tax|sub|value|before", "cgst": r"cgst|central", "sgst": r"sgst|state|utgst",
        "igst": r"igst|integrated", "total": r"total|amount|payable|net|grand",
    },
    unchecked=("invoice_no", "date"),
)

SCHEMAS = {"cord": RECEIPT, "gst": GST_BILL}


def label_ok(schema, name, label):
    return bool(re.search(schema.labels[name], str(label or "").lower()))
