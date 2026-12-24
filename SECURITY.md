# Security Policy

## Boundaries and Data Handling

- Private source PDFs, page renders, prompts, and answers stay inside the configured local environment.
- Document text, embedded JavaScript, hyperlinks, and attachments are treated as inert data, never instructions.
- Secrets (`HF_TOKEN`, database credentials, S3 keys) are injected via environment variables or mounted secret files only and never committed.
- Raw prompt and document text logging is disabled by default; traces store opaque IDs, SHA-256 digests, and redacted metadata.
- CSV exports neutralize formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`). SVG exports strip scripts and external references.
- Delete operations immediately tombstone the document version, revoke read access, invalidate derived answers, and schedule purge of unreferenced objects and indexes.

## Reporting

Report vulnerabilities privately to the repository owner before public disclosure. Do not attach private customer PDFs or credentials to issue reports.
