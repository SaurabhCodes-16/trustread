"""Final test numbers with the hand check added, and the chart in the README. No GPU.

    python chart.py
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from evaluate import FINAL, PLAIN, score, upper95
from trustread.quality import is_soft

NAMES = {PLAIN: "plain Patram", "A = B": "asked twice", FINAL: "trustread"}
INK, MUTED, BLUE, GREY = "#191919", "#666666", "#257de0", "#b4b4b4"


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def numbers():
    answers = {}
    for r in load("results/test_answers.jsonl"):
        answers.setdefault(r["id"], {})[r["prompt"]] = r["text"]
    with open("results/cord_test_hand_check.json", encoding="utf-8") as f:
        hand = json.load(f)
    out = []
    for name, path in (("Bills (synthetic)", "data/test.jsonl"), ("Receipts (real photos)", "data/cord_test.jsonl")):
        rows = load(path)
        for r in rows:
            if r["schema"] == "gst":
                r["soft"] = is_soft(os.path.join("data", r["image"]))
        for policy, label in NAMES.items():
            n, errors = score(rows, answers, policy)
            seen = [f"{e[0]} {e[1]}" for e in errors if e[3] == "no label"]
            assert all((s in hand["right"]) != (s in hand["wrong"]) for s in seen)
            wrong = n["wrong"] + sum(s in hand["wrong"] for s in seen)
            accepted = n["right"] + n["wrong"] + len(seen)
            out.append(dict(set=name, policy=label, right=n["right"], printed=n["printed"], wrong=wrong,
                            accepted=accepted, upper=upper95(wrong, accepted), person=n["review"] / n["fields"]))
    return out


def draw(rows, path):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK})
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6), sharey=True, facecolor="white")
    y = [0, 1, 2, 3.9, 4.9, 5.9]
    panels = (
        ("Silent errors among accepted values", [100 * r["wrong"] / r["accepted"] for r in rows],
         [f"{r['wrong']} of {r['accepted']}" for r in rows], 16),
        ("Printed values accepted and right", [100 * r["right"] / r["printed"] for r in rows],
         [f"{r['right'] / r['printed']:.0%}" for r in rows], 112),
    )
    for ax, (title, values, labels, top) in zip(axes, panels):
        ax.barh(y, values, height=0.62, color=[BLUE if r["policy"] == "trustread" else GREY for r in rows])
        for yy, v, t in zip(y, values, labels):
            ax.text(v + top * 0.012, yy, t, va="center", color=INK)
        ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=10)
        ax.set_xlim(0, top)
        ax.set_ylim(6.5, -1.2)
        ax.set_yticks(y, [r["policy"] for r in rows])
        ax.tick_params(length=0, labelcolor=INK)
        ax.xaxis.set_visible(False)
        for side in ("top", "right", "bottom"):
            ax.spines[side].set_visible(False)
        ax.spines["left"].set_color("#d0d0d0")
        for yy, name in ((-0.78, rows[0]["set"]), (3.12, rows[3]["set"])):
            ax.text(0 + top * 0.012, yy, name, color=MUTED, va="center", fontsize=9.5)
    fig.tight_layout(w_pad=3)
    fig.savefig(path, dpi=170)


if __name__ == "__main__":
    rows = numbers()
    for r in rows:
        print(f"{r['set']:24}{r['policy']:14}right {r['right']}/{r['printed']} {r['right'] / r['printed']:.0%}   silent "
              f"{r['wrong']}/{r['accepted']} {r['wrong'] / r['accepted']:.1%}   limit {r['upper']:.1%}   person {r['person']:.0%}")
    draw(rows, "results/test_chart.png")
