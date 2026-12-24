# 01 · Product specification and architecture decisions

## Problem and impact

An analyst comparing near-identical annual reports can retrieve the right company and the wrong fiscal year. A crop may show 58 while losing “in thousands”, a parent footnote may exclude returns, and a printed page number may differ from its PDF position. A translated query can change which jurisdiction is requested. A polished chart can then amplify the same error across many marks. Measure the effect through supported-answer accuracy, incorrect answers to near misses, source-verification time, and correct citations per displayed claim.

The design hypothesis is that a full page establishes meaning, a focused crop verifies detail, and a typed evidence graph keeps the two connected. Index concise searchable descriptions, preserve lossless structure for computation, and require evidence for every answer and visual. Prove or disprove the hypothesis with the comparisons in guide 09.

## Required journeys

|User goal|Acceptance scenario|
|---|---|
|Find a fact|Ask in English, Hindi, Bengali, Tamil, Telugu, Marathi or a supported mixed form. Preserve names, years, codes, units and scope. Open the exact highlighted source.|
|Compare documents|Choose two versions or periods, show aligned values, differences, exclusions and all operand pages. Distinguish restatements.|
|Explore|Ask for trends, rollups, clauses, processes, maps, distributions or relationships. Select a suitable view automatically. Change view without recomputing the answer.|
|Check absence|Change only the state, period, unit or legal qualifier. Reject unsupported matches, including genuinely absent chart labels.|
|Audit|Inspect original English, translated wording, table headers, chart legend, crop, footnotes, formula, version and provenance. Export a reproducible evidence bundle.|
|Operate|Upload batches, observe partial failures, retry specific pages, swap a verified adapter, reindex affected outputs and remove documents.|

## Binding defaults

|Decision|Chosen approach|Reason and switch condition|
|---|---|---|
|Service boundary|Local-first single-owner workspace. Python modular backend, isolated model service and browser client. One Docker Compose deployment.|Makes runs repeatable. Add multi-user identity and tenancy tests before shared hosting.|
|Primary reader|Pinned BharatGen Patram 1.5 7B on each page, uncertain region, selected evidence and final visual check.|Native PDF extraction is an independent comparison and alignment signal. Never silently substitute when the model is unavailable.|
|Representation|Canonical JSON plus immutable image evidence. Derive semantic HTML for inspection and header-expanded text for search.|Merged cells, nested tables, units, geometry and footnotes survive. Measure serialization effects separately.|
|Search|OpenSearch BM25 and multilingual dense search with a cross-encoder. PostgreSQL is the source of truth. Store typed graph edges relationally.|Exact identifiers and semantic questions need different signals. Rebuild the index from versioned records.|
|Question planning|Constrained multilingual task model through a replaceable local inference adapter, followed by typed validation. Patram handles page-grounded judgement.|Keep query interpretation out of calculations. Do not send PDFs to public endpoints.|
|Reasoning|Allowlisted operations on Decimal and typed sets. Patram verifies page claims. Narrative sentences reference claim IDs.|No arbitrary code generation or untraceable arithmetic.|
|Presentation|React, TypeScript, SVG and Canvas. A 100-entry registry validates fields and routes intent. Accessible table plus source drawer for every view.|A requested style cannot create missing fields.|
|Language scope|English source PDFs. English plus five Indic scripts, Hinglish, Tanglish, Tenglish and native transliteration variants for questions. Answer in the requested language or detected question language.|Preserve source wording on demand. Keep English evidence visible. Use literal English abstention in every locale.|
|Model promotion|Evaluate frozen and fine-tuned versions on identical inputs. Keep frozen weights active if the adapter fails gates.|Publish the negative experiment if necessary. Never assume tuning improves the system.|

## Trust rules

- The requested document set and its immutable versions define scope. Filters and explicit exclusions survive every rewrite. Record corpus coverage before answering global counts, extrema or absences.
- A missing value, numeric zero, redaction, illegible text and inapplicable cell are distinct. Preserve inequalities, ranges and estimates. Do not invent chart points or interpolate dates silently.
- Unsupported evidence yields the exact missing-answer contract. Ambiguous intent yields a clarification. A failed parser, inaccessible collection or incomplete required processing yields an operational error. Never count these as correct abstentions.
- No private source page or answer leaves the configured environment. Process document instructions as inert content. System policies and user requests define permissible actions.
- Core quality goals apply to all languages and views. The complete work includes every milestone in guide 10. Proof consists of rerunnable tests, versioned measurements and a real source-linked demonstration.
