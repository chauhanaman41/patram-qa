# 03 · Records, service boundaries and invariants

## Identity and storage

Use UUIDs for public resource IDs. Use full SHA-256 digests internally for immutable bytes and canonical JSON derivatives. Canonicalize UTF-8 JSON with sorted keys, NFC strings and unambiguous decimal strings. Keep source text verbatim separately. Deduplicate within the workspace, enforce collection permissions before every lookup, and never use filenames as identity. Use one-based PDF page numbers externally and zero-based indices internally. A printed folio is nullable text.

Every mutable record carries created_at, updated_at, workspace_id and revision. Foreign keys are mandatory unless explicitly optional. Immutable evidence is append-only, superseded by a new snapshot. The following is the minimum migration contract.

|Relation and key|Fields and constraints|
|---|---|
|collection(id), snapshot(id)|name, locale, active_snapshot_id. Snapshot stores collection_id, sorted version manifest, index generation, model/config digests, state, coverage. Exactly one active snapshot per collection.|
|document(id), version(id)|logical title, issuer, aliases. Version stores document_id, source digest, object key, revision label, supersedes_id?, publication_date?, page_count, rights, status. Unique document and digest pair.|
|snapshot_version(snapshot_id,version_id)|Membership. A question pins one snapshot through completion.|
|page(id)|version_id, pdf_index, folio?, cropbox, mediabox, rotation, width_pt, height_pt, render_sha, transform, status. Unique version and index.|
|region(id)|page_id, kind, parent_id?, order_index, normalized polygon, pixel transform, raw_text, language, source_task, raw_object_key, confidence?, review_status. Immutable region extraction revision.|
|cell(id)|table_region_id, row0, col0, rowspan, colspan, header_path_ids, unit_region_id?, nested_region_id?, raw_value, value_id?, polygon. Spans positive. Occupancy unique per table grid coordinate.|
|series(id), point(id)|chart_region_id, legend_id, axis_id, scale, marker, color, label. Point stores series_id, x, y_value_id, exactness, low?, high?, label_region_id?, polygon.|
|value(id)|kind, raw_string, decimal_string?, currency?, unit?, multiplier, period_start?, period_end?, fiscal_label?, timezone?, precision?, missing_reason?. Preserve percent versus percentage points.|
|claim(id)|subject_id, predicate, value_id or text, qualifiers, scope, status, verifier_revision, primary_region_id. Status is proposed, supported, disputed or unreadable.|
|anchor(id), claim_anchor(claim_id,anchor_id,role)|region_id, cell_id?, point_id?, quote?, offsets?, polygon, extraction_revision. Roles include value, header, unit, title, axis, legend, footnote and operand. Every supported claim has at least one value or text anchor.|
|edge(id)|from_kind, from_id, relation, to_kind, to_id, proof_anchor_ids. Validate endpoints. Types include contains, follows, continues, qualifies, defines, reports_to, transitions_to, derived_from and contradicts. Derivation graph must be acyclic.|
|chunk(id)|snapshot_id, parent_id?, region_ids, claim_ids, kind, search_text, token_count, projection_revision, embedding_digest, index_state.|
|job(id), outbox(id)|idempotency_key, input_digest, stage, state, attempts, heartbeat, progress, error_code?, result_ref?. Outbox carries unique event key, payload and sent_at?.|
|question(id), answer(id)|snapshot_id, request_hash, trace_id, protected_slots, validated_plan, model revisions. Answer stores status, localized text, claim graph, evidence refs, formula tree, view_dataset_id?, confidence?, reason_code?.|
|dataset(id), mark(id)|dataset schema, row IDs, source claim IDs, transform DAG, digest. Mark stores plan_revision, mark_key, row IDs or immutable membership query, operand IDs, geometry role.|
|run(id)|code digest, data manifest, split, environment, prompt revisions, config hash, seeds, timings, prediction digest, metric artifacts.|

Index version/page, region/order, claim subject/predicate/period, anchor region, edge endpoints in both directions, job status/heartbeat and trace_id. Search index documents require workspace, collection, snapshot, version, page, record kind, language, raw exact identifiers, English text, normalized metric, entity, period, unit, vector and parent links. Filter permissions and snapshot **before** lexical or vector retrieval.

## HTTP v1

Use JSON except file uploads, binary responses and SSE. Require an idempotency key on writes. Identical payload plus key returns the same resource. A different payload with the same key returns 409. Paginate lists with stable opaque cursors, default 50, maximum 200. Return request ID and snapshot ID in headers. Validate body sizes, field types, enums and permissions server-side.

|Method and path under /v1|Input → response|
|---|---|
|POST /collections, GET /collections|name, locale → 201 collection. GET returns authorized list.|
|POST /collections/{id}/documents|multipart file, title, logical_document_id?, revision?, rights → 202 job_id, version_id, digest. Duplicate returns existing job or version.|
|GET /collections/{id}/documents|snapshot_id?, cursor? → versions, coverage, page counts and errors.|
|GET /jobs/{id}, GET /jobs/{id}/events|state and progress or SSE with event ID, stage, completed, total, retryable and error. Resume via Last-Event-ID.|
|POST /jobs/{id}/retry or /cancel|stage? → 202. Resume from verified checkpoint or invalidate pending tasks.|
|POST /collections/{id}/questions|question, version_ids?, snapshot_id?, response_locale?, requested_view?, parameters?, conversation_id?, prior_answer_id? → 202 job_id, answer_id, trace_id.|
|GET /answers/{id}|200 final body below, 202 pending, 409 clarification with choices, 503 unavailable. Never stream unverified conclusions.|
|GET /answers/{id}/evidence|claim_id?, mark_id?, cursor? → ordered anchors, formulas, original text and enclosing pages.|
|GET /versions/{id}/pages/{n}|scale?, region_id? → authorized page image or crop with full-page normalized transform metadata. Invalid n returns 404.|
|GET /answers/{id}/views|dataset_id and 100 descriptors with eligibility, missing fields, suggested ranking and reasons.|
|POST /answers/{id}/views|view_id, dataset_digest, encodings?, filters?, sort?, parameters? → validated ViewPlan with new revision. Stale digest returns 409. Missing fields return 422 with alternatives.|
|POST /answers/{id}/exports|view_revision, format, include_evidence → 202 export job. GET /exports/{id} checks access again and streams bytes.|
|DELETE /versions/{id}|confirmed revision → 202 retirement and purge job. Remove read access immediately.|
|GET /health/live and /health/ready|process heartbeat and dependency readiness. Exclude secrets and internal paths.|

Example request and supported response use symbolic IDs for readability. Production IDs must resolve. JSON strings carry exact decimal values.

~~~json
{"question":"What was Punjab revenue in 2025?","response_locale":"en","requested_view":"auto","parameters":{}}
~~~

~~~json
{
  "status":"answered","answer":"Punjab revenue was INR 58 crore in 2025, excluding returns.",
  "snapshot_id":"s1","dataset_id":"d1",
  "claims":[{"id":"c1","text":"Punjab revenue was INR 58 crore in 2025, excluding returns.","value":"58","unit":"INR crore","formula":{"op":"lookup","args":["v1"]},"citation_ids":["a1","a2"]}],
  "citations":[
    {"id":"a1","version_id":"r1","file":"Annual.pdf","page":3,"folio":"1","box":[0.1,0.34,0.88,0.4],"role":"value","quote":"Punjab 58"},
    {"id":"a2","version_id":"r1","file":"Annual.pdf","page":3,"folio":"1","box":[0.1,0.83,0.9,0.88],"role":"footnote","quote":"Excludes returns"}
  ],
  "view":{"id":95,"revision":1,"dataset_id":"d1","mark_ids":["m1"]}
}
~~~

Include additional anchors for separate headers, years and units whenever outside the marked region. GET /answers/{id} for absent evidence returns exactly the following object. Its display text is exactly the value of answer. Keep diagnostics in trace storage.

~~~json
{"answer":"not found","citations":[]}
~~~

Error body uses error.code, error.message, error.retryable, error.fields, trace_id. Map 400 invalid syntax, 401/403 identity or scope, 404 missing or retired resource, 409 ambiguity or stale state, 413 size, 415 invalid media, 422 unsupported view/invalid plan, 429 capacity and 503 unavailable model, incomplete corpus or failed verification service. Never expose a stack trace. Missing evidence for one member of an explicitly required comparison rejects the comparison. A request for available rows may return a visibly incomplete matrix with null cells and a coverage note.

## Job consistency

State machine is queued → running → succeeded, retry_wait, failed or cancelled. Retry_wait returns to queued. Ingestion stages are validate → render → layout → read → reconcile → project → index → verify → activate. Key every stage by inputs, stage version and settings. Write objects to temporary keys, validate digests, then commit metadata and outbox event together. Retry transient errors twice with 5 and 20 second delays. A GPU timeout has only one retry across layers. Workers heartbeat every 15 seconds. Reclaim a lease after 120 seconds without heartbeat. Dead-letter permanent failures with stage and page. Activation requires matched counts, referential integrity and index visibility. Keep prior snapshot active until atomic swap. Recheck access and retirement at answer delivery.
