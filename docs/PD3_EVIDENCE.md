# PD3 hardening evidence

## Student details and current PR reference

The current named report identifies **Jumao-as, John Nimuel A.**, section **G1**,
with submission and declaration dates **December 1, 2026**. Its filename is
`WeFiles-Jumao-as-JohnNimuel-G1-PD3.pdf`. Every PR label is accompanied by its
full clickable GitHub URL. The final row reads **PR #18(Current)** as requested.
GitHub returned 404 for that author-designated URL during read-only checking;
its creation/merge status is pending verification. Earlier verified merged
PRs retain their recorded status. Deployment is explicitly recorded as complete;
hosted upload/persistence checks remain separate and unverified.

Render deploys from **`main`**. The report distinguishes this deployment branch
from `develop`, which integrates work branches before a release PR into `main`.

## Completed report with embedded screenshots

The latest [PDF](pd3/final/WeFiles-Jumao-as-JohnNimuel-G1-PD3.pdf) and
[Word copy](pd3/final/WeFiles-Jumao-as-JohnNimuel-G1-PD3.docx) now embed all
four verified Brave captures: the full test-output image in section 3 and the
validation, blocked-access and live custom-404 screens in section 5. All nine
template sections and all 18 checklist items remain. The report no longer
lists missing screenshots as an outstanding task. Hosted account/storage
acceptance and the other documented limitations remain open.

The completed files are under `docs/pd3/final/` with the required filename.
Older root report copies are retained as historical artifacts. The generator
verifies image hashes before embedding and uses the completed-copy folder by
default. Student details and the submission date are filled as supplied.

## Genuine screenshot follow-up on 2026-12-01

The four requested [screenshots](pd3/screenshots/README.md) are now available:
local server-side empty-upload validation, a signed-in Member denied the Admin
dashboard (403), the live Render custom 404, and a browser view of the complete
unedited 182-test command log. The output capture is explicitly a browser view
of actual saved stdout, not a terminal screenshot.

After explicit authorization for an alternative to the unavailable browser
bridge, the installed Brave executable captured these pages headlessly with
a separate temporary profile. Every image was visually checked; HTTP outcomes,
browser version and image hashes are recorded in
[capture-results.json](pd3/screenshots/capture-results.json). No app functionality
or hosted records changed. The original capture commit supplied separate images;
the subsequent completed report above embeds them and replaces pending captions.

## Latest checklist acceptance on 2026-12-01

The supplied Downloads template is byte-identical to the retained DOCX
(SHA-256 `fd95a19d55f59c52aa4fca8b661aa99a544599dd33203105001dcc008a1b431d`).
The refreshed PDF and editable DOCX retain all nine sections. Identity and
declaration fields remain blank by request.

- The exact **`python manage.py test`** command passes **182 tests, no skips**, with
  the saved `.env`; [full output](pd3/checklist-test-results.txt). This includes
  95 vault, 62 account and 25 workspace tests. No process-specific database
  override was used for this acceptance run.
- The obsolete ignored `TEST_DATABASE_URL` was repaired to the native local
  test connection. The application connection and its records were preserved.
  Secrets and the private local backup remain ignored.
- `SafeErrorPagesMiddleware` returns custom 404/500 pages even in local debug
  mode. Three regressions verify hidden exception/route details, rendering
  without database access, and preservation of headers/cookies. Exceptions
  remain in server logs. Render still requires `DJANGO_DEBUG=False`.
- System checks pass; migration checking reports no changes; `pip check`
  reports no broken requirements. Existing valid/invalid input, CSRF, role,
  private/shared access, atomic saves, rollback, quotas and standard-feature
  tests remain green.
- [Read-only GitHub evidence](pd3/github-evidence.json) verifies the Public repo,
  merged work PRs #5-8/#11/#15/#16 into `develop`, and release PRs #9/#17 into
  `main`. PRs #10/#12 targeted `main` directly; #13 closed without merging and
  #14 reconciled branches. The report records these actual deviations.
- [Public hosted checks](pd3/hosted-readonly-results.json) against
  https://we-files.onrender.com pass: home/login/register 200; health 200 with
  `status=ok`; vault/profile/Admin dashboard redirect to login; GET logout 405;
  custom missing-page 404 without debug details. HTTPS responses carry HSTS,
  nosniff, DENY and same-origin referrer headers. Private routes use no-store.
- [Local demo account checks](pd3/local-account-results.json) verify approved
  `pd3admin`, `pd3member` and `pd3other` in the retained native evidence instance.
  They have no Django staff/superuser access and are not hosted accounts.

The new `fix/pd3-checklist` branch starts from the current remote `develop`.
The agent has not pushed or merged anything. Publish this follow-up through a
work PR and a release PR while retaining its separate commits.

Still open: genuine browser/terminal screenshots (the browser access host is
unavailable), authenticated hosted storage/persistence checks, and an optional
original-system legacy import. Every unresolved PD2 issue has its reason in
section 1; section 7 records the current limitations. The test-log image is
explicitly a rendering of actual captured output, not a terminal screenshot.

## Historical PD3 baseline and follow-ups

The entries below describe their dated verification runs; their old test
counts and pending remote status do not supersede the latest evidence above.

The existing private vault and the four standard account features are hardened
and verified locally. The SDD account approval follow-up is documented below.
Student identity fields remain blank by request. GitHub access is read-only: no branches were
pushed, no PRs were created or merged, and no repository settings were changed.

## Verification

The complete run on 2026-11-26 used Python 3.14.10, Django 5.2.19, and native
PostgreSQL 18.6 on Fedora. The server and disposable cluster were extracted into
`/tmp`; no container or system service was used. A temporary environment selected
the isolated native connection before executing the normal project command:

```text
python manage.py test
Ran 88 tests ... OK
```

All 88 tests passed, with no skipped tests. See the unedited
[captured output](pd3/test-results.txt). The four standard features have database
journey tests as well as validation/session/role/profile checks. The vault tests
cover valid input, invalid input, anonymous requests, cross-owner IDs, CSRF,
HTTP methods, escaping, malformed UUIDs, error pages, persistence, constraints,
query counts, stale actions, storage failure/retry, cascade cleanup, and rollback.
Django system checks reported no issues; `makemigrations --check --dry-run`
reported no changes; `pip check` reported no broken dependencies.

For a repeatable run on another machine, use the README's native PostgreSQL
setup and the same test command. Django creates a separate `test_` database;
the local development login needs `CREATEDB`. A disposable `TEST_DATABASE_URL`
can be configured in `.env` instead. Remote application databases are not used
implicitly for tests. The ignored `.env` in this checkout now selects that native database through
`TEST_DATABASE_URL`; the application database setting is unchanged. The
temporary verification database is not a permanent installation and its
credentials are not committed.

## Changes and requirement evidence

| Area | Evidence |
| --- | --- |
| Plain test command | `manage.py` selects `config.test_settings`; database suites no longer skip without `TEST_DATABASE_URL`; CI uses the plain command. |
| Login and roles inside views | Each public vault view has `login_required` and `role_required`; inactive or unknown roles are rejected. `vault/tests_requests.py` checks direct view calls as well as HTTP endpoints. |
| Ownership and forged IDs | Role-scoped selectors, owner checks in services, and owner-scoped destination form fields. Tests cover forbidden file and folder POSTs and direct service calls. |
| Validation | Existing forms/models enforce required fields, sizes, names, descriptions, folder uniqueness, cycles, same-owner locations and depth. Invalid metadata is rejected before upload bytes are written. |
| Unexpected actions | Services lock the owner then re-fetch and lock the current record. Stale edits/deletes become validation errors and cannot recreate deleted records. |
| CSRF and POST mutations | All mutation forms contain tokens; authenticated requests without tokens return 403. GET only displays forms/confirmation; PUT/PATCH/DELETE are rejected. |
| Custom errors | Malformed and missing IDs return custom 404s with `DEBUG=False`; unexpected exceptions render custom 500s without their messages. The 500 handler needs no database query. |
| Escaping | A file name resembling an HTML element and a script description are escaped in list/detail output. No user input is passed through a template `safe` filter. |
| Data integrity | PostgreSQL tests check case-insensitive folder constraints, invalid roles, self-parent folders, positive size and protected contents. Owner FKs remain CASCADE; folder references remain PROTECT. |
| Private-byte cleanup | `vault/signals.py` queues deletion in the same transaction for every file row deletion, including account cascades. Cleanup runs after commit and failures retain retry jobs. Rolled-back deletion preserves metadata and bytes. |
| Duplicate refresh | Successful mutations redirect after POST. This prevents refresh-triggered repeats; arbitrary repeated POSTs are not claimed to be idempotent. |
| List performance | `select_related` loads owner/folder relationships; a regression test verifies query counts do not grow when 15 files are added. |

## PD2 outstanding issues

All four issues from the retained PD2 draft are carried into section 1 of the
PD3 report. None is falsely marked fully resolved:

- **ISS-01:** Native database and private-storage failure/retry behavior pass
  locally. Supabase credentials and live hosted storage acceptance remain open.
- **ISS-02:** The existing repository is public and its name was confirmed using
  read-only metadata. Existing merged PD2 PRs [#1](https://github.com/siiinbad/WeFiles-Jumao-as-Jumao-as-G1/pull/1),
  [#2](https://github.com/siiinbad/WeFiles-Jumao-as-Jumao-as-G1/pull/2), and
  [#3](https://github.com/siiinbad/WeFiles-Jumao-as-Jumao-as-G1/pull/3) target
  `main`. They do not satisfy the PD3 work-PR workflow into `develop`. The hosted
  URL remains unverified.
- **ISS-03:** Real local-only demo accounts exist in the isolated evidence
  database. Student identity remains blank as requested. Hosted test accounts
  and genuine screenshots remain unverified.
- **ISS-04:** A fresh database is created through Django migrations. Reusing the
  legacy schema/data directly remains unsupported; no source data migration was
  attempted.

## Local branches and remote work remaining

Work branches were created from local `develop` and retained. Their changes are
integrated into local `develop`; local `main` is unchanged.

| Work branch | Scope |
| --- | --- |
| `fix/pd3-test-runner` | Standard test command, safe test database configuration, CI and README. Includes the previously requested README edits. |
| `hardening/pd3-vault-integrity` | View login/role checks, locking and stale actions; eight service regressions. |
| `fix/pd3-cascade-cleanup` | Account-cascade cleanup, retry and rollback regressions. |
| `test/pd3-regressions-report` | HTTP, constraint, CSRF, escaping, query-count and error-page coverage; report and evidence. |

These are local Git branches/merges, **not GitHub pull requests**. Required work
PRs into remote `develop` and the final `develop` -> `main` PR remain pending
because GitHub writes are outside the user's authorization. Do not delete the
work branches when eventually completing that workflow.

## Report and screenshot limitations

The [report](WeFiles-Lastname-Firstname-Section-PD3.pdf) is filled from the supplied
[template](PD3-Hardening-Report-Template.docx), retaining all nine sections.
Student name, section, submission date and declaration signature are blank. The
filename keeps identity placeholders until the user supplies them. The report
is unsigned and discloses that the local changes are not yet published remotely.

The browser tool reported an unavailable access host and no browser surfaces.
Genuine browser screenshots of validation errors, denied access and the custom
404 page could not be captured. Their slots remain in section 5 with precise
pending notes and corresponding test evidence. The report includes an image
rendered from the real captured test log; it is explicitly **not** presented as
a terminal screenshot. Capture the requested real screenshots before submission.

Custom 404/500 behavior was tested with `DEBUG=False`. The README's local
`DJANGO_DEBUG=True` setting is for development and can show Django debug pages.
Use `DJANGO_DEBUG=False` with the required production storage configuration for
hosted acceptance; no hosted or debug-enabled acceptance is claimed here.

The three report test accounts (`pd3admin`, `pd3member`, `pd3other`) were created
only in the temporary local evidence database, with the dedicated demo password
printed in the report. They are not accounts in the user's normal or hosted
database. To demonstrate elsewhere, register disposable accounts on that local
instance and use the existing `promote_workspace_admin` command for its Admin.


## Render startup command follow-up

During owner-operated Render deployment, startup reported that
`process_storage_deletions --limit 100` was unrecognized. `start.sh` already
passed that option, but the management command had no argument definition.
The local `fix/render-storage-cleanup-limit` branch adds the option, defaults
to 100, forwards it to the existing cleanup service, and rejects nonpositive
or nonnumeric values before processing. The Render start command stays
`bash start.sh`.

Five command tests and one real PostgreSQL batch-limit regression were added.
The complete suite now passes **94 tests, with no skips**; see the captured
[follow-up output](pd3/startup-fix-test-results.txt). The retained 88-test log
and PDF describe the earlier PD3 baseline. This follow-up also needs its own
work PR into remote `develop`, then the release into `main`, before Render can
use the fix. GitHub and the hosted service were not modified by the agent.

## Admin/Member approval follow-up

The SDD review identified missing account approval and workspace account
management (BR03–BR06). The local `fix/admin-member-approval` branch adds:

- Pending registrations that cannot sign in, with server-controlled Member
  roles. Pending, Approved, Rejected and Inactive are constrained model choices.
- An approved Admin's **Manage accounts** page at `/accounts/manage/`, with
  approval/rejection, deactivation/reactivation and Admin/Member assignment.
  Ordinary workspace Admins do not need Django staff privileges.
- Login/backend and view/service checks, POST with CSRF and explicit confirmation,
  transactions and row locks for competing Admin changes, stale-form protection,
  and session revocation on every access change. Members cannot alter access;
  Admins cannot change their own access or operator maintenance accounts.
- Deactivation retains files and folders. File ownership protections remain
  unchanged. Profile saves update only profile fields so they cannot undo an
  access change made while the form was open.
- Migration `accounts.0003_account_approval`, which preserves existing active
  users as Approved and inactive users as Inactive. New accounts default Pending.
  The authentication update requires existing users to sign in again once.
- First-Admin bootstrap via `python manage.py promote_workspace_admin USERNAME`;
  this approves and activates the registered account without granting staff
  privileges. `createsuperuser` creates an approved operator Admin. Maintenance
  account screens are read-only to keep routine access changes on the guarded form.

The complete suite passes **119 tests, with no skips**, using
`python manage.py test` against isolated native PostgreSQL. The 25 added tests
include real HTTP approval and denial paths, confirmation/CSRF checks, role
assignment, old-cookie revocation after reactivation, account preservation,
concurrent mutual Admin deactivation, and a real migration of existing accounts.
See the captured [approval test output](pd3/account-approval-test-results.txt).
Existing account and vault fixtures explicitly represent approved users.

Run `python manage.py migrate` before starting this version. Render's existing
`start.sh` already runs migrations after the user releases this branch through
`develop` into `main` and deploys it. No hosted database migration, GitHub push,
remote PR, or deployment was performed by the agent. The retained PDF describes
the earlier baseline; add this follow-up and genuine hosted approval screenshots
when finalizing the submission. Browser layout verification remains pending
because the browser tool has no available host; template responses and escaping
are covered by the automated tests.


## SDD core completion follow-up

The owner requested the remaining SDD core workflows and explicitly chose shared
folders while preserving existing private files. The local work is on
`fix/sdd-core-completion`, with a separate commit for every feature, fix and UI
update. See [the F-01–F-15 mapping](SDD_CORE_COMPLETION.md) for implementation,
permissions, compatibility and limits.

The full local suite now passes **176 tests, with no skips**. See the unedited
[captured run](sdd-core-test-results.txt). This includes legacy-data migrations,
mandatory folders, original metadata, explicit sharing, image/text previews,
filtering/pagination, persistent group chat, activity, settings, concurrent quota
enforcement, stale authorization and Admin dashboard integration.
`makemigrations --check --dry-run`, Django system checks, static collection,
`pip check` and JavaScript syntax checks passed.

The earlier PDF and baseline logs are retained as historical evidence. Complete
the report's hosted checks and screenshot slots against the released app before
submission. Current browser review is unavailable because the browser access
host is unavailable. No GitHub push, remote PR, hosted database migration or
Render deployment was performed by the agent.


Local HTTP acceptance also passed using normal Django settings and local demo
accounts: login/logout, health, private/shared uploads, original metadata,
text/PNG previews, downloads, blocked unauthorized edits, chat update JSON and
Admin pages. See the captured [HTTP results](sdd-core-http-results.txt). These
checks exercised HTTP and templates; they do not establish browser JavaScript,
visual layout or hosted acceptance.
