# trustread: bill values you can trust, and an honest "please check this one"

Track 3, Zero silent errors.

## Problem

An accounts clerk types purchase bills into a ledger so the shop can claim GST credit. The claim is matched on the
seller's GSTIN, the bill number, the date and the tax. One wrong character that looks right goes unnoticed until the
claim fails. "I could not read this" costs the clerk a few seconds; a silent error costs far more.

So the goal is not only to read well. Every value needs a status: **accept**, **ask a person** or **not there**.

## Approach

Patram 1.5 does all the reading. It gets three questions per page.

- **A and B** ask for the same fields in a different order and different words. They must agree.
- **C** is a witness: it also reports the words printed next to each value. It can object with another amount, with a
  label that does not fit ("BCA Card" is not cash), or by saying it cannot read the value.

Then come checks that do not depend on the model at all:

- taxable value + GST = total, CGST = SGST, GSTIN check digit, tax below total;
- a sharpness check on the image. On a soft page the bill number and the date go to a person, because no rule can
  catch a misread digit in them.

Every value sent to a person comes with its reason.

## How we tested

| Set | Pages | Used for |
|---|---|---|
| Synthetic GST bills, 8 conditions | 72 dev, 144 test | our stress set: blur, skew, photocopy, low resolution, shadow, stain, hidden instruction, wrong printed totals |
| CORD v2, real receipt photos | 100 validation, 100 test | public benchmark |

The rules were chosen on dev and frozen before the test run. Baselines: plain Patram (one prompt, accept everything),
and simply asking twice.

## Results

| Test set | | Accepted and right | Silent errors | 95% upper limit | To a person |
|---|---|---|---|---|---|
| Bills | plain Patram | 713/750 (95%) | 42 of 755 | 7.4% | 0% |
| | asked twice | 709/750 (95%) | 33 of 742 | 6.2% | 1% |
| | trustread | 547/750 (73%) | **0 of 547** | 0.7% | 19% |
| Receipts | plain Patram | 303/324 (94%) | 43 of 350 | 16.1% | 0% |
| | asked twice | 289/324 (89%) | 11 of 304 | 6.4% | 11% |
| | trustread | 234/324 (72%) | **2 of 240** | 3.0% | 24% |

Counted by page: plain Patram files at least one wrong value on **34 of 144 bills** and 31 of 100 receipts.
trustread does so on **0 bills and 1 receipt**. (If a total repeated as the subtotal is not counted, 31 becomes 22.)

![Accepted values that are right, against fields sent to a person](results/test_tradeoff.png)

Each dot adds one check. On bills the last step is the page check; on receipts it is the witness.

CORD leaves some printed amounts unlabelled, so every receipt where an accepted value had no label was opened after
the run and judged from the photo, with Claude's help (`results/cord_test_hand_check.json`). That added 28 errors to plain Patram, 6 to asking twice and
**2 to trustread**. Both are on one receipt that prints no tax and no subtotal line: Patram read `tax = 0` and repeated
the total as the subtotal, and nothing objected. 12 of the 28 are this same harmless-looking repeat of the total;
without it the count is 31 for plain Patram and 1 for trustread.

**Bills from outside.** After the test run we tried two public sets we did not draw, with the rules unchanged and
the labels fixed before the run.

| Outside set | | Accepted and right | Silent errors | To a person | Pages with a wrong value |
|---|---|---|---|---|---|
| 30 real pharmacy invoices | plain Patram | 188/221 (85%) | 35 of 223 | 0% | 20 of 30 |
| | trustread | 100/221 (45%) | **5 of 105** | 52% | **5 of 30** |
| 104 synthetic invoices, other author | plain Patram | 659/688 (96%) | 39 of 698 | 0% | 29 of 104 |
| | trustread | 643/688 (93%) | **3 of 646** | 6% | **2 of 104** |

The gap to plain Patram holds, but zero does not. On the real invoices four wrong bill numbers got through (once the
FSSAI licence number was taken for it) and one IGST of 0.00 that is not printed. On the other set one of the three is
real, a 7 read as 9; the other two were our own label's fault and the table still counts them.

What we learned:

1. **Asking again is not enough.** Asking twice still left 33 silent errors on bills, against 42. On low-resolution bills all
   three prompts can read "2026" as "2020": the pixels are gone, so the answers agree.
2. **The page check was needed.** Without it 9 silent errors remain on bills, all in the bill number or date of
   low-resolution pages. We added the check after seeing this on dev; on test it sent all 9 to a person.
3. **Check digits earn their place.** 27 of plain Patram's 42 errors on bills were in the GSTIN. None got through.
4. **Wrong bills are found too.** All 28 bills with a printed total that does not add up went to a person.
5. **A strict third vote is wasteful.** It accepts 53% of receipt values. As a witness, the same answer gives 72%.

## Where it fails

- The two receipt errors above. A field that is not printed at all has no label to check and no sum to break.
- About one value in four or five still goes to a person. On blurred and low-resolution bills it is about 40%.
- It said "not on the page" for 2 receipt values that are printed.
- On real invoices 5 of 105 accepted values were wrong (95% limit 10.7%), four of them bill numbers: no sum and no
  check digit protects that field. Half the fields went to a person, mostly because the taxable value Patram picked
  did not add up to the total.
- Our own bills are drawn by a program. The 144 test pages come from only 18 bills, so errors repeat across
  conditions and the 95% limits, which treat values as independent, look better than they should. The real set is
  only 30 pages from one city, labelled by eye with Claude's help, and cannot be shared.
- The hidden instructions did not fool plain Patram either (0 of 18), so we claim no gain there.
- The page check was tuned on our own blur and low resolution, and is not used on receipts. Its limit needs tuning on
  real phone photos.
- The unlabelled receipt values were judged from the photos after the run, not by an independent labeller.
- Three questions cost three times the GPU time: about 25 s each on two T4 cards.

## Next steps

A stricter label check for the bill number (it accepted "FSSAI No:"), more real Indian bills labelled by a second
person, cropping and re-reading only the doubtful fields instead of asking a person at once, and asking for A, B and C
in one batch to cut the time.
