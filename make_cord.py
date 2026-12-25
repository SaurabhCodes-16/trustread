"""Turn CORD v2 labels (CC BY 4.0, naver-clova-ix/cord-v2) into our format. Validation = dev, test = test."""
import argparse
import json

import pandas as pd

from trustread.schemas import RECEIPT

FILES = {"validation": "data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet",
         "test": "data/test-00000-of-00001-9c204eb3f4e11791.parquet"}
KEYS = {"subtotal": ("sub_total", "subtotal_price"), "tax": ("sub_total", "tax_price"), "total": ("total", "total_price"),
        "cash": ("total", "cashprice"), "change": ("total", "changeprice")}


def parquet(split):
    from huggingface_hub import hf_hub_download
    return hf_hub_download("naver-clova-ix/cord-v2", FILES[split], repo_type="dataset")


def expected(ground_truth):
    g = json.loads(ground_truth)["gt_parse"]
    out = {}
    for k in RECEIPT.fields:
        x = (g.get(KEYS[k][0]) or {}).get(KEYS[k][1])
        out[k] = x[0] if isinstance(x, list) else x
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("split", choices=FILES)
    ap.add_argument("--parquet", help="local copy, otherwise it is downloaded")
    a = ap.parse_args()
    labels = pd.read_parquet(a.parquet or parquet(a.split), columns=["ground_truth"]).ground_truth
    with open(f"data/cord_{a.split}.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for i, g in enumerate(labels):
            f.write(json.dumps({"id": f"cord_{a.split}_{i}", "schema": "cord", "row": i, "condition": "real photo",
                                "expected": expected(g)}, ensure_ascii=False) + "\n")
    print(a.split, len(labels), "receipts")
