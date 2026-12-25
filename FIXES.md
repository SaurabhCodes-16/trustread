# What broke and how it was fixed

| # | Date | What broke | Cause | Fix |
|---|---|---|---|---|
| 1 | 2026-12-23 | Kaggle run failed with HTTP 400 on `HF_TOKEN` | The run was pushed from the CLI before the secret was attached to the notebook | Start runs from the Kaggle website, with the secret ticked |
| 2 | 2026-12-23 | 403 on the gated model | The token belonged to another Hugging Face account that had not accepted the conditions | Accept them on that account; check with `auth_check` before queueing for a GPU |
| 3 | 2026-12-23 | `unexpected keyword argument 'images'` | `AutoProcessor.from_pretrained(token=...)` silently returned only a tokenizer for the gated repo | Put the token in the `HF_TOKEN` environment variable and assert that the image processor is there |
| 4 | 2026-12-23 | Receipt 55: tax = 60.000 accepted, but no tax is printed | Both prompts made the same mistake, so agreement alone said "trust it" | Rule "tax is less than total", plus a third prompt that must quote the printed label |
| 5 | 2026-12-23 | Receipt 12: a GoPay (e-wallet) payment accepted as cash | Same | The quoted label must look like the field |
| 6 | 2026-12-24 | The label check still took "GoPay" as cash | The pattern `pay` also matched inside a word | Whole words only; found by a unit test |
| 7 | 2026-12-24 | `Temporary failure in name resolution` in the first cell on Kaggle | The session had no working network at the start, although Internet was on | The first cell now waits up to 10 minutes for the network and retries the secret |
| 8 | 2026-12-24 | `No user secrets exist for kernel id ... HF_TOKEN` | Kaggle secrets are attached per notebook, and the new notebook had none | Moved the run into the notebook that already has the secret |
| 9 | 2026-12-24 | HTTP 400 on the secret again, in the notebook that has it | Runs pushed from the CLI do not get secrets at all | Push code with `--no-run`, then start the run on the website |
| 10 | 2026-12-24 | Dev run: 5 silent errors on low-resolution bills, all in the bill number or date ("2026" read as "2020" by all three prompts) | Asking again does not help when the pixels are gone, and no rule checks these two fields | New page check (`trustread/quality.py`): on a soft page these two fields go to a person |
| 11 | 2026-12-24 | Dev run: only 53% of receipt values accepted, although A = B made no labelled mistake there | Prompt C was a full third vote and often leaves the label out | C is now a witness: it can object, but its silence only counts for `cash`, where 9 card or unlabelled payments were read as cash |
| 12 | 2026-12-25 | Test run: the report said 0 silent errors on receipts, but `tax = 0` was accepted on a receipt with no tax line | CORD leaves that field empty, so the script lists the value as "no label" and not as an error | Opened every such receipt and judged it from the photo (`results/cord_test_hand_check.json`): 2 errors for trustread. Rules left as they were |
| 13 | 2026-12-25 | `read_bill.py` on a GPU gave the saved answers for both bills but not for the receipt: one prompt read 309,000, not 308,000 | The demo photo was a JPEG copy, not the original PNG that the saved answers came from (decoding is greedy, so the input is what changed) | The demo now holds the original PNG. The changed values had gone to a person, not through |
