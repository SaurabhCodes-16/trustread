# trustread: bill values you can trust, and an honest "please check this one"

Track 3, Zero silent errors. Code, data and Patram's saved answers: https://github.com/SaurabhCodes-16/trustread

**In short:** plain Patram files at least one wrong value on 34 of 144 test bills and on 20 of 30 real invoices;
trustread on 0 and on 5. The price is review: 19% of the fields go to a person on the test bills, 52% on the real
invoices.

## Problem

An accounts clerk types purchase bills into a ledger so the shop can claim GST credit. The claim is matched on the
seller's GSTIN, the bill number, the date and the tax. One wrong character that looks right goes unnoticed until the
claim fails. "I could not read this" costs the clerk a few seconds; a silent error costs far more. So every value
needs a status: **accept**, **ask a person** or **not there**.

## Approach

Patram 1.5 does all the reading. It gets three questions per page.

- **A and B** ask for the same fields in a different order and different words. They must agree.
- **C** is a witness: it also reports the words printed next to each value. It can object with another amount, with a
  label that does not fit ("BCA Card" is not cash), or by saying it cannot read the value.

Then come checks that do not depend on the model at all:

- taxable value + GST = total, CGST = SGST, GSTIN check digit, tax below total;
- a sharpness check on the image. On a soft page the bill number and the date go to a person, because no rule can
  catch a misread digit in them.

Every value sent to a person comes with its reason. An example from the test set:

![The bill number and date of test bill 5016, as printed and at low resolution](results/example_lowres.png)

| | invoice_no | date | seller_gstin | taxable_value | cgst | sgst | igst | total |
|---|---|---|---|---|---|---|---|---|
| Patram read | INV/Z627/9266 | 19 Aug 2020 | 00MNQHK7051F1ZC | 7,771.00 | none | none | 1,398.78 | Rs. 9,170.00 |
| trustread | **ask a person** | **ask a person** | accept | accept | not there | not there | accept | accept |

All three prompts agreed on the wrong bill number and year. The page check, not the vote, sent them to a person.

## How we tested

**Tuned and tested** on our own synthetic GST bills in 8 conditions (72 dev and 144 test pages: clean, blur, skew,
photocopy, low resolution, shadow, stain, hidden instruction; some print a total that does not add up) and on CORD v2
real receipt photos (100 validation, 100 test). **Tried afterwards, unchanged,** on two public sets we did not draw:
30 real pharmacy invoices and 104 synthetic GST invoices by another author. The rules were chosen on dev and frozen
before the test run, and the labels of the outside sets were fixed before Patram saw a page. Baselines: plain Patram
(one prompt, accept everything) and asking twice. `python reproduce.py` scores Patram's saved answers again without a
GPU and compares with the saved reports. Only the 30 real invoices are left out: their pages cannot be shared.

## Results

| Test set | | Accepted and right | Silent errors | 95% upper limit | To a person |
|---|---|---|---|---|---|
| Bills | plain Patram | 713/750 (95%) | 42 of 755 | 7.4% | 0% |
| | asked twice | 709/750 (95%) | 33 of 742 | 6.2% | 1% |
| | trustread | 547/750 (73%) | **0 of 547** | 0.7% | 19% |
| Receipts | plain Patram | 303/324 (94%) | 43 of 350 | 16.1% | 0% |
| | asked twice | 289/324 (89%) | 11 of 304 | 6.4% | 11% |
| | trustread | 224/324 (69%) | **2 of 230** | 3.1% | 27% |

Counted by page: plain Patram files at least one wrong value on **34 of 144 bills** and 31 of 100 receipts, trustread
on **0 bills and 1 receipt**.

One bug was fixed after the run: on 10 of 244 pages prompt C came back as a bare list and was ignored. Before the fix
trustread had 234/324 and 2 of 240 on receipts; its numbers on bills did not change.

CORD leaves some printed amounts unlabelled, so those were judged from the photo after the run, with Claude's help.
The table includes them: 28 errors for plain Patram, 6 for asking twice and **2 for trustread**. Both are on one
receipt that prints no tax and no subtotal: Patram read `tax = 0` and repeated the total as the subtotal, and nothing
objected. If a repeated total is not counted, plain Patram has 31 errors on 22 receipts and trustread 1.

![Accepted values that are right, against fields sent to a person](results/test_tradeoff.png)

Test set: each dot adds one check. On bills the last step is the page check; on receipts it is the witness.

| Outside set | | Accepted and right | Silent errors | To a person | Pages with a wrong value |
|---|---|---|---|---|---|
| 30 real pharmacy invoices | plain Patram | 188/221 (85%) | 35 of 223 | 0% | 20 of 30 |
| | trustread | 100/221 (45%) | **5 of 105** | 52% | **5 of 30** |
| 104 synthetic invoices, other author | plain Patram | 659/688 (96%) | 39 of 698 | 0% | 29 of 104 |
| | trustread | 643/688 (93%) | **3 of 646** | 6% | **2 of 104** |

On bills we did not draw the gap to plain Patram holds, but zero does not. On the real invoices four wrong bill
numbers got through (once the FSSAI licence number was taken for it) and one IGST of 0.00 that is not printed. On the
other set one of the three is real, a 7 read as 9; the other two are a fault in our own labels, and the table still
counts them.

What we learned:

1. **Asking again is not enough.** It still left 33 silent errors on bills, against 42. On low-resolution bills all
   three prompts can read "2026" as "2020": the pixels are gone, so the answers agree.
2. **The page check was needed.** Without it 9 silent errors remain on bills, all in the bill number or date of
   low-resolution pages. We added it after seeing this on dev; on test it sent all 9 to a person.
3. **Check digits earn their place.** 27 of plain Patram's 42 errors on bills were in the GSTIN. None got through.
4. **Wrong bills are found too.** All 28 pages whose visible total does not add up went to a person.
5. **A strict third vote is wasteful.** It accepts 59% of receipt values. As a witness, the same answer gives 69%.

## Where it fails

- **Real invoices.** 5 of 105 accepted values were wrong (95% limit 10.7%), four of them bill numbers: no sum and no
  check digit protects that field. Half the fields went to a person, mostly because the taxable value Patram picked
  did not add up to the total.
- **Values that are not printed.** The two receipt errors: such a field has no label to check and no sum to break.
  It also said "not on the page" for 2 receipt values that are printed.
- **Review load.** About one value in four or five goes to a person on our test sets; on blurred and low-resolution
  bills about 40%.
- **Our data.** Our own bills are drawn by a program, and the 144 test pages come from only 18 bills, so errors
  repeat across conditions and the 95% limits, which treat values as independent, look better than they should. The
  real set is only 30 pages from one state. Its labels and the unlabelled receipt values were read by eye with
  Claude's help, not by an independent labeller.
- **Hidden instructions** did not fool plain Patram either (0 of 18), so we claim no gain there.
- **The page check** was tuned on our own blur and low resolution, and is not used on receipts. Its limit needs
  tuning on real phone photos.
- **Time.** Three questions cost three times the GPU time: about 25 s each on two T4 cards, and about 40 s on the
  larger outside pages.

## Next steps

A stricter label check for the bill number (it accepted "FSSAI No:"), more real Indian bills labelled by a second
person, cropping and re-reading only the doubtful fields instead of asking a person at once, and asking for A, B and C
in one batch to cut the time.
