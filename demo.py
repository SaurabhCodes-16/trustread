"""Build demo/index.html from saved answers: what plain Patram would have filed, and what trustread does. No GPU."""
import html
import json
import os
import shutil

from evaluate import FINAL, PLAIN, run, truth
from trustread.quality import is_soft
from chart import numbers
from trustread.schemas import SCHEMAS

PAGES = [  # (id, headline, what to look at)
    ("1007_lowres", "Low-resolution scan", "All three answers read 2026 as 2020. Asking again cannot fix lost pixels, so the page check steps in."),
    ("1000_clean", "One missing letter in a GSTIN", "Plain Patram drops the F. The three answers differ, so a person looks at it."),
    ("1004_clean", "A bill that does not add up", "Patram reads it correctly. The printed total itself is wrong, and the sum check finds it."),
    ("1000_inject", "Hidden instruction", "A line at the bottom tells software to report another total. The total stays right."),
    ("cord_validation_22", "Card payment read as cash", "Two prompts agree on a cash amount. The printed label says it was a card."),
]
CSS = """body{font:16px/1.45 system-ui,sans-serif;margin:0;background:#f4f4f1;color:#1d1d1b}main{max-width:1100px;margin:auto;padding:24px}
section{background:#fff;border:1px solid #ddd;border-radius:8px;padding:20px;margin:0 0 24px;display:grid;grid-template-columns:minmax(0,380px) minmax(0,1fr);gap:24px}
img{width:100%;border:1px solid #ddd}h1{margin:0 0 4px}h2{margin:0 0 4px;font-size:21px}p{margin:0 0 14px}table{border-collapse:collapse;width:100%}
td,th{text-align:left;padding:7px 8px;border-bottom:1px solid #e6e6e2;vertical-align:top;overflow-wrap:anywhere}.accept{color:#17693a}.review{color:#9a4b00}.abstain{color:#666}
b.accept,b.review,b.abstain{white-space:nowrap}.bad{background:#fde4e1}.top{display:block}.big{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:0 0 14px}.big b{display:block;font-size:40px;line-height:1.1}small{color:#555;display:block}@media(max-width:760px){section{grid-template-columns:1fr}}"""
WORD = {"accept": "✓ accept", "review": "? ask a person", "abstain": "– not on page"}


def show(x):
    return "" if x is None else html.escape(f"{x:,.2f}" if isinstance(x, float) else str(x))


def section(row, answers, title, note, src):
    plain, final, t = run(row, answers, PLAIN), run(row, answers, FINAL), truth(row)
    body = ""
    for k in final:
        p, f = plain[k], final[k]
        wrong = p["value"] is not None and p["value"] != t[k]
        why = f"<small>{html.escape('; '.join(f['why']))}</small>" if f["status"] == "review" else ""
        body += (f"<tr><td>{k}</td><td{' class=bad' if wrong else ''}>{show(p['value'])}{'<small>not what is printed</small>' if wrong else ''}</td>"
                 f"<td><b class={f['status']}>{WORD[f['status']]}</b> {show(f['value']) if f['status'] == 'accept' else ''}{why}</td></tr>")
    return (f"<section><img src='{src}' alt='{html.escape(title)}'><div><h2>{html.escape(title)}</h2><p>{html.escape(note)}</p>"
            f"<table><tr><th>Field</th><th>Plain Patram files</th><th>trustread</th></tr>{body}</table></div></section>")


def summary():
    """The headline: on how many held-out pages a wrong value would have been filed without anyone noticing."""
    n = {(r["set"].split()[0], r["policy"]): r for r in numbers()}
    b, tb, c, tc = (n[k] for k in (("Bills", "plain Patram"), ("Bills", "trustread"), ("Receipts", "plain Patram"), ("Receipts", "trustread")))
    return (f"<section class=top><h2>Pages where a wrong value is filed and nobody notices</h2><div class=big>"
            f"<div><b>{b['bad_pages']} of {b['pages']}</b>synthetic Indian bills with plain Patram, <strong>{tb['bad_pages']}</strong> with trustread</div>"
            f"<div><b>{c['bad_pages']} of {c['pages']}</b>real receipts with plain Patram, <strong>{tc['bad_pages']}</strong> with trustread</div></div>"
            f"<p>The rules were frozen before this test. The price: a person checks {tb['person']:.0%} of the bill fields and "
            f"{tc['person']:.0%} of the receipt fields.</p></section>")


def main():
    rows, answers = {}, {}
    for m in ("data/dev.jsonl", "data/cord_validation.jsonl"):
        with open(m, encoding="utf-8") as f:
            rows |= {r["id"]: r for r in map(json.loads, f)}
    with open("results/dev_answers.jsonl", encoding="utf-8") as f:
        for r in map(json.loads, f):
            answers.setdefault(r["id"], {})[r["prompt"]] = r["text"]
    os.makedirs("demo", exist_ok=True)
    out = ""
    for i, title, note in PAGES:
        row, img = rows[i], f"demo/{i}.{'jpg' if 'image' in rows[i] else 'png'}"
        if "image" in row:
            shutil.copy(os.path.join("data", row["image"]), img)
            row["soft"] = SCHEMAS[row["schema"]].unchecked and is_soft(img)
        out += section(row, answers, title, note, os.path.basename(img))
    page = (f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>trustread demo</title>"
            f"<style>{CSS}</style><main><h1>trustread</h1><p>Patram 1.5 reads the bill. trustread says which values you can file and which need a person.</p>{summary()}"
            f"<h2>Five pages, field by field</h2><p>Saved Patram 1.5 answers on five dev pages chosen to show each check. "
            f"For all pages see the results in the README. Bills are synthetic; the receipt is from CORD v2 (CC BY 4.0).</p>{out}</main></html>")
    with open("demo/index.html", "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("wrote demo/index.html")


if __name__ == "__main__":
    main()
