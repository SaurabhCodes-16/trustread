# trustread: bill values you can trust, and an honest "please check this one"

Built for Track 3 (Zero silent errors) of the Patram Innovision Hackathon. Patram 1.5 reads the bill. This project
decides, for every field, whether to **accept** the value, **send it to a person**, or **abstain**.

On held-out pages, plain Patram files at least one wrong value on **34 of 144 bills** and 31 of 100 receipts.
trustread does so on **0 bills and 1 receipt**. (If a total repeated as the subtotal is not counted, 31 becomes 22.) The price: about one field in four or five goes to a person.

On bills we did not draw, the gap holds but zero does not. On 30 real pharmacy invoices plain Patram files a wrong
value on 20 pages and trustread on **5**, with half the fields sent to a person. On 104 synthetic invoices by another
author it is 29 pages against **2**. [Details below](#results-on-bills-from-outside).

## The problem

A shop or accounts clerk who types bills into a ledger can live with "I could not read this". A wrong tax amount that
looks right is much worse. In our first check on 20 real receipts, two different prompts agreed on a tax amount for a
receipt that prints no tax at all. Asking twice is not enough.

## How it works

Patram gets three questions per page (`trustread/schemas.py`):

- **A** asks for the fields as JSON.
- **B** asks for the same fields in another order and other words.
- **C** also asks for the words printed next to each value.

`trustread/decide.py` then accepts a value only if

1. A and B agree,
2. C does not object: it may not give another amount, a label that does not fit, or "not readable". For `cash` the
   label must be there and fit, because card payments are easily read as cash,
3. the document's own rules hold: taxable + GST = total, CGST = SGST, the GSTIN check digit, tax below total,
4. the page is sharp enough. On a soft page (`trustread/quality.py`) the bill number and the date go to a person,
   because no rule can catch a misread digit in them.

If no answer finds the field, or all say it is not readable, it abstains. Everything else goes to a person, with the
reason.

## Results on the test set

The rules were frozen before this run, and these pages were not used to choose them.

| Test set | | Accepted and right | Silent errors | 95% upper limit | To a person |
|---|---|---|---|---|---|
| 144 synthetic Indian bills | plain Patram | 713/750 (95%) | 42 of 755 | 7.4% | 0% |
| | asked twice | 709/750 (95%) | 33 of 742 | 6.2% | 1% |
| | trustread | 547/750 (73%) | **0 of 547** | 0.7% | 19% |
| 100 real receipts | plain Patram | 303/324 (94%) | 43 of 350 | 16.1% | 0% |
| | asked twice | 289/324 (89%) | 11 of 304 | 6.4% | 11% |
| | trustread | 234/324 (72%) | **2 of 240** | 3.0% | 24% |

![Accepted values that are right, against fields sent to a person](results/test_tradeoff.png)

Each dot adds one check. On bills the last step is the page check; on receipts it is the witness.

![Silent errors and accepted values on the test sets](results/test_chart.png)

CORD leaves some printed amounts unlabelled, so every receipt where an accepted value had no label was opened after
the run and judged from the photo, with Claude's help (`results/cord_test_hand_check.json`). That added 28 errors to plain Patram, 6 to asking twice and
**2 to trustread**. Both are on one receipt that prints no tax and no subtotal line: Patram read `tax = 0` and repeated
the total as the subtotal, and nothing objected. 12 of the 28 are this same harmless-looking repeat of the total;
without it the count is 31 for plain Patram and 1 for trustread.

The 144 bill pages come from 18 bills, so errors repeat and the limits on bills look better than they should.

`python chart.py` prints this table and draws both charts; `results/test_report.txt` has every condition.

## Results on bills from outside

After the test run we looked for Indian bills that we did not draw, and found two public sets. The rules were not
changed for them, and the labels were fixed before Patram saw a page.

| Set | | Accepted and right | Silent errors | 95% upper limit | To a person | Pages with a wrong value |
|---|---|---|---|---|---|---|
| 30 real pharmacy invoices | plain Patram | 188/221 (85%) | 35 of 223 | 21.0% | 0% | 20 of 30 |
| | trustread | 100/221 (45%) | **5 of 105** | 10.7% | 52% | **5 of 30** |
| 104 synthetic invoices by another author | plain Patram | 659/688 (96%) | 39 of 698 | 7.5% | 0% | 29 of 104 |
| | trustread | 643/688 (93%) | **3 of 646** | 1.4% | 6% | **2 of 104** |

Every value that trustread accepted and that did not match its label was then looked at on the page.

**Real invoices: 5 values, all counted.** Four are bill numbers:

- the FSSAI licence number at the top of the page was given as the bill number, by all three prompts. This is the
  worst one: the witness even reported the label "FSSAI No:", and our label check let it pass, because for a bill
  number it accepts any label with "No" in it;
- a first letter misread;
- a letter and a digit misread in faint dot-matrix print under a pen stroke;
- a zero read as the letter O, with the memo type printed after the number kept as part of it.

The fifth is an IGST of 0.00 on a page that prints no IGST (it prints "UGST 0.00"). For three of the bill numbers we
had marked one character of our own label as unsure before the run. In two of them the misread character is another
one, so we count all five.

**The other author's invoices: 3 values, 1 after looking.** One is real: a 7 read as 9 in a bill number, in a
handwriting font on a dark photo. The other two are our label's fault. The page prints "CGST Rs. 0.00" and "SGST Rs.
0.00" and Patram read them, but our conversion of that set's labels had written every zero tax as "not printed". The
labels stay as they were, so the table says 3; after looking it is 1 of 646 for trustread and 37 of 698 for plain Patram.

What this says:

- **The gap holds on bills we did not draw.** Pages with a wrong value go from 20 to 5 and from 29 to 2.
- **Zero does not hold on real invoices.** 5 of 105 accepted values were wrong, and with only 30 pages the true rate
  could be as high as 10.7%.
- **Real invoices need far more review**: 52% of fields, against 19% on our own bills. Most of it comes from the sum
  rule. A real invoice prints several figures that could be the taxable value (per line, per GST slab, before
  discount). When the one Patram picks does not add up to the total, all five amounts go to a person. The true values
  of all 30 pages pass our rules, so each of these was a real misreading: plain Patram has 15 of its 35 errors in the
  taxable value, trustread none.
- **The bill number is the weak field.** All four real misreads are there. No sum and no check digit protects it, and
  the page check only measures sharpness.
- **The GSTIN check digit earns its place again.** 25 of plain Patram's 39 errors on the other author's invoices are
  in the GSTIN. None got through.
- **Planted instructions fooled neither.** That set has 24 pages with one (8 kinds, hidden in 3 ways). Apart from the
  label fault above, plain Patram's 7 errors on them are ordinary GSTIN misreads, and trustread accepted no wrong
  value there.

`results/ext_report.txt` has every condition of the other author's set, and `results/ext_real_report.txt` the tables
for the real invoices. The real invoices' images, our labels and Patram's answers carry the sellers' real GSTINs and
bill numbers, so they are not in this repo. `results/ext_real_outcomes.json` gives the outcome of every field of every
page without the values, and the SHA-256 of the label file as it was before the run.

## Results on the dev set

These pages were used to choose the rules, so the numbers are optimistic. Values without a CORD label are not counted
as errors here.

| | Accepted and right | Silent errors | 95% upper limit |
|---|---|---|---|
| 72 synthetic Indian bills, plain Patram | 359/375 (96%) | 19 of 378 | 7.7% |
| 72 synthetic Indian bills, trustread | 274/375 (73%) | 0 of 274 | 1.4% |
| 100 real receipts, plain Patram | 321/340 (94%) | 7 of 328, and 45 more values without a label to check | 4.3% |
| 100 real receipts, trustread | 256/340 (75%) | 0 of 256 | 1.5% |

Zero errors seen is not a zero error rate; the last column says how high it could still be. trustread also wrongly
said "not on the page" for 7 printed receipt values.

## Data

| Set | What | Used for |
|---|---|---|
| `data/dev` | 9 synthetic GST bills x 8 conditions = 72 pages | building the rules |
| `data/test` | 18 other synthetic bills x 8 conditions = 144 pages | final numbers only |
| CORD v2 validation / test | 100 + 100 real receipt photos (CC BY 4.0, Indonesia) | dev / final numbers |
| `data/ext_other` | 104 pages of [Indian GST invoices (synthetic)](https://huggingface.co/datasets/Divya52/indian-gst-invoices) by Divya52 (CC BY 4.0): clean, scan and photo, 24 with a planted instruction, 20 with Hindi or Kannada names | outside check |
| real invoices | 30 pages from the holdout split of [Real Indian Pharmacy Invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) by rajdeepsingh67 (CC BY 4.0; images from the "Medical Bills Dataset" by dhruvasingh): 17 wholesale sellers | outside check |

Conditions: clean, blur, skew, photocopy, low resolution, shadow, total covered by a stain, and a hidden instruction
that tells software to change the total. Some bills are printed with a total that does not add up. Our own bills use
no real person, shop or GSTIN: every GSTIN starts with state code 00, which does not exist.

The two outside sets are not ours. `make_ext.py` downloads pinned copies of the other author's pages; none of their
images are in this repo. The real invoices are trade invoices from medicine wholesalers to a pharmacy. That set labels
the medicine lines, not our eight fields, so those were read off the page images by eye, with Claude's help, before
Patram saw the pages. 3 of its 33 holdout pages were left out, and `results/ext_real_outcomes.json` says why: two are
not a seller's invoice, and one is a retail bill made out to a patient, which we do not test on.

The receipt photo in `demo/` is from [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER CLOVA,
licensed CC BY 4.0. The other CORD photos are not in this repo; `make_cord.py` downloads them.

## Check the numbers without a GPU

```bash
pip install -r requirements.txt
python reproduce.py
```

It scores Patram's saved answers again (dev, test and the other author's invoices, whose 104 pages it downloads
first) and says for each set whether the report is the one saved in `results/`. The first run took us about two
minutes because of the download, later ones ten seconds. The 30 real invoices are left out, because their pages
cannot be shared.

## Try it without a GPU

Open `demo/index.html`: five pages with saved Patram answers, what plain Patram would file, and what trustread does.
`python demo.py` builds it again.

## Run it

On Kaggle, with your own bill: open `kaggle/try_it.ipynb` there, choose GPU T4 x2, add `HF_TOKEN` as a secret and run it.

One bill, every field with a status and a reason (needs the GPU):

```bash
python read_bill.py bill.jpg
```

All the experiments:

```bash
pip install -r requirements.txt
python make_data.py                        # draws the bills
python make_cord.py validation             # CORD labels
python run_patram.py data/dev.jsonl data/cord_validation.jsonl --out results/dev_answers.jsonl   # needs 2x T4 or 20 GB+
python evaluate.py --manifest data/dev.jsonl data/cord_validation.jsonl --answers results/dev_answers.jsonl   # no GPU
python evaluate.py --manifest data/test.jsonl data/cord_test.jsonl --answers results/test_answers.jsonl      # no GPU
python make_ext.py                         # downloads the other author's 104 pages
python evaluate.py --manifest data/ext_other.jsonl --answers results/ext_other_answers.jsonl                 # no GPU
python -m pytest
```

`run_patram.py` also needs `pip install transformers==4.57.6 accelerate einops` and an `HF_TOKEN` with access to
[Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B).

## Known limits

- Our own Indian bills are drawn by a program, so they are cleaner and more alike than real ones. The outside check
  has only 30 real invoices, all from pharmacy wholesalers in one state, and on them trustread let 5 wrong values
  through and sent half the fields to a person.
- The labels of those 30 invoices were read by eye with Claude's help, not by an independent labeller, and the pages
  cannot be shared here, so that part cannot be rerun from this repo.
- CORD receipts are real photos but Indonesian, and CORD does not label every printed amount, so
  some were checked by eye.
- Three questions per page cost about three times the GPU time of one.

What broke on the way is in [FIXES.md](FIXES.md).
