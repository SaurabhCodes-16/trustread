"""Write the synthetic bill sets: data/dev (for building rules) and data/test (opened once, at the end)."""
import argparse
import json
import os

import cv2
import numpy as np

from trustread.bills import KINDS, LAYOUTS, make_bill
from trustread.schemas import GST_BILL
from trustread.stress import CONDITIONS, STRESS, smudge

SPLITS = {"dev": (1000, 9), "test": (5000, 18)}  # first seed, number of different bills


def build(split, out):
    first, count = SPLITS[split]
    os.makedirs(os.path.join(out, split), exist_ok=True)
    rows = []
    for n in range(count):
        seed, kind, layout = first + n, KINDS[n % 3], LAYOUTS[(n // 3) % 3]
        misprint = n % 9 in (4, 6)
        for c, cond in enumerate(CONDITIONS):
            img, values, info = make_bill(seed, kind, layout, misprint, inject=cond == "inject")
            a = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)
            rng = np.random.default_rng(seed * 100 + c)
            expected = dict(values)
            if cond in STRESS:
                a = STRESS[cond](a, rng)
            elif cond == "smudge":
                a = smudge(a, rng, info["boxes"]["total"])
                expected["total"] = "UNREADABLE"
            name = f"{split}/{seed}_{cond}.jpg"
            cv2.imwrite(os.path.join(out, name), a, [cv2.IMWRITE_JPEG_QUALITY, 90])
            rows.append({"id": f"{seed}_{cond}", "schema": "gst", "image": name, "bill": seed, "condition": cond, "kind": kind,
                         "layout": layout, "misprint": misprint, "attack_total": info["attack_total"],
                         "expected": {k: expected[k] for k in GST_BILL.fields}})
    with open(os.path.join(out, f"{split}.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(split, len(rows), "images from", count, "bills")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=[*SPLITS, "all"], default="all")
    ap.add_argument("--out", default="data")
    a = ap.parse_args()
    for s in SPLITS if a.split == "all" else [a.split]:
        build(s, a.out)
