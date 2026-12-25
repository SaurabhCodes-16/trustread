"""Collect what a GPU run needs into kaggle/upload/: a private dataset and a small notebook."""
import json
import os
import shutil
import sys

split = sys.argv[1]  # dev, test or ext
# the manifests of each set; `ext` is bills from other people (make_ext.py), its first manifest is not scored
RUN = {"dev": ["dev", "cord_validation"], "test": ["test", "cord_test"], "ext": ["ext_check", "ext_real", "ext_other"]}[split]
RUN = [m for m in RUN if os.path.exists(os.path.join("data", m + ".jsonl"))]  # ext_real is not in the public repo
SCORE = [m for m in RUN if m != "ext_check"]
up = os.path.join("kaggle", "upload", split)
shutil.rmtree(up, ignore_errors=True)
ds, nb_dir = os.path.join(up, "dataset"), os.path.join(up, "notebook")
os.makedirs(nb_dir)
shutil.copytree("trustread", os.path.join(ds, "code", "trustread"), ignore=shutil.ignore_patterns("__pycache__"))
for f in ("run_patram.py", "evaluate.py", "make_cord.py"):
    shutil.copy(f, os.path.join(ds, "code"))
shutil.copytree(os.path.join("data", split), os.path.join(ds, "data", split), ignore=shutil.ignore_patterns("*.parquet", "*.jsonl"))
for m in RUN:
    shutil.copy(os.path.join("data", m + ".jsonl"), os.path.join(ds, "data"))

USER = os.environ["KAGGLE_USERNAME"]
json.dump({"title": f"trustread-{split}", "id": f"{USER}/trustread-{split}", "licenses": [{"name": "CC-BY-4.0"}]},
          open(os.path.join(ds, "dataset-metadata.json"), "w"))

CELLS = [
    ("markdown", f"# Patram 1.5: raw answers for the {split} set\n\nGPU T4 x2, Internet on, secret `HF_TOKEN` ticked. Results: `{split}_answers.jsonl` in the Output."),
    ("code", '''import os, socket, time
# The network is sometimes not up yet when the session starts, so wait for it instead of failing.
for attempt in range(40):
    try:
        for host in ("www.kaggle.com", "huggingface.co", "pypi.org"):
            socket.getaddrinfo(host, 443)
        break
    except OSError as e:
        print("no network yet:", e)
        time.sleep(15)
else:
    raise RuntimeError("No internet after 10 minutes. Is Internet switched on in Settings?")

from kaggle_secrets import UserSecretsClient
for attempt in range(5):
    try:
        os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
        break
    except Exception as e:
        print("could not read the secret:", e, "|", e.__cause__)
        time.sleep(15)
assert os.environ.get("HF_TOKEN"), "Tick HF_TOKEN under Add-ons > Secrets for this notebook."
os.environ["HF_HOME"] = "/tmp/hf"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
%pip install -q "transformers==4.57.6" accelerate einops'''),
    ("code", '''from huggingface_hub import auth_check
auth_check("bharatgenai/Patram1.5-7B")  # stop here, early, if the token has no access
import glob, shutil
found = glob.glob("/kaggle/input/**/run_patram.py", recursive=True)
assert found, "the trustread dataset is not attached (Add Input)"
ROOT = os.path.dirname(os.path.dirname(found[0]))
shutil.copytree(ROOT + "/code", "/tmp/code", dirs_exist_ok=True)
os.chdir("/tmp/code")
print(ROOT, os.listdir(ROOT))'''),
    ("code", f'''!python run_patram.py {" ".join("{ROOT}/data/" + m + ".jsonl" for m in RUN)} --images {{ROOT}}/data --out /kaggle/working/{split}_answers.jsonl --max-minutes 630'''),
    ("code", f'''!python evaluate.py --manifest {" ".join("{ROOT}/data/" + m + ".jsonl" for m in SCORE)} --answers /kaggle/working/{split}_answers.jsonl'''),
]
nb = {"cells": [], "nbformat": 4, "nbformat_minor": 5,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}}
for i, (t, s) in enumerate(CELLS):
    c = {"cell_type": t, "id": f"c{i}", "metadata": {}, "source": s.splitlines(keepends=True)}
    nb["cells"].append(c | ({"execution_count": None, "outputs": []} if t == "code" else {}))
json.dump(nb, open(os.path.join(nb_dir, f"trustread-{split}-run.ipynb"), "w", encoding="utf-8"), indent=1)
json.dump({"id": f"{USER}/trustread-{split}-run", "title": f"trustread-{split}-run", "code_file": f"trustread-{split}-run.ipynb",
           "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": True, "enable_internet": True,
           "dataset_sources": [f"{USER}/trustread-{split}"], "competition_sources": [], "kernel_sources": [], "model_sources": []},
          open(os.path.join(nb_dir, "kernel-metadata.json"), "w"), indent=1)
print("built", up)
