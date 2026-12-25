"""Read one bill and say, field by field, what can be trusted. Needs a GPU, see README.

    python read_bill.py bill.jpg                 # Indian GST bill
    python read_bill.py receipt.jpg --schema cord
"""
import argparse
import json

from PIL import Image

from trustread.decide import POLICIES, decide
from trustread.quality import is_soft
from trustread.schemas import SCHEMAS

POLICY = POLICIES["trustread (+ soft page)"]


def read_bill(path, ask, schema="gst"):
    """ask(image, prompt) -> {"text": ...}. Returns {field: {"value", "status", "why"}}."""
    s = SCHEMAS[schema]
    image = Image.open(path).convert("RGB")
    answers = {name: ask(image, prompt)["text"] for name, prompt in s.prompts.items()}
    return decide(answers, s, **{**POLICY, "soft": is_soft(path)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--schema", choices=SCHEMAS, default="gst")
    a = ap.parse_args()
    from run_patram import load_model, make_ask
    print(json.dumps(read_bill(a.image, make_ask(*load_model(), 450), a.schema), indent=2, ensure_ascii=False))
