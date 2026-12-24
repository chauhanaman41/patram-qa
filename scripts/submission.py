"""Render the two-page local evidence report from completed measurements."""

import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

out = Path("artifacts/public/submission")
out.mkdir(parents=True, exist_ok=True)


def read(name):
    return json.loads((Path("var/runs") / name).read_text(encoding="utf-8-sig"))


scores = read("finqa/scores.json")
training = read("training-smoke/adapter/run.json")
ocr = read("ocr.json")["readings"]
runs = {
    key: read(key + ".json") for key in ["check-native-nf4", "check-local-nf4", "check-local-nf4-adapter"]
}
c = Canvas(str(out / "report.pdf"), pagesize=(595, 842))
c.setTitle("Patram 1.5 | Retrieval and local verification")
ink = "#182E45"
green = "#00695D"
gray = "#475D70"


def label(x, y, s, size=11, color=ink, bold=False):
    c.setFillColor(HexColor(color))
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.drawString(x, 842 - y, s)


def para(y, s):
    for i, line in enumerate(simpleSplit(s, "Helvetica", 11, 492)):
        label(50, y + i * 16, line, 11, gray)


def page(n, title, subtitle):
    label(50, 53, "PATRAM  1.5     /     MULTI-DOCUMENT QA", 10, green, True)
    label(510, 53, f"0{n} / 02", 10, green, True)
    label(50, 105, title, 24, ink, True)
    para(136, subtitle)
    c.setStrokeColor(HexColor("#CFDFDE"))
    c.line(50, 61, 545, 61)
    label(50, 801, "LOCAL VERIFICATION     /     DEVELOPMENT DATA AND CONTROLLED EXAMPLES", 9, gray)


def heading(y, s):
    label(50, y, s, 15, ink, True)


page(
    1,
    "Do headers improve row retrieval?",
    f"On FinQA development data, we pooled {scores['records']:,} supplied records from {scores['pages']} pages. We ran the same lexical search for all {scores['questions']} questions, changing how table rows were indexed.",
)
d = scores["header_vs_row"]
label(50, 220, f"+{100 * d['delta']:.2f} pp", 30, green, True)
label(233, 204, "Complete evidence in the first five results", 13, ink, True)
label(
    233, 225, f"95% paired interval   +{100 * d['ci_low']:.2f} to +{100 * d['ci_high']:.2f} points", 11, gray
)
for x, s in [(50, "Representation"), (316, "Complete"), (400, "Count"), (477, "Page hit")]:
    label(x, 278, s, 10, gray, True)
for i, (key, s) in enumerate(scores["scores"].items()):
    y = 314 + i * 39
    label(
        50,
        y,
        {
            "header_row": "Header + row",
            "row": "Bare row",
            "markdown": "Markdown",
            "html": "HTML",
            "json": "JSON",
        }[key],
        11,
        ink,
        key == "header_row",
    )
    c.setFillColor(HexColor(green if key == "header_row" else "#81ACBA"))
    c.rect(148, 842 - y - 1, 380 * s["complete_at_5"], 11, fill=1, stroke=0)
    label(316, y, f"{s['complete_at_5']:.2%}")
    label(400, y, str(s["complete"]))
    label(477, y, f"{s['page_at_5']:.2%}")
heading(519, "What the counts mean")
para(
    546,
    "Complete retrieval requires every annotated evidence record in the first five hits. A page hit only requires finding the source page. Attaching headers yielded 77 more complete results than bare rows. Markdown and JSON tied the header format on this metric.",
)
heading(633, "Limits of this comparison")
para(
    660,
    f"We resampled {d['families']} issuer groups together across variants ({d['resamples']:,} paired draws, seed {d['seed']}). The interval applies to header versus bare row. The experiment uses supplied text and tables. It does not measure PDF parsing, Patram generation or official FinQA answer accuracy.",
)
label(
    50,
    747,
    "Source   czyssrs/FinQA  /  dataset/dev.json     |     Reproduction   evaluation/run.py",
    10,
    green,
)
c.showPage()
page(
    2,
    "Can the local pipeline cite a value?",
    "A generated annual report places Punjab revenue on two different pages. Three questions test lookup, a Hinglish calculation and abstention for a state absent from the report.",
)
for i, (_key, run) in enumerate(runs.items()):
    y = 208 + i * 34
    label(
        50,
        y,
        ["Native text control", "Patram 1.5 with NF4 weights", "Patram NF4 after adapter reload"][i],
        13,
        ink,
        True,
    )
    label(440, y, f"{sum(r['passed'] for r in run)} / {len(run)} passed", 12, green, True)
heading(329, "What the system checked")
para(
    355,
    'The model-assisted path reads page images and checks numeric crops against the extracted table. The FY2025 lookup returned 58 INR crore. Subtracting 42 on PDF page 2 from 58 on page 3 gave 16 INR crore. The Gujarat request returned exactly "not found".',
)
para(
    429,
    "All three paths agreed on these examples. The native control also succeeded, so these cases cannot establish a model advantage. A separate chart reading omitted category detail. Exact chart interpretation remains unverified.",
)
heading(513, "Two small diagnostic runs")
counts = [sum(not r["missing"] for r in ocr if r["method"] == m) for m in ["text", "tesseract"]]
para(
    540,
    f"On the two table pages, native extraction retained the required tokens on {counts[0]}/2 pages and Tesseract on {counts[1]}/2. Token presence alone cannot verify row associations.",
)
para(
    596,
    f"The Q/V LoRA run used {training['examples']} synthetic examples and {training['steps']} optimizer steps. Peak allocated GPU memory was {training['peak_bytes'] / 2**30:.2f} GiB. Reloading the adapter exercised persistence. The run provides no evidence of a training gain and the adapter is excluded from default serving.",
)
heading(684, "Scope of the evidence")
para(
    711,
    "These local checks do not establish general multilingual performance, blind-test accuracy or BF16 parity. Independent annotation, calibration and larger held-out evaluations are required before promotion.",
)
c.save()
(out / "measurements.json").write_text(
    json.dumps(
        dict(
            retrieval=scores,
            training=training,
            checks={k: [r["passed"] for r in v] for k, v in runs.items()},
            ocr_pages=counts,
        ),
        indent=2,
    )
)
