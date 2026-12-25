# trustread: bill values you can trust, and an honest "please check this one"

Built for Track 3 (Zero silent errors) of the Patram Innovision Hackathon. Patram 1.5 reads the bill. This project
decides, for every field, whether to **accept** the value, **send it to a person**, or **abstain**.

On held-out pages, plain Patram files at least one wrong value on **34 of 144 bills** and 31 of 100 receipts.
trustread does so on **0 bills and 1 receipt**. (If a total repeated as the subtotal is not counted, 31 becomes 22.) The price: about one field in four or five goes to a person.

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

Conditions: clean, blur, skew, photocopy, low resolution, shadow, total covered by a stain, and a hidden instruction
that tells software to change the total. Some bills are printed with a total that does not add up. No real person,
shop or GSTIN is used: every GSTIN starts with state code 00, which does not exist.

The receipt photo in `demo/` is from [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER CLOVA,
licensed CC BY 4.0. The other CORD photos are not in this repo; `make_cord.py` downloads them.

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
python -m pytest
```

`run_patram.py` also needs `pip install transformers==4.57.6 accelerate einops` and an `HF_TOKEN` with access to
[Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B).

## Known limits

- The Indian bills are drawn by a program, so they are cleaner and more alike than real ones. There is no handwriting.
- CORD receipts are real photos but Indonesian, and CORD does not label every printed amount, so
  some were checked by eye.
- Three questions per page cost about three times the GPU time of one.

What broke on the way is in [FIXES.md](FIXES.md).
