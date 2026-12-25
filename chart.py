"""Final test numbers with the hand check added, the two charts in the README and the example of the write-up. No GPU.

    python chart.py
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from evaluate import FINAL, PLAIN, run, score, upper95
from trustread.quality import is_soft

NAMES = {PLAIN: "plain Patram", "A = B": "asked twice", FINAL: "trustread"}
# Every check adds to the one before it. "witness" is prompt C, which also reports the printed label.
STEPS = {PLAIN: "plain Patram", "A = B": "asked twice", "A = B + rules": "+ rules", "A = B, C witness": "+ witness", FINAL: "trustread"}
INK, MUTED, BLUE, GREY = "#191919", "#666666", "#257de0", "#b4b4b4"


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def numbers(names=NAMES):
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
        for policy, label in names.items():
            n, errors = score(rows, answers, policy)
            seen = [f"{e[0]} {e[1]}" for e in errors if e[3] == "no label"]
            assert all((s in hand["right"]) != (s in hand["wrong"]) for s in seen)
            wrong = n["wrong"] + sum(s in hand["wrong"] for s in seen)
            accepted = n["right"] + n["wrong"] + len(seen)
            bad = {e[0] for e in errors if e[3] != "no label" or f"{e[0]} {e[1]}" in hand["wrong"]}
            alone = sum(all(d["status"] != "review" for d in run(r, answers, policy).values()) for r in rows)
            out.append(dict(set=name, policy=label, right=n["right"], printed=n["printed"], wrong=wrong,
                            accepted=accepted, upper=upper95(wrong, accepted), person=n["review"] / n["fields"],
                            bad_pages=len(bad), pages=len(rows), alone=alone))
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


def draw_tradeoff(rows, path):
    """Accuracy among accepted values against the share sent to a person, one check at a time."""
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK})
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.1), sharey=True, facecolor="white")
    # Where each label sits, in points from its dot. The two middle steps are close together on bills.
    place = {"plain Patram": (9, -4), "asked twice": (9, -4), "+ rules": (-8, 8), "+ witness": (8, -12), "trustread": (0, 10)}
    for ax, name in zip(axes, dict.fromkeys(r["set"] for r in rows)):
        part = [r for r in rows if r["set"] == name]
        if part[-1]["person"] == part[-2]["person"]:  # the page check is for bills only
            part.pop(-2)
        x, y = [100 * r["person"] for r in part], [100 - 100 * r["wrong"] / r["accepted"] for r in part]
        ax.plot(x, y, color=GREY, lw=2, zorder=1)
        for xx, yy, r in zip(x, y, part):
            final = r["policy"] == "trustread"
            ax.scatter(xx, yy, s=95 if final else 60, color=BLUE if final else "#8a8a8a", edgecolor="white", lw=2, zorder=2)
            dx, dy = place[r["policy"]] if yy > 99.5 or not final else (0, 26)
            ax.annotate(f"{r['policy']} {yy:.1f}%" if final or r["policy"] == "plain Patram" else r["policy"], (xx, yy), (dx, dy),
                        textcoords="offset points", ha="center" if dx == 0 else "right" if dx < 0 else "left",
                        fontweight="bold" if final else "normal")
        ax.set_title(name, loc="left", fontsize=10.5, fontweight="bold", pad=10)
        ax.set_xlim(-1.5, 32)
        ax.set_ylim(86, 101.6)
        ax.set_xticks(range(0, 31, 10), [f"{v}%" for v in range(0, 31, 10)])
        ax.set_yticks(range(88, 101, 4), [f"{v}%" for v in range(88, 101, 4)])
        ax.set_xlabel("fields sent to a person", color=MUTED)
        ax.grid(axis="y", color="#ececec")
        ax.set_axisbelow(True)
        ax.tick_params(length=0, labelcolor=MUTED)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color("#d0d0d0")
    axes[0].set_ylabel("accepted values that are right", color=MUTED)
    fig.tight_layout(w_pad=3)
    fig.savefig(path, dpi=170)


def example(path, bill="5016", scale=3):
    """One line of a test bill, from its sharp copy and from the low-resolution copy that Patram was given."""
    from matplotlib import font_manager
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(font_manager.findfont("DejaVu Sans"), 16 * scale)
    parts = ((44, 172, 272, 208), (634, 172, 858, 208))  # the bill number and the date, without the gap between them
    half = sum(b[2] - b[0] for b in parts) + 30
    out = Image.new("RGB", ((2 * half + 70) * scale, 62 * scale), "white")
    pen = ImageDraw.Draw(out)
    for i, (name, title) in enumerate((("clean", "as printed"), ("lowres", "the low-resolution copy Patram was given"))):
        page, x = Image.open(f"data/test/{bill}_{name}.jpg"), i * (half + 70)
        pen.text(((x + 6) * scale, 0), title, font=font, fill=MUTED)
        for b in parts:
            cut = page.crop(b)
            out.paste(cut.resize((cut.width * scale, cut.height * scale), Image.LANCZOS), (x * scale, 26 * scale))
            x += cut.width + 30
    out.save(path)


def show(rows):
    for r in rows:
        print(f"{r['set']:24}{r['policy']:14}right {r['right']}/{r['printed']} {r['right'] / r['printed']:.0%}   silent "
              f"{r['wrong']}/{r['accepted']} {r['wrong'] / r['accepted']:.1%}   limit {r['upper']:.1%}   person {r['person']:.0%}   "
              f"pages with a silent error {r['bad_pages']}/{r['pages']}   pages nobody has to open {r['alone']}")


if __name__ == "__main__":
    rows = numbers()
    show(rows)
    draw(rows, "results/test_chart.png")
    draw_tradeoff(numbers(STEPS), "results/test_tradeoff.png")
    example("results/example_lowres.png")
