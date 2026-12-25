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
- Our bills are drawn by a program, with no handwriting. The 144 test pages come from only 18 bills, so errors
  repeat across conditions and the 95% limits, which treat values as independent, look better than they should.
- The hidden instructions did not fool plain Patram either (0 of 18), so we claim no gain there.
- The page check was tuned on our own blur and low resolution, and is not used on receipts. Its limit needs tuning on
  real phone photos.
- The unlabelled receipt values were judged from the photos after the run, not by an independent labeller.
- Three questions cost three times the GPU time: about 25 s each on two T4 cards.

## Next steps

Test on real Indian bills with permission, crop and re-read only the doubtful fields instead of asking a person at
once, and ask for A, B and C in one batch to cut the time.
