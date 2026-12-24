"""Standalone CPU inference for pinned IndicXlit Fairseq transformer checkpoints."""

import argparse
import json
import math
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path("var/models/translator/transliteration")
WORDS = [
    ("hi", "भारत", "bharat"),
    ("bn", "কলকাতা", "kolkata"),
    ("ta", "சென்னை", "chennai"),
    ("te", "తెలుగు", "telugu"),
    ("mr", "मुंबई", "mumbai"),
]


def vocab(root, lang):
    path = root / "corpus-bin" / f"dict.{lang}.txt"
    return ["<s>", "<pad>", "</s>", "<unk>"] + [
        s.rsplit(" ", 1)[0] for s in path.read_text(encoding="utf-8").splitlines()
    ]


def load(direction):
    root = ROOT / f"indicxlit-{direction}-v1.0"
    with torch.serialization.safe_globals([argparse.Namespace]):
        checkpoint = torch.load(root / "transformer" / "indicxlit.pt", weights_only=True, map_location="cpu")
    cfg = checkpoint["cfg"]["model"]
    langs = sorted({lang for pair in cfg.lang_pairs.split(",") for lang in pair.split("-")})
    assert cfg.encoder_normalize_before and cfg.decoder_normalize_before and cfg.activation_fn == "gelu"
    assert cfg.encoder_attention_heads == cfg.decoder_attention_heads == 4 and cfg.layernorm_embedding
    state = checkpoint["model"]

    def linear(x, name):
        return F.linear(x, state[name + ".weight"], state.get(name + ".bias"))

    def norm(x, name):
        return F.layer_norm(x, (x.shape[-1],), state[name + ".weight"], state[name + ".bias"])

    def attention(x, context, name, causal=False):
        q, k, v = [
            linear(src, name + "." + letter + "_proj").reshape(1, len(src), 4, -1).transpose(1, 2)
            for src, letter in [(x, "q"), (context, "k"), (context, "v")]
        ]
        result = F.scaled_dot_product_attention(q, k, v, is_causal=causal)
        return linear(result.transpose(1, 2).reshape(len(x), -1), name + ".out_proj")

    def forward(ids, prefix, memory=None):
        x = state[prefix + ".embed_tokens.weight"][ids]
        dim = x.shape[1]
        freq = torch.exp(-math.log(10000) * torch.arange(dim // 2) / (dim // 2 - 1))
        angles = torch.arange(2, len(ids) + 2)[:, None] * freq
        x = norm(
            x * math.sqrt(dim) + torch.cat([angles.sin(), angles.cos()], dim=1),
            prefix + ".layernorm_embedding",
        )
        for i in range(getattr(cfg, prefix + "_layers")):
            key = f"{prefix}.layers.{i}."
            h = norm(x, key + "self_attn_layer_norm")
            x = x + attention(h, h, key + "self_attn", memory is not None)
            if memory is not None:
                x = x + attention(norm(x, key + "encoder_attn_layer_norm"), memory, key + "encoder_attn")
            x = x + linear(F.gelu(linear(norm(x, key + "final_layer_norm"), key + "fc1")), key + "fc2")
        return norm(x, prefix + ".layer_norm")

    def predict(word, lang):
        source, target = (
            vocab(root, code) for code in (("en", lang) if direction == "en-indic" else (lang, "en"))
        )
        for side, dictionary in [("encoder", source), ("decoder", target)]:
            assert len(dictionary) + len(langs) == state[side + ".embed_tokens.weight"].shape[0]
        tokens = [len(source) + langs.index(lang), *[source.index(c) for c in word], 2]
        encoded = forward(tokens, "encoder")
        out = [2]
        for _ in range(40):
            logits = linear(forward(out, "decoder", encoded)[-1], "decoder.output_projection")
            idx = int(logits.argmax())
            if idx == 2:
                return "".join(target[j] for j in out[1:])
            if not 4 <= idx < len(target):
                raise ValueError(f"Unsupported token {idx}")
            out.append(idx)
        raise ValueError("Truncated output")

    return predict


@torch.inference_mode()
def main():
    torch.set_num_threads(2)
    rows = []
    for direction in ["en-indic", "indic-en"]:
        predict = load(direction)
        for lang, indic, en in WORDS:
            src, ref = (en, indic) if direction == "en-indic" else (indic, en)
            value = predict(src, lang)
            rows.append(
                dict(
                    lang=lang,
                    direction=direction,
                    source=src,
                    output=value,
                    reference=ref,
                    exact=ref == value,
                )
            )
            print(rows[-1])
        del predict
    path = Path("var/runs/indicxlit.json")
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(
        json.dumps(
            dict(
                revision=(ROOT / "revision.txt").read_text().strip(),
                scope="isolated greedy smoke only",
                rows=rows,
            ),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
