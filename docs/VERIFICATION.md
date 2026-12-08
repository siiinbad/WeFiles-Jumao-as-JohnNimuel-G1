# Requirements and verification

Reviewed December 8, 2026. The recorded deployment baseline is main at `d71aad1`
(PR #43), whose application tree matches develop at `b3c4ff2`. Later local work
adds the three-item dashboard limit and verification-email fixes described below;
those work branches still need owner-operated PRs and deployment.

## Standard and core features

Registration, verification/resend, username/email login, confirmed POST logout,
password recovery/change, role dashboards and own-profile editing are implemented.
Public registrations are inactive Pending Members until Admin approval and email
verification. Workspace roles are separate from Django maintenance privileges.

The vault supports required-folder uploads, metadata edits/moves, authorized
preview/download, confirmed deletion, private/shared folders, search/filters,
sorting, saved files and CSV inventory. Shared access permits reading and
contributing uploads; editing/deleting remains uploader/owner or Admin controlled.
Existing content stays private.

One persistent group conversation uses polling, history and a floating desktop
window. Admins manage accounts, activity and upload/quota limits. Notifications
are recipient-scoped. Responsive navigation, themes and the compact portrait
chooser are implemented.

The [SDD](WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf) maps all 15 features and
22 business rules, actual schema/FK policies, limits and future work.

## Hardening evidence

| Requirement | Implementation and regression coverage |
| --- | --- |
| Server validation/business rules | Forms, models and services enforce names, lengths, positive bounded uploads, required folders, hierarchy/uniqueness, quota and chat limits. |
| Feedback and safe errors | Field/action messages, success redirects and custom 400/403/404/429/500 pages; invalid/inaccessible IDs fail safely. |
| Login, roles and object access | View guards, scoped selectors and fresh service checks deny unapproved, unverified, revoked and cross-owner access. |
| CSRF and HTTP methods | POST forms use tokens; GET does not mutate records. Delete/logout require confirmation; unsupported methods are blocked. |
| ORM, escaping and secrets | ORM queries and escaped user metadata/chat. Ignored .env and hosting variables supply credentials; DJANGO_DEBUG controls production settings. |
| Constraints/FKs | Unique/nonempty storage keys, identity/choice checks, required file folder, protected chat senders/folder parents and nullable audit actors. |
| Atomic saves/concurrency | Related SQL metadata/audit/cleanup uses transactions and locks. Quota, stale-form and rollback tests pass. |
| Storage failures | Compensating upload cleanup and durable deletion retries; S3 remains outside the SQL transaction. |
| Duplicate actions/queries | Standard POST redirects, chat submission UUIDs and policy versions; scoped selectors and pagination bound access/query cost. |

Tests include valid/invalid input, login required, blocked access to another
user's record, CSRF, role checks, constraints, storage failures, concurrency and
all four standard account features.

## Automated results

- **252 Django tests passed, no skips**, in 12.580 seconds against an isolated
  native PostgreSQL 18.6 instance: [complete output](django-test-results.txt).
  This includes ten new mail-delivery regressions. The temporary server was stopped.
- [CI run 47889304913](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/actions/runs/47889304913)
  passed **242 tests in 6.903 seconds**, system checks, migration drift and
  static collection on b3c4ff2, the same application tree as main at d71aad1.
- **16 JavaScript checks passed** on December 8: eight theme and eight navigation
  checks. [Complete output](javascript-test-results.txt).
- [Browser results](browser-verification.json) retain four compact-avatar
  desktop/mobile/keyboard/no-JavaScript journeys with no reported errors.
  Earlier navigation/chat/logout captures remain in Git history.

From the project root, with the virtual environment active and native
PostgreSQL running:

```text
python manage.py test
node scripts/test_theme.cjs
node scripts/test_navigation.cjs
```

Django uses temporary storage and an isolated local test_<database> database.
The local login needs CREATEDB. Production databases are never selected
implicitly; [setup](SETUP.md) explains explicit disposable Supabase testing.
Never run the test suite against the deployed application database.

## Hosted deployment

The app is deployed at https://we-files.onrender.com/ on Render with Supabase
PostgreSQL and private Storage.

Public read-only checks on December 8 passed: HTTPS home/login/register and
health returned 200; HTTP redirected to HTTPS; protected routes redirected to
login; an invalid URL returned the branded 404 without debug details; static
assets loaded; responses identified Gunicorn and production security headers.

The owner confirmed on December 8:

- Render deploys main with DJANGO_DEBUG=False and secret/database environment variables.
- The latest migration step completed successfully.
- Working Admin/Member test accounts and sample data are ready.
- Hosted upload/download work.

The owner subsequently corrected email acceptance: verification mail is not
arriving locally or on Render, and no email provider is configured. Real inbox
delivery remains open until the SMTP setup is completed. Local default console
mail prints links in the Django terminal. Supabase database/storage settings
do not configure Django email.

Private dashboard values and authenticated hosted writes were not independently
inspected in the public audit. Health does not prove bucket access or migration
completeness. Backups, recovery drills, maintenance and keeping services online
until grades are released remain operational responsibilities.

## Assessment snapshots and remaining scope

The [PD3 PDF](WeFiles-Jumao-as-JohnNimuel-G1-PD3.pdf) and
[Word copy](WeFiles-Jumao-as-JohnNimuel-G1-PD3.docx) preserve the December 1
submission: nine template sections, 182-test snapshot, PR links, local demo
accounts and four genuine screenshots. Its Open/Fixed labels reflect evidence
available then. Later owner confirmations above do not rewrite that snapshot.

The [progress report](WeFiles-Jumao-as-JohnNimuel-G1_Progress.pdf) is retained
as submitted. Local demo credentials in historical reports are not hosted
credentials.

Fresh Django migrations are supported. Importing the original separate system's
unrelated SQL/schema needs a separately reviewed migration. Checksums,
app-managed encryption, PDF/Office inline previews, chat editing/deletion and
advanced reports remain future work. Public sharing, direct messages,
native/sync clients, multiple tenants and antivirus are outside this version.

## Local dashboard and email follow-up

Recent files, recently joined users and recent activity are limited to three
entries; the conversation preview was already three. Role/ownership rules and
the full paginated lists remain unchanged. Six existing role checks and the
complete 252-test suite passed.

Verification treats a backend result of zero as failure, logs a safe error type
without credentials/tokens, and gives development-console instructions locally.
Resend uses the same neutral response for unknown accounts and delivery failures,
without falsely claiming mail was sent. Ten focused mail tests and the full
suite passed without sending real emails or using hosted records.

The [setup guide](SETUP.md#send-verification-emails-to-an-inbox) and
[Render guide](RENDER_DEPLOYMENT.md#email-provider-setup) document provider/sender
setup and an alternative to Render Free's blocked SMTP ports. No provider account,
live SMTP credentials or cloud settings were created by the agent.

## Documentation cleanup checks

The folder contains 13 files and no subdirectories. Local Markdown links resolve.
The SDD generator passes all 21-page contents/numbering/link and 79-field checks.
Its log reference was updated and later email status now records missing provider
configuration. PD3 Word generation succeeds using
relocated inputs in a temporary output directory, retaining all nine sections
and four screenshots. The submitted PD3 PDF/Word copy and progress PDF remain
byte-for-byte unchanged. That cleanup changed no application code; the subsequent
dashboard/email changes above are separate fixes. Hosted accounts and cloud
settings were not modified.

[Documentation index](README.md) | [Report sources](REPORT_GENERATION.md)
