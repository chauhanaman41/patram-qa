from pathlib import Path
from playwright.sync_api import sync_playwright
import pymupdf as pdf
import json
s=json.loads(Path('results/corpus.json').read_text())
assert s['questions']==883 and s['pages']==299 and round(s['page_support'][0]*100,2)==44.73
html="""<!doctype html><meta charset=utf-8><style>
@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;color:#14373a;font:11pt/1.46 Arial}
section{padding:17mm 19mm;break-after:page}section:last-child{break-after:auto}
header{font-weight:bold;color:#087768;border-bottom:2px solid;padding-bottom:9px;letter-spacing:2px}
h1{font:30pt/1.06 Georgia;margin:23px 0}h2{font:18pt Georgia;margin-bottom:8px}
strong{color:#08675e}aside{background:#e4f3ec;padding:14px 17px;margin:16px 0}
table{border-collapse:collapse;width:100%;font-size:10.5pt}td,th{text-align:right;padding:8px;border-bottom:1px solid #abc}td:first-child,th:first-child{text-align:left}
footer{font-size:9pt;margin-top:18px;color:#456}a{color:#075e57}p{margin:9px 0}
</style><section><header>FOLIO &nbsp; / &nbsp; DOCUMENT EVIDENCE &nbsp; · &nbsp; 01</header>
<h1>Keep the column names.<br>Then check the rest of the page.</h1>
<p>A reviewer asks for Punjab’s revenue in 2025. The right state in the wrong year, or an order count in the right year, can look convincing. To check an answer, the reviewer needs the value, its column heading, its units and the page that qualifies it.</p>
<aside><strong>Across 224 financial reports, complete evidence retrieval rose from 31.8% to 44.7%.</strong> Repeating column headers and rewarding supporting records on the same page found all annotated evidence for 114 additional questions out of 883.</aside>
<h2>Search across documents</h2>
<p>We pooled 299 distinct pages from the FinQA development split into 9,177 prose and table records. We searched with the original questions, without supplying the target page. A hit requires all annotated evidence IDs in the first five records. The second metric asks if any result came from the annotated page.</p>
<table><tr><th>BM25 ranking</th><th>All evidence</th><th>Page hit</th></tr>
<tr><td>Bare rows</td><td>31.82%</td><td>81.77%</td></tr>
<tr><td>Repeat column names</td><td>41.68%</td><td>83.13%</td></tr>
<tr><td>Add same-page support</td><td><strong>44.73%</strong></td><td>80.52%</td></tr></table>
<p>Among the first 100 candidates, each record receives a bonus equal to one third of its page’s top three scores summed, with missing scores set to zero. Header expansion gained 9.85 percentage points (95% interval 7.56–12.24). The bonus added 3.06 points (1.35–4.65). Intervals use 5,000 paired resamples by issuer.</p>
<h2>The trade-off</h2>
<p>Page support lost 2.60 points on page hits. It concentrates useful records once the right page ranks well, but can crowd out another page. Keep the header-only search for page discovery and test page diversity before using the bonus for cross-report comparisons.</p>
<footer>Source · <a href="https://github.com/czyssrs/FinQA">Chen et al., FinQA, EMNLP 2021</a>. Custom retrieval diagnostic on supplied text and tables. Many questions assume a known report. The pooled task can therefore be ambiguous. This is a development result, not an official answer score.</footer>
</section><section><header>FOLIO &nbsp; / &nbsp; INSPECTING THE ANSWER &nbsp; · &nbsp; 02</header>
<h1>What survives extraction?</h1>
<h2>Format and chunking</h2>
<p>When given the correct FinQA page, plain rows and pipe-delimited rows recovered all evidence in five results for 49.38% of questions. Adding headers brought plain text, Markdown and JSON pairs to 60.25%. HTML with headers reached 52.10%. The tokenizer ignores punctuation but indexes HTML tag names. These results favor retaining field names and testing the actual tokenizer.</p>
<p>Fixed 64-word windows reached 83.92%, but touched 16.74 records on average and received credit for partially included records. They consume a different evidence budget. A matched-token comparison is still needed.</p>
<h2>A page you can inspect</h2>
<p>The offline prototype reads six synthetic PDF pages with PyMuPDF. It binds 18 labeled measurements to state, year, metric, units, exclusions and a bounding box. Each citation opens the original image and distinguishes PDF position from printed folio.</p>
<aside>All 18 full pages contained the relevant detail and context. Tight row crops alone retained the complete set in 0 of 18 cases. Pairing each crop with its parent restored 18 of 18. This checks text availability on born-digital pages. It cannot establish visual recognition accuracy.</aside>
<p>Browser checks passed ten supported queries and eight missing or unsupported requests. A small glossary handles selected Indian-language and mixed-script questions. The interface displays exact source values, switches views and returns “not found” with no citation when a required filter fails.</p>
<h2>What remains unverified</h2>
<p>The gated Patram 1.5 model has not been run or fine-tuned. The next experiment compares the native reader, frozen Patram and a LoRA adapter on identical held-out pages. Measure correct values with valid citations, false answers on missing facts, and missed answers by language. Evaluate scans and chart labels separately.</p>
<footer>Reproduction · benchmark.py, corpus.py, audit.py and verify.py. See docs/EVALUATION.md for controls and limitations. <a href="https://huggingface.co/bharatgenai/Patram1.5-7B">BharatGen Patram 1.5 model card</a>.</footer></section>"""
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',headless=True)
    p=b.new_page()
    p.set_content(html)
    p.pdf(path='report.pdf',print_background=True,prefer_css_page_size=True)
    b.close()
with pdf.open('report.pdf') as doc:
    assert len(doc)==2,len(doc)
    for p in doc:
        print(len(p.get_text()),max(w[3] for w in p.get_text('words')))
