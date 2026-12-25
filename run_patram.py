"""Ask Patram 1.5 every prompt about every page and save its raw answers. This is the only step that needs a GPU.

Run it again after a stop and it continues where it was.
"""
import argparse
import gc
import io
import json
import os
import random
import time

from PIL import Image

from trustread.schemas import SCHEMAS

MODEL_ID = "bharatgenai/Patram1.5-7B"


def load_model():
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    # HF_TOKEN must be in the environment: AutoProcessor ignores token= here and would return only a tokenizer
    processor = AutoProcessor.from_pretrained(MODEL_ID, trust_remote_code=True)
    assert hasattr(processor, "image_processor"), f"got only {type(processor).__name__}, is HF_TOKEN set?"
    room = {i: f"{int(torch.cuda.get_device_properties(i).total_memory / 1e9 * 0.72)}GB" for i in range(torch.cuda.device_count())}
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID, trust_remote_code=True, torch_dtype=torch.bfloat16, device_map="auto", max_memory=room).eval()
    spilled = {str(d) for d in model.hf_device_map.values()} & {"cpu", "disk"}
    assert not spilled, "the weights do not fit on the GPUs"
    return model, processor


def make_ask(model, processor, max_new_tokens):
    import torch

    def ask(image, prompt):
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = processor(text=[text], images=[image], return_tensors="pt").to(model.device)
        n = inputs["input_ids"].shape[1]
        t = time.time()
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False, temperature=None)[0][n:]
        return {"text": processor.tokenizer.decode(out, skip_special_tokens=True).strip(), "seconds": round(time.time() - t, 2),
                "tokens_in": int(n), "tokens_out": len(out), "cut_off": len(out) >= max_new_tokens}
    return ask


def open_images(rows, root):
    """id -> function returning the page image."""
    out, cord = {}, {}
    for r in rows:
        if "image" in r:
            out[r["id"]] = lambda r=r: Image.open(os.path.join(root, r["image"])).convert("RGB")
        else:
            split = r["id"].split("_")[1]
            if split not in cord:
                import pandas as pd

                from make_cord import parquet
                cord[split] = pd.read_parquet(parquet(split), columns=["image"]).image
            out[r["id"]] = lambda r=r, s=split: Image.open(io.BytesIO(cord[s][r["row"]]["bytes"])).convert("RGB")
    return out


def run(rows, images, ask, out_path, max_minutes, prompts="ABC"):
    done = set()
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as f:
            done = {(r["id"], r["prompt"]) for r in map(json.loads, f) if "error" not in r}
    todo = [r for r in rows if any((r["id"], p) not in done for p in prompts)]
    print(f"{len(rows)} pages, {len(rows) - len(todo)} already done", flush=True)
    start = time.time()
    for n, row in enumerate(todo, 1):
        if time.time() - start > max_minutes * 60:
            print("time limit reached, run again to continue")
            return False
        image = images[row["id"]]()
        for p in prompts:
            if (row["id"], p) in done:
                continue
            r = {"id": row["id"], "prompt": p}
            try:
                r.update(ask(image, SCHEMAS[row["schema"]].prompts[p]))
            except Exception as e:  # one bad page must not end the run
                r["error"] = f"{type(e).__name__}: {e}"[:300]
            if "error" in r:
                gc.collect()
                print(row["id"], p, r["error"], flush=True)
            with open(out_path, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        if n <= 3 or n % 10 == 0:
            m = (time.time() - start) / 60
            print(f"{n}/{len(todo)} pages, {m:.0f} min, about {m / n * (len(todo) - n):.0f} min left", flush=True)
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("manifests", nargs="+")
    ap.add_argument("--images", default="data")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-minutes", type=float, default=600)
    ap.add_argument("--max-new-tokens", type=int, default=450)
    a = ap.parse_args()
    rows = []
    for m in a.manifests:
        with open(m, encoding="utf-8") as f:
            part = [json.loads(x) for x in f]
        random.Random(0).shuffle(part)  # if time runs out, what we have is still a fair sample
        rows += part
    run(rows, open_images(rows, a.images), make_ask(*load_model(), a.max_new_tokens), a.out, a.max_minutes)
