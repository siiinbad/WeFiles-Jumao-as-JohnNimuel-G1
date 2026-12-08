# Requirements and verification

Reviewed December 8, 2026. The application is released on main at `6bfd270`.
[PR #49](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/49)
merged the account work into develop; [PR #50](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/50)
released develop into main. GitHub reports both PRs merged, the repository public,
and main/develop have matching application trees. The owner confirms that Render
has deployed the latest main, migration 0006 completed and Admin-to-Member
password changes work on the hosted app.

## Final readiness checklist

| Requirement | Result and evidence |
| --- | --- |
| Render with hosted PostgreSQL | Owner confirms Render and Supabase; public HTTPS and `/health/` return 200. Production settings require PostgreSQL and private hosted storage. |
| Deploy main through PRs | Confirmed merged PRs #49 into develop and #50 into main; owner confirms Render deploys main. |
| DEBUG=False and environment secrets | Owner-confirmed private Render settings; code rejects DEBUG=True on Render and reads secrets from the environment. Only .env.example is tracked. |
| Allowed hosts / trusted CSRF origin | Settings add the Render hostname and its HTTPS origin; hosted requests and owner-tested account POSTs work. |
| Static files and production server | Eight versioned logo/JS/CSS assets return 200; `x-render-origin-server: gunicorn`. WhiteNoise/build/start configuration and release CI pass. |
| Hosted migrations | Owner confirms all migrations, including accounts.0006, completed. Health checks establish database connectivity, not migration history. |
| Public HTTPS and custom 404 | HTTP redirects to HTTPS; home/login/register/health return 200; an invalid URL returns the branded 404 without debug output. |
| Standard/core features and hardening | 263 release CI tests pass. Owner confirms hosted role accounts, sample data, upload/download and the latest Admin password workflow. The public audit does not independently exercise authenticated mutations. |
| Test accounts per role | Existing Admin and Member credentials supplied by the owner are listed in the README. No hosted account was created or changed during this audit. |
| Final SDD | Original template, correct filename, both cover links, 15 features, 23 rules and 76 fields. Released status is recorded separately from the preserved PD2/PD3 snapshots. |
| README submission details | Live URL, both hosted test accounts and completed deployment steps are included. This documentation update still needs its work PR and develop-to-main release PR. |
| Availability until grading | Ongoing owner responsibility: retain and maintain the Render service, Supabase project and demonstration data until final grades are released. |

Deployment readiness is supported by public checks, passing CI and the owner's
private-setting/authenticated-flow confirmations. Final submission includes
publishing this documentation update through the normal PR workflow.

## Standard and core features

Registration with contact email, username/email login, confirmed POST logout,
Admin-only password changes, role dashboards and own-profile editing are implemented.
Public registrations are inactive Pending Members until Admin approval. Email
verification and self-service recovery are removed. Admins contact users manually
at the stored email. Workspace roles are separate from maintenance privileges.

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
23 business rules, actual schema/FK policies, limits and future work.

## Hardening evidence

| Requirement | Implementation and regression coverage |
| --- | --- |
| Server validation/business rules | Forms, models and services enforce names, lengths, positive bounded uploads, required folders, hierarchy/uniqueness, quota and chat limits. |
| Feedback and safe errors | Field/action messages, success redirects and custom 400/403/404/429/500 pages; invalid/inaccessible IDs fail safely. |
| Login, roles and object access | View guards, scoped selectors and fresh service checks deny unapproved, revoked and unauthorized cross-owner access. |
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

- **263 Django tests passed, no skips**, in 12.145 seconds against an isolated
  native PostgreSQL 18.6 instance: [complete output](django-test-results.txt).
  This includes 21 Admin password tests, seven contact-email tests and a migration
  compatibility test. Superseded mail-delivery/recovery tests were replaced.
  Test data uses a disposable native PostgreSQL 18.6 instance; no hosted records
  or real emails are used. The temporary PostgreSQL and Django layout servers
  were stopped after verification. System checks, migration-drift detection and
  collectstatic also pass.
- [Release CI run 48072334840](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/actions/runs/48072334840)
  passed **263 tests in 9.930 seconds**, system checks, migration drift and
  static collection (143 files). The account PR's CI run 48071969980 also passed.
- [CI run 47889304913](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/actions/runs/47889304913)
  historically passed **242 tests in 6.903 seconds**, system checks, migration drift and
  static collection on b3c4ff2, the same application tree as main at d71aad1.
- **16 JavaScript checks passed** on December 8: eight theme and eight navigation
  checks. [Complete output](javascript-test-results.txt).
- [Browser results](browser-verification.json) retain four compact-avatar
  desktop/mobile/keyboard/no-JavaScript journeys with no reported errors.
  They also record the new Admin password/contact-email layouts in headless
  Brave at desktop/390px/320px, light/dark and keyboard checks, with no JS errors.
  Browser checks read fictional local accounts; password mutation is tested by
  the Django suite. Earlier navigation/chat/logout captures remain in Git history.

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

The owner requested removal of automatic account emails after delivery failures.
The released workflow uses contact email and Admin-managed passwords and needs
no SMTP provider. On December 8, the owner explicitly confirmed deployment of
latest main, migration accounts.0006 and a successful hosted Admin-to-Member
password change. Public login help reflects the new workflow; old recovery and
verification/resend URLs now return custom 404s. The Admin account test-account
and Member account memtest_user already exist, as confirmed by the owner; their
provided test credentials are in the README.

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

## Admin-managed account checks

Registration stores a required, validated, unique contact email without sending
mail. Admin approval alone enables login. Valid own-profile email changes save
immediately. Pending/rejected/inactive users remain blocked; view and service
checks still enforce roles, ownership and revoked sessions across files/chat.

Manage accounts exposes a guarded password form for approved Admins. It requires
the Admin's current password, matching validated new passwords and confirmation.
The service locks actor/target in PK order and rechecks role, status, session
version and password. It preserves contact email/role/status, records a metadata-only
audit entry atomically, revokes old sessions and rejects stale/replayed forms.
Admin self-changes retain only the current session. Maintenance targets are
operator-only. The form is CSRF protected, POST-only for saves and rate limited.
Passwords are masked in forms/error reports and are not recorded in activity.

Migration `accounts.0006_remove_email_verification` removes the three obsolete
verification fields. Existing contact email, hash, profile, approval status and
files remain. An unconfirmed pending email never replaced the current contact
email and is discarded. Legacy verification/recovery/change URLs return custom
404s. New setup/release steps are in [setup](SETUP.md#admin-managed-accounts-and-passwords)
and [Render deployment](RENDER_DEPLOYMENT.md#account-approval-and-passwords).

Recent file/user/activity previews remain limited to three. Full lists and
ownership/sharing rules remain unchanged. No cloud configuration was changed.

## Documentation checks

The SDD keeps the original template, cover links, numbered sections, contents,
revision history, crow's-foot diagrams and checklist. Revision 1.1 describes
15 features, 23 business rules and 76 actual fields across 11 tables. Its schema
omits verification columns, and its cover/baseline explicitly mark the account
update as Released. The dated 242-test evidence remains preserved;
current output is the 263-test log above. The submitted PD3 PDF/Word and progress
PDF are unchanged. Submission documents remain directly in docs/ with no
subdirectories; report inputs stay under scripts/report_assets/.

[Documentation index](README.md) | [Report sources](REPORT_GENERATION.md)
