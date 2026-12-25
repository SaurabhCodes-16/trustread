"""Every number of the README and the write-up again, from Patram's saved answers. No GPU.

    pip install -r requirements.txt
    python reproduce.py

Scores each set again and says whether the report is the one saved in results/. The page check looks at the image, so
the other author's 104 invoice pages are downloaded first: the first run took us about two minutes, later ones ten
seconds. The 30 real invoices are not scored here: their pages, labels and answers hold real GSTINs and are not in
this repo (results/ext_real_report.txt has their tables).
"""
import contextlib
import io
import sys

import chart
import evaluate
import make_ext

SETS = {  # name: (manifests, saved answers, saved report)
    "dev": (["data/dev.jsonl", "data/cord_validation.jsonl"], "results/dev_answers.jsonl", "results/dev_report.txt"),
    "test": (["data/test.jsonl", "data/cord_test.jsonl"], "results/test_answers.jsonl", "results/test_report.txt"),
    "outside": (["data/ext_other.jsonl"], "results/ext_other_answers.jsonl", "results/ext_report.txt"),
}


def report(manifests, answers):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        evaluate.main(manifests, [answers])
    return out.getvalue()


def lines(text):
    return [x.rstrip() for x in text.strip().splitlines()]


def main(names=tuple(SETS)):
    """Prints every report. Returns {name: "same" | "DIFFERENT" | why it was not scored}."""
    result = {}
    for name in names:
        manifests, answers, saved = SETS[name]
        if name == "outside":
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    make_ext.other()  # downloads the pages; a second run finds them on disk
            except OSError as e:
                result[name] = f"not scored, the pages could not be downloaded ({e})"
                continue
        text = report(manifests, answers)
        print(f"\n{'#' * 24} {name}: {' + '.join(manifests)}\n\n{text}")
        with open(saved, encoding="utf-8") as f:
            result[name] = "same" if lines(text) == lines(f.read()) else "DIFFERENT"
    if "test" in names:
        print(f"\n{'#' * 24} test set in short, with the receipts' unlabelled values judged by hand "
              "(results/cord_test_hand_check.json)\n")
        chart.show(chart.numbers())
    print()
    for name, r in result.items():
        print(f"{name:8} {SETS[name][2]}: {r}" if r in ("same", "DIFFERENT") else f"{name:8} {r}")
    return result


if __name__ == "__main__":
    sys.exit(any(r != "same" for r in main().values()))
