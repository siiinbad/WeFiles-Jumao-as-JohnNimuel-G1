# Report generation

Final reports are directly in docs/. Templates, fonts, screenshots and source
data are build inputs under scripts/report_assets/.

Install optional tools, which are not needed by the running application:

```text
python -m pip install -r requirements-docs.txt
```

Builders do not load .env, query a database, access GitHub or contact the app.

## Software Design Document

```text
python scripts/generate_sdd.py
```

Output: docs/WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf.
Inputs: scripts/report_assets/sdd/, including sdd-data.json.

The original user-supplied template is **Jumao-as-John_Nimuel-SDD 1.pdf**,
version 0.1, October 7, 2026. Source SHA-256:
`e132a3ba350b24d5ddd1cd90f78e68432553dcf35c52cd867daabbe35d09ce41`.
The Downloads original was not changed.

The updated PDF retains the university cover/banner, Play fonts, blue headings,
sections 1.0-4.4, revision table, automatic contents, five-column features,
four-column rules/dictionary, bordered tables, crow's foot diagrams and checklist.
Its proposed-system heading is retained from the template; the text explicitly
describes the implemented system. Cover numbering is omitted.

Revision 1.1 covers 15 features, 23 rules and 76 actual fields in 11 tables.
The Admin-managed account workflow is implemented/tested locally and awaiting
the owner's release; the cover, revision history and baseline distinguish it
from the existing deployed app.
Session-user binding is a payload association, not a ForeignKey. Check the fixed
application baseline and evidence dates before editing.

The SDD retains its 242-test baseline log as
scripts/report_assets/sdd/django-test-results-20261207.txt. The current account-update
263-test output is docs/django-test-results.txt; these are distinct snapshots.

The banner comes from the original cover. Full Play fonts are from Google's
official repository:
[regular](https://github.com/google/fonts/blob/main/ofl/play/Play-Regular.ttf),
[bold](https://github.com/google/fonts/blob/main/ofl/play/Play-Bold.ttf).
Their SIL Open Font License is retained in scripts/report_assets/sdd/OFL.txt.
Full fonts cover characters missing from the original PDF's font subsets.

## PD3 Hardening Report

The retained PDF/Word copy is the December 1 submission. Moving it does not
update its assessment date, statuses, test count or PR references.

```text
python scripts/generate_pd3_report.py
```

Default outputs: the named PD3 PDF and DOCX directly in docs/.
PDF export needs LibreOffice. Options:

- `--soffice /path/to/soffice` selects the exporter.
- `--docx-only` produces Word only.
- `--output-dir /tmp/pd3-check` checks generation without replacing submitted files.

Inputs under scripts/report_assets/pd3/ include the nine-section DOCX template,
report data, complete 182-test log, recorded GitHub/public checks and screenshot
originals/capture hashes. The builder verifies hashes and preserves all sections.

Screenshots show upload validation, blocked Member/Admin access, the deployed
404 and a browser view of actual 182-test stdout. The last is not a terminal
screenshot. Historical source paths in report/capture text identify their
pre-cleanup locations; originals are retained under report_assets/pd3/.

## Before replacing a report

Check evidence, dates, identity, PR links and current implementation. Generate
into a temporary directory where supported. Render and inspect every page,
cover links, numbering, table continuations, diagrams and screenshots.
Do not invent results or replace historical evidence with unverified claims.

The progress PDF remains as submitted. Obsolete PD2 drafts, their generator,
duplicate reports and superseded notes remain available in Git history.
