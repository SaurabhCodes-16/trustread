"""What can be shown of the 30 real invoices without showing the invoices.

    python ext_outcomes.py

The labels (data/ext_real_labels.json) and Patram's answers for these pages hold the sellers' real GSTINs and bill
numbers, so they stay out of this repo. This writes what is left once the values are taken away:

results/ext_other_answers.jsonl   the Kaggle run's answers without the 30 real pages
results/ext_real_report.txt       the tables of evaluate.py for the 30 real pages, without the list of values
results/ext_real_outcomes.json    for every field of every page: printed or not, and what plain Patram and
                                  trustread did with it
"""
import contextlib
import io
import json
import os

import evaluate
from trustread.quality import is_soft
from trustread.values import UNREADABLE

# Every value trustread accepted that is not the label, looked at on the page after the run.
LOOKED_AT = {
    "hold-10": {"invoice_no": "a zero read as the letter O, and the memo type printed after the number kept as part of it"},
    "hold-21": {"invoice_no": "faint dot-matrix print under a pen stroke: one letter and one digit misread"},
    "hold-22": {"invoice_no": "first letter misread; the rest is right"},
    "hold-30": {"igst": "0.00 given although no IGST is printed (the page prints 'UGST 0.00'); the amount itself is harmless"},
    "hold-55": {"invoice_no": "the FSSAI licence number at the top of the page was given as the bill number, by all three prompts"},
}


def main():
    with open("data/ext_real.jsonl", encoding="utf-8") as f:
        rows = [json.loads(x) for x in f]
    with open("data/ext_real_labels.json", encoding="utf-8") as f:
        labels = json.load(f)
    real = {r["id"] for r in rows}
    answers, kept = {}, []
    with open("results/ext_answers.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["id"] in real:
                answers.setdefault(r["id"], {})[r["prompt"]] = r["text"]
            else:
                kept.append(line)
    with open("results/ext_other_answers.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(kept)

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        evaluate.main(["data/ext_real.jsonl"], ["results/ext_answers.jsonl"])
    report = out.getvalue().split("\nEverything '")[0]
    with open("results/ext_real_report.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write("30 real pharmacy invoices. evaluate.py prints one title for every page with the bill fields, so the\n"
                "title below says SYNTHETIC; these pages are real. The list of accepted values that do not match the\n"
                "label is left out because it shows bill numbers; results/ext_real_outcomes.json has it without values.\n\n"
                + report + "\n")

    pages = {}
    for r in rows:
        r["soft"] = is_soft(os.path.join("data", r["image"]))
        truth = evaluate.truth(r)
        plain, final = evaluate.run(r, answers, evaluate.PLAIN), evaluate.run(r, answers, evaluate.FINAL)
        fields = {}
        for k in truth:
            printed = truth[k] not in (None, UNREADABLE)

            def what(d):
                if d["status"] == "review":
                    return "to a person"
                if d["status"] == "abstain":
                    return "said not on the page, but it is" if printed else "said not on the page"
                return "accepted, right" if d["value"] == truth[k] else "accepted, WRONG"

            fields[k] = {"label": "printed" if printed else "not printed", "plain Patram": what(plain[k]),
                         "trustread": what(final[k])}
            if k in labels["bills"][r["id"]].get("unsure", []):
                fields[k]["label"] += ", reader was not sure of one character"
            if k in LOOKED_AT.get(r["id"], {}):
                fields[k]["looked at"] = LOOKED_AT[r["id"]][k]
        pages[r["id"]] = fields
    wrong = [(i, k) for i, p in pages.items() for k, v in p.items() if v["trustread"] == "accepted, WRONG"]
    assert sorted(wrong) == sorted((i, k) for i, p in LOOKED_AT.items() for k in p), wrong
    with open("results/ext_real_outcomes.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"about": "30 real pharmacy invoices from rajdeepsingh67/indian-pharmacy-invoices (holdout split). "
                            "Outcomes per field, without the values. Page ids are that dataset's ids.",
                   "labels_sha256_before_the_run": "6c02baabbd1a0be2cbdebd8597310ab4a5540ead3cfc39229b1e7cf417277e49",
                   "left_out": labels["excluded"], "pages": pages}, f, indent=1, ensure_ascii=False)
    print(len(kept) // 3, "pages kept in results/ext_other_answers.jsonl;", len(pages), "real pages;", len(wrong),
          "accepted values that do not match the label")


if __name__ == "__main__":
    main()
