import json

import numpy as np
import pytest

from evaluate import score
from make_data import build
from reproduce import main as reproduce
from run_patram import run
from trustread.bills import KINDS, LAYOUTS, make_bill, money
from trustread.decide import POLICIES, decide
from trustread.gstin import is_valid
from trustread.quality import is_soft
from trustread.schemas import GST_BILL, RECEIPT
from trustread.values import UNREADABLE, convert, to_date, to_number

FINAL = {**POLICIES["trustread (+ soft page)"], "soft": False}  # a sharp page, unless a test says otherwise


@pytest.mark.parametrize("text, value", [("1,23,456.50", 123456.5), ("₹2,830.00", 2830), ("Rs. 4,991.00", 4991), ("16,500", 16500),
                                         ("Rp. 35.000", 35000), ("154 000", 154000), ("1,250/-", 1250), ("abc", None)])
def test_number(text, value):
    assert to_number(text) == value


def test_date_and_missing_words():
    assert to_date("21 Sep 2026") == to_date("21/09/2026") == to_date("21-09-26") == "2026-09-21"
    assert convert("null", "amount") is None
    assert convert("<illegible_complete></illegible_complete>", "amount") == UNREADABLE


def test_gstin_catches_every_single_misread():
    good = "27AAPFU0939F1ZV"  # the sample number used in public GSTIN documentation
    assert is_valid(good)
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    missed = [(i, c) for i in range(15) for c in chars if c != good[i] and is_valid(good[:i] + c + good[i + 1:])]
    assert not missed


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("layout", LAYOUTS)
def test_correct_bills_pass_all_rules_and_misprints_do_not(kind, layout):
    for seed in range(40):
        for misprint in (False, True):
            _, v, info = make_bill(seed, kind, layout, misprint)
            d = decide(perfect(v), GST_BILL, **FINAL)
            for k, x in v.items():
                want = "abstain" if x is None else "accept"
                if misprint and kind != "exempt" and x is not None and k in ("taxable_value", "cgst", "sgst", "igst", "total"):
                    want = "review"
                assert d[k]["status"] == want, (seed, k, d[k])
            assert set(info["boxes"]) == {k for k, x in v.items() if x is not None}


LABEL = {"invoice_no": "Bill No", "date": "Dt", "seller_gstin": "GSTIN", "taxable_value": "Taxable Value", "cgst": "CGST @9%",
         "sgst": "SGST @9%", "igst": "IGST @18%", "total": "NET AMOUNT"}


def perfect(v):
    plain = json.dumps(v)
    return {"A": plain, "B": plain, "C": json.dumps({k: x and {"label": LABEL[k], "amount": x} for k, x in v.items()})}


def test_run7_silent_error_is_now_caught():
    # Real answers from receipt 55: no tax is printed, yet two prompts agreed on tax = total.
    a = '{"subtotal": "60.000", "tax": "60.000", "total": "60.000", "cash": null, "change": null}'
    b = '{"change": null, "cash": null, "total": "60.000", "tax": "60.000", "subtotal": null}'
    assert decide({"A": a, "B": b}, RECEIPT, prompts=("A", "B"), rules=False)["tax"]["status"] == "accept"
    d = decide({"A": a, "B": b}, RECEIPT, prompts=("A", "B"))
    assert d["tax"]["status"] == "review" and d["total"]["status"] == "accept"


def test_wrong_label_disagreement_and_broken_json_go_to_review():
    v = {"subtotal": None, "tax": None, "total": "72.000", "cash": "72.000", "change": "0"}
    c = {k: x and {"label": {"cash": "GoPay", "total": "Total", "change": "Kembali"}[k], "amount": x} for k, x in v.items()}
    d = decide({"A": json.dumps(v), "B": json.dumps(v), "C": json.dumps(c)}, RECEIPT, **FINAL)
    assert (d["cash"]["status"], d["total"]["status"], d["tax"]["status"]) == ("review", "accept", "abstain")
    d = decide({"A": json.dumps(v), "B": "sorry", "C": json.dumps(c)}, RECEIPT, **FINAL)
    assert {x["status"] for x in d.values()} == {"review"}
    d = decide({"A": json.dumps(v), "B": json.dumps(dict(v, total="12.000")), "C": json.dumps(c)}, RECEIPT, **FINAL)
    assert d["total"]["status"] == "review"


def test_score_counts():
    row = {"id": "x", "schema": "gst", "expected": {**dict.fromkeys(GST_BILL.fields), "total": UNREADABLE, "date": "01-05-2026"}}
    got = {**dict.fromkeys(GST_BILL.fields), "total": "500.00", "date": "01-05-2026", "igst": "9.00"}
    n, errors = score([row], {"x": {"A": json.dumps(got)}}, "plain Patram (A)")
    assert (n["printed"], n["right"], n["wrong"], n["abstain_ok"]) == (1, 1, 2, 5) and len(errors) == 2


def test_money_grouping():
    assert [money(x) for x in (999, 1000, 123456.5, 12345678)] == ["999.00", "1,000.00", "1,23,456.50", "1,23,45,678.00"]


def test_same_seed_same_picture():
    a, b = (np.asarray(make_bill(7, "intra", "invoice", inject=True)[0]) for _ in range(2))
    assert (a == b).all()


def test_runner_resumes_and_survives_errors(tmp_path):
    rows = [{"id": str(i), "schema": "gst"} for i in range(4)]
    calls = []

    def ask(image, prompt):
        calls.append(prompt)
        if len(calls) == 5:
            raise RuntimeError("boom")
        return {"text": "{}", "seconds": 1}
    images = {r["id"]: lambda: None for r in rows}
    out = str(tmp_path / "a.jsonl")
    assert run(rows, images, ask, out, 5) and len(calls) == 12
    assert run(rows, images, ask, out, 5) and len(calls) == 13  # only the failed one again


def _receipt(c):
    a = {"subtotal": None, "tax": None, "total": "72,000", "cash": "72,000", "change": None}
    return {"A": json.dumps(a), "B": json.dumps(a), "C": json.dumps(c)}


def test_witness_can_object_but_need_not_speak():
    def status(c, field):
        return decide(_receipt(c), RECEIPT, **FINAL)[field]["status"]

    fits = {"label": "TOTAL", "amount": "72,000"}
    assert status({"total": fits}, "total") == "accept"
    assert status({"total": None}, "total") == "accept"  # silence is fine here
    assert status({"total": {"label": "TOTAL", "amount": "27,000"}}, "total") == "review"
    assert status({"total": {"label": "Kembali", "amount": "72,000"}}, "total") == "review"
    # card payments were read as cash, so cash needs a label that says so
    assert status({"cash": None}, "cash") == "review"
    assert status({"cash": {"label": "BCA Card", "amount": "72,000"}}, "cash") == "review"
    assert status({"cash": {"label": "TUNAI", "amount": "72,000"}}, "cash") == "accept"
    # A and B see nothing but C does
    assert status({"tax": {"label": "Tax", "amount": "500"}}, "tax") == "review"


def _as_list(c, fields=tuple(RECEIPT.fields)):
    return json.dumps([c.get(k) or {"label": None, "amount": None} for k in fields])


def test_witness_that_answers_with_a_list_is_still_heard():
    def statuses(c_text):
        got = decide({**_receipt({}), "C": c_text}, RECEIPT, **FINAL)
        return {k: got[k]["status"] for k in ("total", "cash")}

    fits = {"total": {"label": "TOTAL", "amount": "72,000"}, "cash": {"label": "TUNAI", "amount": "72,000"}}
    assert statuses(_as_list(fits)) == {"total": "accept", "cash": "accept"}
    assert statuses("```json\n" + _as_list(fits) + "\n```") == {"total": "accept", "cash": "accept"}
    assert statuses(json.dumps([fits])) == {"total": "accept", "cash": "accept"}  # the usual object in a list
    # it can object, with another amount or with a label that does not fit
    assert statuses(_as_list({**fits, "total": {"label": "TOTAL", "amount": "27,000"}}))["total"] == "review"
    assert statuses(_as_list({**fits, "cash": {"label": "BCA Card", "amount": "72,000"}}))["cash"] == "review"
    assert statuses(_as_list({"total": fits["cash"], "cash": fits["total"]})) == {"total": "review", "cash": "review"}


def test_answers_that_cannot_be_matched_to_the_fields_go_to_review():
    fits = {"total": {"label": "TOTAL", "amount": "72,000"}, "cash": {"label": "TUNAI", "amount": "72,000"}}
    for text in (_as_list(fits, ("subtotal", "total", "cash", "change")),  # one field left out, but which?
                 _as_list(fits)[:-20], json.dumps(fits)[:-5],              # cut off: only inner pieces are valid JSON
                 json.dumps([{"total": "72,000"}, {"cash": "72,000"}]), '{"label": "TOTAL", "amount": "72,000"}'):
        got = decide({**_receipt({}), "C": text}, RECEIPT, **FINAL)
        assert {d["status"] for d in got.values()} == {"review"}, text


def test_soft_page_sends_only_uncheckable_fields_to_a_person():
    v = {"invoice_no": "B/26-27/8603", "date": "10 Sep 2026", "seller_gstin": None, "taxable_value": None,
         "cgst": None, "sgst": None, "igst": None, "total": "4,991.00"}
    c = {"invoice_no": {"label": "Bill No", "amount": v["invoice_no"]}, "date": {"label": "Dt", "amount": v["date"]},
         "total": {"label": "NET AMOUNT", "amount": v["total"]}}
    d = decide({"A": json.dumps(v), "B": json.dumps(v), "C": json.dumps(c)}, GST_BILL, **{**FINAL, "soft": True})
    assert [d[k]["status"] for k in ("invoice_no", "date", "total")] == ["review", "review", "accept"]


def test_page_check_tells_soft_from_sharp():
    for name in ("clean", "photocopy", "shadow", "skew"):
        assert not is_soft(f"data/dev/1000_{name}.jpg"), name
    for name in ("blur", "lowres"):
        assert is_soft(f"data/dev/1000_{name}.jpg"), name


@pytest.mark.parametrize("name", ["dev", "test"])
def test_saved_answers_still_give_the_saved_report(name, capsys):
    """The rules were frozen before the test run: a change to them shows up here."""
    assert reproduce([name]) == {name: "same"}


def test_read_bill_gives_every_field_a_status():
    from read_bill import read_bill

    v = {"invoice_no": "SB/26-27/0391", "date": "21 Sep 2026", "seller_gstin": "00QYGT1783E1ZB", "taxable_value": "2,398.00",
         "cgst": "215.82", "sgst": "215.82", "igst": None, "total": "2,830.00"}
    got = read_bill("data/dev/1000_clean.jpg", lambda image, prompt: {"text": json.dumps(v)})
    assert set(got) == set(GST_BILL.fields)
    assert got["seller_gstin"]["status"] == "review"  # a letter is missing, the check digit fails
    assert got["total"]["status"] == "accept" and got["igst"]["status"] == "abstain"
