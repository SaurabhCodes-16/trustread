"""Turn printed text into values that can be compared."""
import json
import re
from datetime import datetime

UNREADABLE = "UNREADABLE"  # the model saw something there but could not read it


def to_number(x):
    """'Rp. 35.000' -> 35000, '1,23,456.50' -> 123456.5, '58000.00' -> 58000, no digits -> None."""
    if x is None:
        return None
    s = re.sub(r"[^0-9.,]", "", str(x)).strip(".,")
    if not s:
        return None
    m = re.search(r"[.,](\d{1,2})$", s)  # 1-2 digits after the last separator are decimals
    whole, frac = (s[: m.start()], m.group(1)) if m else (s, "0")
    return float((re.sub(r"[.,]", "", whole) or "0") + "." + frac)


DATE_FORMATS = ("%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%d-%m-%y", "%d/%m/%y", "%Y-%m-%d", "%d %b %Y", "%d-%b-%Y",
                "%d %B %Y", "%d-%b-%y")


def to_date(x):
    """Indian day-first dates to ISO text, or None."""
    s = re.sub(r"\s+", " ", str(x or "")).strip().strip(",")
    for f in DATE_FORMATS:
        try:
            return datetime.strptime(s, f).date().isoformat()
        except ValueError:
            continue
    return None


def to_id(x):
    """Invoice numbers and GSTINs: letters and digits only, upper case."""
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper()) or None


CONVERT = {"amount": to_number, "date": to_date, "id": to_id}


def convert(x, kind):
    """None if the field was reported missing, UNREADABLE if something was there but makes no sense."""
    if x is None or str(x).strip().lower() in ("", "null", "none", "n/a", "not found", "not present", "-"):
        return None
    if "illegible" in str(x).lower() or "unclear" in str(x).lower():
        return UNREADABLE
    v = CONVERT[kind](x)
    return UNREADABLE if v is None else v


def first_json(text):
    """First JSON object, or list of objects, in an answer, or None. Numbers stay text, so 23.000 is not read as 23."""
    for m in re.finditer(r"[\[{]", text or ""):
        try:
            d, _ = json.JSONDecoder(parse_float=str, parse_int=str).raw_decode(text[m.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) or any(isinstance(x, dict) for x in d):
            return d
    return None
