# Verification record

## Compact avatar picker on 2026-12-07

Account settings keep the current avatar visible and hide the 30-portrait
gallery until the user opens **Change avatar**. **Hide avatars** closes it;
selections are retained when closed and applied with Save changes. A bounded,
scrollable gallery limits page growth, with three columns on very narrow
screens. Native details/summary controls work with keyboard and without
JavaScript. Invalid avatar submissions automatically reopen the chooser and
leave the saved avatar unchanged.

- **242 Django tests passed without skips**, including invalid-avatar
  preservation and automatic disclosure of the validation error.
  [Output](docs/compact-avatar/django-tests.txt).
- Four authorized local Brave journeys passed with zero JavaScript errors:
  default collapsed state, saving unrelated fields without losing the avatar,
  keyboard browsing and selection persistence, dark/narrow mobile layouts, and
  selection/saving without JavaScript. Desktop/mobile screenshots were reviewed.
  [Results](docs/compact-avatar/browser-results.json).
- Static collection and `git diff --check` pass. The existing theme/navigation
  JavaScript and its 16 tests are unchanged; no JavaScript was added for this UI.

`fix/compact-avatar-picker` was created from `origin/develop` after PR #38.
The UI change and documentation have separate commits. Push/PR into develop,
then release develop into main; GitHub writes/deployment remain owner-operated.
The temporary local preview and PostgreSQL instance are stopped after checks.

## Sign-out confirmation on 2026-12-07

Sign out opens a native confirmation dialog styled for both themes, with Cancel
focused first. Cancel and Escape close the dialog, preserve the current page
and in-page chat draft, and restore focus to the sign-out control. Mobile keeps
the navigation drawer open behind the dialog so cancelling returns correctly.
Without JavaScript or native dialog support, an unconfirmed POST displays a
confirmation page; its Cancel link returns to the dashboard.

The logout endpoint remains POST-only and protected by CSRF. It now requires
`confirm=yes` in the POST body to end the session; missing/invalid confirmation
renders the fallback without signing out or logging a false logout event.
GET/query parameters cannot confirm logout. Existing session/activity tests
were updated to confirm their intentional sign-out actions.

- **241 Django tests passed without skips**, including three new confirmation,
  session-preservation and CSRF regression tests.
  [Output](docs/signout-confirmation/django-tests.txt).
- **16 JavaScript theme/navigation tests passed**.
  [Output](docs/signout-confirmation/javascript-tests.txt).
- Authorized local headless Brave passed four desktop/mobile/no-JavaScript
  journeys with zero JavaScript errors. It checked cancellation, Escape, focus,
  draft preservation, dark mode, minimized navigation, mobile layout and actual
  confirmed session termination. Screenshots were visually reviewed.
  [Results](docs/signout-confirmation/browser-results.json).
- JavaScript syntax, static collection and `git diff --check` pass.

`fix/signout-confirmation` was created from `origin/develop` after PR #36.
The feature and documentation have separate commits. No direct commits were
made on develop/main, and no GitHub write or hosted deployment was performed.
Owner workflow: push the work branch, PR into develop, then release develop into
main. The temporary local preview and PostgreSQL instance are stopped after checks.

## Floating desktop chat on 2026-12-07

Approved Admins and Members can open the same shared group conversation in a
desktop window while using other workspace pages. It supports sending, live
updates, minimizing with a retained in-page draft, and a link to the full chat
history. The open preference follows navigation in the current tab, scoped to
the signed-in account. Hidden/minimized windows pause polling; mobile retains
the full chat page. No private/direct conversations, new database models,
packages or external messaging services were added.

- **238 Django tests passed, no skips**, including ten new window tests for
  authentication, approval/verification, CSRF, validation, sender ownership,
  replay protection, revoked sessions, private responses and supported methods.
  [Captured output](docs/chat-window/django-tests.txt).
- The existing **16 theme/navigation JavaScript tests** still pass.
- Authorized local headless Brave verified live messages between separate
  fictional Admin/Member sessions, safe markup display, minimize/draft/polling
  behavior, Escape focus, navigation persistence, both themes, short desktop
  windows, mobile hiding and access-denial feedback. A simulated lost response
  after a real local save was retried and produced exactly one database message.
  Six journeys passed with zero JavaScript errors; screenshots were reviewed.
  [Results](docs/chat-window/browser-results.json).
- Static collection, migration drift checks, JavaScript syntax checks and
  `git diff --check` pass. No new environment variables or migrations are needed.

`fix/desktop-chat-window` was created from `origin/develop` and advanced to the
completed navigation work before making its own feature commit. PR precedence:
**fix/navigation-layout → develop**, then **fix/desktop-chat-window → develop**,
then **develop → main** for Render. Keep the separate commits and branches.
GitHub writes and hosted deployment remain with the owner.

## Navigation and layout follow-up on 2026-12-07

The member filter form now has responsive field groups, spaced actions and
field-level validation feedback. Light headers are white; the sidebar remains
pale logo green, and dark headers/sidebar remain charcoal. Repetitive approval
captions and decorative role badges were removed from workspace headings.
Desktop navigation can minimize to an 88-pixel icon rail, with keyboard control,
accessible link names, tooltips and a saved browser preference. Mobile retains
its full drawer and Escape/focus behavior. Backend permissions are unchanged.

- **228 Django tests passed without skips** on isolated native PostgreSQL.
  [Captured output](docs/navigation-layout/django-tests.txt).
- **16 JavaScript tests passed**, eight for themes and eight for navigation.
  [Captured output](docs/navigation-layout/javascript-tests.txt).
- Authorized headless Brave checked seven desktop/mobile journeys with **zero
  JavaScript errors**, from 320 through 1440 pixels: white/charcoal headers,
  filter submit/reset/validation, minimized navigation and persistence, keyboard
  expansion, mobile drawer/Escape, cross-tab updates, blocked storage and
  navigation without JavaScript. Actual screenshots were visually reviewed.
  [Results](docs/navigation-layout/browser-results.json).
- `node --check static/js/app.js` and `git diff --check` pass.

The branch was created from `origin/develop` after PR #33. All changes have
separate commits on `fix/navigation-layout`; no direct commits were made to
develop/main. GitHub pushes, PRs and Render deployment remain owner-operated.
The preview used fictional local accounts and private local storage, and the
temporary preview/database processes were stopped after verification.

## SDD compatibility review on 2026-12-07

The original SDD was checked against the restored workflows. Account erasure now
respects protected chat senders, and private object keys have unique/nonempty
database constraints with a safe legacy-data preflight. The full local PostgreSQL
suite passes **228 tests without skips**; **8 theme tests** pass. The new session
regressions exercise 13 protected endpoints. See the
[SDD rule mapping, test output and PR order](docs/SDD_COMPATIBILITY_REVIEW.md).
Changes are committed on work branches. Develop/main and hosted services were
not modified. Earlier sections retain their dated snapshots.

## Original-feature restoration on 2026-12-06

The full native PostgreSQL suite passes **218 tests** without skips. Eight
JavaScript theme regressions pass. An isolated headless Brave session verified
nine desktop/mobile journeys with no JavaScript errors. See the
[feature mapping and captured evidence](docs/ORIGINAL_FEATURE_PARITY.md).
These changes are local; production email delivery and hosted acceptance
remain owner-operated. Earlier sections retain their dated snapshots.

## Current PD3 checklist verification on 2026-12-01

The exact `python manage.py test` command passes 182 tests with the saved local
environment. System checks, migration drift checking and dependency checks pass.
The hardening follow-up adds safe custom errors in local debug mode and repairs
the ignored local test connection. No new product features were introduced.

Read-only checks verify merged work/release PRs and public HTTPS, database health,
login redirects, POST-only logout and custom 404 behavior at
https://we-files.onrender.com. Authenticated hosted storage acceptance remains
open; the required browser screenshots are now embedded.
See [PD3 evidence](docs/PD3_EVIDENCE.md),
the [current log](docs/pd3/checklist-test-results.txt), and the refreshed
[report](docs/pd3/final/WeFiles-Jumao-as-JohnNimuel-G1-PD3.pdf).

## Historical Increment 2 verification

Verified on 2026-11-18. Supabase and Render remain unconfigured.

## Passed in this workspace

- **56 Django tests passed against a temporary local PostgreSQL 17 database**,
  with no skips. All migrations were applied to a fresh test database and the
  test database was destroyed afterward. The isolated loopback PostgreSQL server
  was stopped. App credentials or the reference WeFiles database were not used.
- The suite includes existing registration persistence/uniqueness, real session
  login/logout, role dashboards, profile persistence and attempted privilege
  changes. Vault journeys cover member file/folder CRUD, nested folders, download
  contents, folder moves, owner isolation, admin cross-owner access, validation,
  delete confirmation, storage failure handling and deletion retries.
- Database-independent checks verify CSRF, authentication redirects, private
  caching, storage configuration, safe provider errors, no storage URL generation,
  health-check responses and read-only maintenance behavior.
- Django system checks passed. `makemigrations --check --dry-run` reported no
  model/migration drift; the earlier offline run could not inspect a database's
  history, and the full PostgreSQL run then applied all migrations successfully.
- Production deployment checks passed at ERROR level with placeholder cloud
  settings. Only optional HSTS subdomain/preload warnings W005/W021 remain;
  these domain-wide policies are intentionally not enabled automatically.
- Production WhiteNoise static collection and asset post-processing passed. HTTPS page checks passed for home/registration/login and hashed vault
  CSS; HTTP redirects to HTTPS, HSTS is present, and anonymous vault access
  redirects to login with private/no-store cache headers.
- `bash -n build.sh start.sh` passed. `pip check` found no broken dependencies.
- The supplied DOCX report template was retrieved and retained. Generated draft
  DOCX/PDF keep all six numbered sections, all subsections and eleven tables.
  Automated assertions check required section headings and unfilled placeholders.

## Limits and remaining acceptance

- File bytes in automated journey tests use temporary local storage. S3
  configuration/error behavior is tested with mocks. **No live Supabase
  PostgreSQL connection or private bucket upload/download/delete was verified.**
- Chrome browser acceptance passed at 1440x1000 and 375x812 with disposable local
  PostgreSQL data: registration/errors, login/logout, folder/file CRUD, actual
  downloaded contents, profile edits, search, member isolation and admin edits.
  Theme persistence, Escape-key mobile navigation, no-JavaScript navigation,
  missing static assets, browser errors and horizontal page overflow were checked.
  Local screenshots are under ignored .test-artifacts/; final hosted screenshots
  and Supabase storage acceptance remain pending.
- Render startup/Gunicorn were not executed on a Linux Render host. No Blueprint
  or service was created, no deployment was triggered, and no hosted URL exists.
- GitHub Actions is prepared but has not run remotely. No remote was configured
  for this independent increment history, no push or PR was made, and no merge
  into main/develop was performed. Local feature commits are preparation only.
- The report remains an unsigned draft. Confirm student name/section, populate
  real demo accounts and screenshots, record actual merged PR links, and export
  the required final filename before submission.

See README.md for repeatable tests and docs/SETUP.md for the separate disposable
Supabase test-project safety requirements and manual acceptance steps.

The UI follows the actual assets/layout of ../WeFiles/ on feature/wefiles-ui.
The reference project remains unchanged. New search and overview tests verify
that UI data does not expose another member's records.

## Feature commit organization

The search, reference UI and documentation are now committed separately on
feature/vault-search, feature/wefiles-ui and feature/pd2-documentation. Existing
branches are preserved. The final application files match the previously tested
UI checkpoint byte-for-byte in Git; only branch/report documentation is updated.
The search-only intermediate snapshot also passed Django system checks. No new
runtime behavior or production migration is introduced by reorganizing commits.
