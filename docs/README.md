# WeFiles documentation

Deployment: https://we-files.onrender.com/
Repository: https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1

All submission documents and guides are directly in this folder.

## Final reports

| Document | File | Snapshot |
| --- | --- | --- |
| Software Design Document | [SDD PDF](WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf) | December 8, 2026; revision 1.1, contact email/Admin-managed passwords, schema and cover links; Released on main; owner confirms Render deployment |
| PD2 Implementation / Completion Report | [PDF](WeFiles-Jumao-as-JohnNimuel-G1-PD2.pdf), [Word copy](WeFiles-Jumao-as-JohnNimuel-G1-PD2.docx) | Supplied November 18, 2026 draft transferred into the completion-report template; missing evidence remains pending |
| PD3 Hardening Report | [PDF](WeFiles-Jumao-as-JohnNimuel-G1-PD3.pdf), [Word copy](WeFiles-Jumao-as-JohnNimuel-G1-PD3.docx) | December 1, 2026; nine sections and four genuine screenshots |
| Project Progress Report | [Progress PDF](WeFiles-Jumao-as-JohnNimuel-G1_Progress.pdf) | Submitted standard/core feature implementation report |

Reports retain their assessment dates, PR references and test snapshots.
The PD2 report preserves the supplied draft's Partial/Open statuses and pending
screenshots, test accounts and submission date. Its identity fields and repository
URLs use the owner's confirmed details; its declaration remains unsigned.
The PD3 report's 182-test snapshot does not replace the later test evidence
or the owner's December 8 hosted confirmations in [verification](VERIFICATION.md).
Paths quoted inside historical PD3 records describe their original capture
location; the source log and screenshots are now under `scripts/report_assets/pd3/`.

## Essential guides

- [Local setup and environment](SETUP.md), with OS-specific commands in the [project README](../README.md#local-setup-windows-linux-or-macos).
- [Render and Supabase deployment](RENDER_DEPLOYMENT.md).
- [Git branches and release workflow](GITHUB_WORKFLOW.md).
- [Requirements, tests and hosted verification](VERIFICATION.md).
- [Report generation and template provenance](REPORT_GENERATION.md).

## Supporting evidence

- [Complete 263-test Django output](django-test-results.txt): latest local run, including Admin password/contact-email regressions.
- [Theme/navigation JavaScript output](javascript-test-results.txt).
- [Account/compact avatar browser results](browser-verification.json): retained avatar journeys plus new Admin/contact-email layout checks, no reported JS errors.

Duplicate placeholder reports and superseded implementation notes remain in Git
history. The requested PD2 draft is retained in the supplied completion template.
Templates, fonts, screenshot originals and generation data are script inputs
under `scripts/report_assets/` rather than submission documents.
