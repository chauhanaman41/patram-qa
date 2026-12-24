# Reproduce and resume

Run from D:\Patram. Chrome is used headlessly for browser tests, video and PDF printing. Local dependencies already reside in .deps. In a new environment use Python 3.14 and install requirements.txt plus Pillow. The local machine has an RTX 4050 with 6 GiB VRAM. Use a separate adequately provisioned CUDA machine for full BF16 model work. Do not start a paid job without approval.

~~~powershell
$env:PYTHONPATH = '.deps'
python build.py
python audit.py
python verify.py --record
python benchmark.py
python corpus.py
python report.py
python search.py "Revenue 2025" data/Annual-2024.pdf data/Annual-2025.pdf
~~~

For a clean setup use `python -m venv .venv`, then `.\.venv\Scripts\python -m pip install -r requirements.txt` and use that interpreter without PYTHONPATH. build.py overwrites only the three named synthetic PDFs, facts.json and demo.html. Edit template.html and views.js, then rebuild. Never put personal reports at the fixture paths. The search command accepts multiple local file paths and emits candidates, including weak matches. Only --patram asks for an answer. The demo uses exact structured filtering, independent of the CLI.

The benchmark downloads FinQA dev.json on first use. If a network proxy blocks the fetch, put the [original file](https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/dev.json) in private/dev.json. Match SHA-256 a847fb7e0d61a3125a1e2909852df6b89f1ee64d2c5ff1bf689e332214deee51. Run benchmark before corpus. The latter checks consistency of repeated pages. Expect 883 questions, 299 unique pages and 9,177 records. Audit expects 18 facts. Browser tests require 18 query checks and 100 view routes. The video is silent and captioned.

## Patram 1.5 path • not yet executed

The account holder must accept the [gated weights terms](https://huggingface.co/bharatgenai/Patram1.5-7B) and sign in on the training host. Never put a token in source or logs. Use a clean Python 3.11 environment, a compatible CUDA build of PyTorch and a BF16 GPU. Start with 48 GB or more as a planning estimate. Record actual peak allocation. Do not mix the local .deps directory with training packages.

~~~bash
python3.11 -m venv .venv-model
source .venv-model/bin/activate
unset PYTHONPATH
pip install torch==2.10.0 torchvision==0.25.0 transformers==4.57.6 accelerate einops pillow huggingface_hub peft pymupdf
hf auth login
hf download bharatgenai/Patram1.5-7B --revision 02bef1fe7f87ee19288aacca852a7314567e3d96 --include "*.py" "*.jinja" "*.json"
~~~

Review custom code before trust_remote_code. Compare patram.py encode, generation decoding, and image placeholders to the downloaded examples/inference_hf.py and hf_examples.py. Run the official example first. Check that one input image reaches the visual encoder and decoded IDs exclude the prompt. If the interface differs, change encode and decoding in both call sites before proceeding. Reject malformed JSON and never silently switch to native results.

~~~bash
python patram.py prepare
python patram.py parse data/Annual-2023.pdf --mode page --out private/smoke.json
python audit.py private/smoke.json
for m in page crop paired; do
  python patram.py parse data/Annual-*.pdf --mode "$m" --out "private/base-$m.json"
done
python audit.py private/base-*.json
python patram.py train
python patram.py parse data/Annual-*.pdf --adapter private/adapter --mode paired --out private/tuned.json
python audit.py private/tuned.json
python build.py private/tuned.json
python search.py "What is Punjab revenue in 2025?" data/Annual-*.pdf --patram
~~~

The one-report smoke run has six possible hits against the full 18-fact reference. build.py with an argument writes private/report.html. Inspect all highlighted boxes and compare to pixels before trusting values. The generated HTML embeds entire source pages. Keep it private. The verifier performs a substring check and can still select a wrong row. The crop mode uses overlapping full-width strips. Paired mode only revisits detected facts, so whole-page omissions remain possible.

prepare creates 96 synthetic images with 20 empty targets in private/train. They use different metrics, years and entities from the demo but similar layouts. Training is one epoch, LoRA rank 8 on language Q/V, 24 optimizer steps. Check module selection, token masks and trainable counts before a full run. Inspect custom position IDs and image masks after target concatenation. Require finite gradients, changing adapter parameters and a successful reload. Stop if visual parameters are trainable or if any prompt token contributes to the loss. Save pip freeze, revision, GPU, seed, logs and adapter checksums privately. A completed run alone is insufficient for model promotion.
