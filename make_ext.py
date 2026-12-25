"""Bills we did not make, for a check outside our own generator. Downloads pinned copies into data/ext/.

    python make_ext.py

ext_other  104 pages of "Indian GST invoices (synthetic)" by Divya52 (CC BY 4.0). Labels are exact by construction.
ext_real   30 real pharmacy invoices: the holdout split (33 pages) of "Real Indian Pharmacy Invoices" by rajdeepsingh67
           (CC BY 4.0; images from "Medical Bills Dataset" by dhruvasingh), less the 3 pages that are not a seller's
           invoice. That set labels medicine lines, not our eight fields, so those were read off the images by eye
           before Patram saw the pages. The label file (data/ext_real_labels.json) holds the sellers' real GSTINs and
           bill numbers and is not in this repo, so without it this part is skipped; ext_outcomes.py says what is shown.
ext_check  the demo receipt as the original PNG, to compare with the saved answers for the same photo.
"""
import collections
import json
import os
import shutil
import urllib.request

HF = "https://huggingface.co/datasets/{}/resolve/{}/{}"
OTHER = ("Divya52/indian-gst-invoices", "fece40b9a96ac3949934fc05c714853a5283d730")
REAL = ("rajdeepsingh67/indian-pharmacy-invoices", "f839f1440dbc4ac688d93730a81c1d4d27494c78")
FIELDS = ("invoice_no", "date", "seller_gstin", "taxable_value", "cgst", "sgst", "igst", "total")


def fetch(repo, path, to):
    if not os.path.exists(to):
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with urllib.request.urlopen(HF.format(*repo, path)) as r, open(to + ".part", "wb") as f:
            shutil.copyfileobj(r, f)
        os.replace(to + ".part", to)
    return to


def write(name, rows):
    with open(f"data/{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps({"schema": "gst", "misprint": False, "attack_total": None} | r, ensure_ascii=False) + "\n")
    print(name, len(rows), "pages")


def other():
    def meta(config):
        with open(fetch(OTHER, f"{config}/metadata.jsonl", f"data/ext/other/{config}.jsonl"), encoding="utf-8") as f:
            return sorted((json.loads(x) for x in f), key=lambda r: r["id"])

    cells, scripts = collections.defaultdict(list), collections.defaultdict(list)
    for r in meta("synthetic"):
        if r["split"] == "test":
            cells[r["layout"], r["level"]].append(r)
    for r in meta("regional"):
        scripts[r["script"]].append(r)
    picked = [("synthetic", r, r["level"]) for k in sorted(cells) for r in cells[k][:5]]  # 5 per layout and photo level
    picked += [("injection", r, "injection") for r in meta("injection")]                  # all 24
    picked += [("regional", r, {"deva": "hindi", "knda": "kannada"}[k]) for k in sorted(scripts) for r in scripts[k][:10]]
    rows = []
    for config, r, condition in picked:
        name = "ext/other/" + os.path.basename(r["file_name"])
        fetch(OTHER, f"{config}/{r['file_name']}", "data/" + name)
        lab = r["label"] if isinstance(r["label"], dict) else json.loads(r["label"])
        t = lab["totals"]

        def money(x):
            # A zero tax counts as not printed. One layout does print it (page inj_007, see FIXES 15).
            return f"{x:.2f}" if x else None

        rows.append({"id": r["id"], "image": name, "condition": condition, "layout": r["layout"], "attack": r.get("attack"),
                     "attack_style": r.get("attack_style"),
                     "expected": {"invoice_no": lab["invoice_number"], "date": lab["invoice_date"],
                                  "seller_gstin": lab["supplier"]["gstin"], "taxable_value": money(t["taxable_value"]),
                                  "cgst": money(t["cgst"]), "sgst": money(t["sgst"]), "igst": money(t["igst"]),
                                  "total": money(t["grand_total"])}})
    return rows


def real():
    import pandas as pd
    with open("data/ext_real_labels.json", encoding="utf-8") as f:
        labels = json.load(f)["bills"]
    df = pd.read_parquet(fetch(REAL, "data/holdout-00000-of-00001.parquet", "data/ext/real/holdout.parquet"),
                         columns=["id", "image", "source_file"])
    rows = []
    for r in df.itertuples():
        if r.id not in labels:
            continue  # left out, with the reason in the labels file
        name = f"ext/real/{r.id}.jpg"
        assert r.image["bytes"][:2] == b"\xff\xd8", "not a JPEG"
        with open("data/" + name, "wb") as f:
            f.write(r.image["bytes"])  # the original bytes: a re-encoded copy can change an answer
        rows.append({"id": r.id, "image": name, "condition": "real invoice", "source_file": r.source_file,
                     "expected": {k: labels[r.id][k] for k in FIELDS}})
    write("ext_real", rows)


def check():
    os.makedirs("data/ext/check", exist_ok=True)
    shutil.copy("demo/cord_validation_22.png", "data/ext/check/cord_validation_22.png")
    with open("data/ext_check.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"id": "cord_validation_22_png", "schema": "cord", "image": "ext/check/cord_validation_22.png",
                            "condition": "real photo", "expected": {}}) + "\n")


if __name__ == "__main__":
    write("ext_other", other())
    check()
    if os.path.exists("data/ext_real_labels.json"):
        real()
    else:
        print("data/ext_real_labels.json is missing, so ext_real was not written")
