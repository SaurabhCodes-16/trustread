# trustread

Patram 1.5 reads a bill. trustread decides for every field whether to **accept** the value, **send it to a person** or
**abstain**. Built for Track 3 (Zero silent errors) of the Patram Innovision Hackathon.

A silent error is a value that was accepted but is not what the page prints.

## How it works

Patram gets three questions per page: **A** and **B** ask for the same fields in different words, **C** also asks for
the label printed next to each value. A value is accepted only if

1. A and B agree,
2. C does not object with another amount, a label that does not fit, or "not readable" (`cash` must have a fitting label),
3. the rules hold: taxable + GST = total, CGST = SGST, GSTIN check digit, tax below total,
4. the page is sharp enough (bill number and date only, because no rule can check them).

If no answer finds the field, or all say it is not readable, it abstains. Everything else goes to a person, with the reason.

## Results

| Set | | Accepted and right | Silent errors | 95% upper limit | To a person | Pages with a silent error |
|---|---|---|---|---|---|---|
| 144 synthetic Indian bills | plain Patram | 713/750 (95%) | 42 of 755 | 7.4% | 0% | 34 |
| | trustread | 547/750 (73%) | **0 of 547** | 0.7% | 19% | **0** |
| 100 real receipts | plain Patram | 303/324 (94%) | 43 of 350 | 16.1% | 0% | 31 |
| | trustread | 224/324 (69%) | **2 of 230** | 3.1% | 27% | **1** |
| 30 real pharmacy invoices | plain Patram | 188/221 (85%) | 35 of 223 | 21.0% | 0% | 20 |
| | trustread | 100/221 (45%) | **5 of 105** | 10.7% | 52% | **5** |
| 104 synthetic invoices, other author | plain Patram | 659/688 (96%) | 39 of 698 | 7.5% | 0% | 29 |
| | trustread | 643/688 (93%) | **3 of 646** | 1.4% | 6% | **2** |

![Silent errors and accepted values on the test sets](results/test_chart.png)

- The rules were chosen on separate dev pages and frozen before these runs. One bug was fixed afterwards: on 10 of the
  244 test pages C answered with a bare list and was ignored. Before the fix, trustread had 234/324 and 2 of 240 on
  receipts; its numbers on the bills did not change.
- Receipt values without a label in CORD were judged from the photo, with Claude's help.
- 2 of the 3 errors on the other author's invoices are mistakes in our labels. The table still counts them.

More detail: [WRITEUP.md](WRITEUP.md), [FIXES.md](FIXES.md) and the reports in `results/`.

## Known limits

- Zero does not hold on real invoices. 4 of the 5 errors there are bill numbers, which no sum or check digit protects.
- Our own bills are drawn by a program, and the 144 pages come from 18 bills, so their limits look better than they should.
- The 30 real invoices are all from pharmacy wholesalers in one state. Their labels were read by eye with Claude's help.
- Three questions per page take about three times the GPU time of one.

## Run it

Without a GPU: open `demo/index.html` for five example pages, or score Patram's saved answers again. This downloads the
other author's 104 pages; the 30 real invoices cannot be shared and are left out.

```bash
pip install -r requirements.txt
python reproduce.py
python -m pytest
```

With a GPU (2x T4 or 20 GB+) and an `HF_TOKEN` that has access to
[Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B):

```bash
pip install transformers==4.57.6 accelerate einops
python read_bill.py bill.jpg                    # Indian GST bill
python read_bill.py receipt.jpg --schema cord   # shop receipt
```

On Kaggle, use `kaggle/try_it.ipynb`. To ask Patram about a whole set again, see `run_patram.py` and `evaluate.py`.

## Data

| Set | Source | Licence |
|---|---|---|
| Synthetic bills | `make_data.py`; every GSTIN has state code 00, which does not exist | our own |
| Receipts | [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER CLOVA (Indonesia); one photo is in `demo/` | CC BY 4.0 |
| Other author's invoices | [Indian GST invoices (synthetic)](https://huggingface.co/datasets/Divya52/indian-gst-invoices) by Divya52 | CC BY 4.0 |
| Real invoices | [Real Indian Pharmacy Invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) by rajdeepsingh67, images from the "Medical Bills Dataset" by dhruvasingh | CC BY 4.0 |

The real invoices carry real GSTINs and bill numbers, so their pages, labels and answers are not in this repo.
`results/ext_real_outcomes.json` has the outcome of every field without the values.
