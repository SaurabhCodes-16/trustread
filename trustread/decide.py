"""Decide per field: accept, review or abstain. No model is needed here, only its saved answers."""
from .schemas import label_ok
from .values import UNREADABLE, convert, first_json


def by_position(items, schema):
    """Prompt C is sometimes answered with a bare list of {"label", "amount"}. With one item per field it follows the
    order asked, and the label check still looks at every item. A shorter list does not say what it left out: None."""
    if len(items) == 1 and isinstance(items[0], dict):
        return items[0]  # the usual object, wrapped in a list
    fits = all(x is None or isinstance(x, dict) and "label" in x and ("amount" in x or "value" in x) for x in items)
    return dict(zip(schema.fields, items)) if fits and len(items) == len(schema.fields) else None


def read_answer(text, schema):
    """Values and printed labels from one answer, or None if it held no JSON that can be matched to the fields."""
    d = first_json(text)
    if isinstance(d, list):
        d = by_position(d, schema)
    if not isinstance(d, dict):
        return None
    d = {str(k).lower().replace(" ", "_"): v for k, v in d.items()}
    if d and not set(d) & set(schema.fields):
        return None  # a piece of a broken answer: reading it as "nothing found" would silence the witness
    out = {}
    for name, kind in schema.fields.items():
        x, label = d.get(name), None
        if isinstance(x, dict):
            x, label = x.get("amount", x.get("value")), x.get("label")
        if isinstance(x, list):
            x = x[0] if len(x) == 1 else ("unclear" if x else None)
        out[name] = (convert(x, kind), label)
    return out


def broken_rules(values, schema):
    """[(rule, blamed fields)] for rules whose inputs were all read and that do not hold."""
    v = {k: (None if x == UNREADABLE else x) for k, x in values.items()}
    return [(name, blamed) for name, needs, blamed, test in schema.rules
            if all(v.get(k) is not None for k in needs) and not test(v)]


def decide(answers, schema, prompts=("A", "B", "C"), rules=True, labels=True, witness=False, soft=False):
    """answers: {"A": text, ...}. Returns {field: {"value", "status", "why"}}.

    With one prompt and no checks this is plain Patram: every value it gives is accepted.

    witness: C is not a third vote but a witness. It can speak against a value (another amount, a wrong label,
    "not readable"), but its silence only counts for the fields in schema.need_label.
    soft: the page image is blurred or low resolution (trustread/quality.py).
    """
    read = {p: read_answer(answers.get(p), schema) for p in prompts}
    out = {}
    for name in schema.fields:
        votes = [r[name][0] for p, r in read.items() if r is not None
                 and not (witness and p == "C" and r[name][0] is None)]
        seen = [x for x in votes if x is not None]
        why = []
        if any(r is None for r in read.values()):
            why.append("an answer could not be read")
        if not seen and not why:
            out[name] = {"value": None, "status": "abstain", "why": ["not on the page"]}
            continue
        if votes and set(seen) == {UNREADABLE}:
            out[name] = {"value": None, "status": "abstain", "why": ["not readable"]}
            continue
        if len(set(votes)) > 1:
            why.append("answers differ: " + " / ".join(str(x) for x in votes))
        value = next((x for x in seen if x != UNREADABLE), None)
        c = read.get("C")
        if labels and c is not None and not label_ok(schema, name, c[name][1]):
            must = name in schema.need_label or c[name][1] if witness else c[name][0] is not None
            if must:
                why.append(f"printed label is {c[name][1]!r}")
        if soft and name in schema.unchecked:
            why.append("the page is not sharp and no rule can check this field")
        out[name] = {"value": value, "status": "review" if why else "accept", "why": why}
    if rules:
        for rule, blamed in broken_rules({k: d["value"] for k, d in out.items()}, schema):
            for k in blamed:
                if out[k]["value"] is not None:
                    out[k]["status"] = "review"
                    out[k]["why"].append("rule broken: " + rule)
    return out


POLICIES = {
    "plain Patram (A)": dict(prompts=("A",), rules=False, labels=False),
    "A + rules": dict(prompts=("A",), rules=True, labels=False),
    "A = B": dict(prompts=("A", "B"), rules=False, labels=False),
    "A = B + rules": dict(prompts=("A", "B"), rules=True, labels=False),
    "A = C + rules + label": dict(prompts=("A", "C"), rules=True, labels=True),
    "A = B = C + rules + label": dict(prompts=("A", "B", "C"), rules=True, labels=True),
    "A = B, C witness": dict(prompts=("A", "B", "C"), rules=True, labels=True, witness=True),
    "trustread (+ soft page)": dict(prompts=("A", "B", "C"), rules=True, labels=True, witness=True, soft=True),
}
