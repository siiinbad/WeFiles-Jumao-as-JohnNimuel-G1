# Original WeFiles feature restoration

Verified December 6, 2026. The reference is the existing Django application in
the sibling `WeFiles/` folder, including its implemented account, vault, chat,
notification, activity and operational workflows. The submission retains its
current Django models, integer account IDs, PostgreSQL/Supabase setup, supplied
branding and explicitly chosen private/shared folder permissions.

The [December 7 SDD review](SDD_COMPATIBILITY_REVIEW.md) supersedes the account
erasure policy below and adds database storage-key constraints. Its complete
suite passes 228 tests; the December 6 captures remain a historical snapshot.

## Feature mapping

| Original behavior | Submission implementation |
| --- | --- |
| Registration, verification and resend | `accounts/verification.py`; new registrations require email verification and Admin approval. Existing accounts retain access. Optional registration display names are restored. |
| Email sign-in | `accounts/backends.py`; username sign-in also continues to work. |
| Password recovery and change | `accounts/recovery.py`; Django expiring, single-use tokens and current-password checks. |
| Profile names and 30 selectable portraits | `accounts/forms.py`, `accounts/avatars.py`, shared avatar component; original portrait sheet preserved. |
| Account erasure | `accounts/erasure.py`; password and confirmation required; last Admin protected; personal uploads removed and other members' shared uploads preserved. Accounts with chat history require Admin deactivation to retain SDD sender attribution. |
| Admin member search, status and role filters | `AccountFilterForm` and `/accounts/manage/`. |
| Admin self-role changes | `change_account_access`; another approved Admin must remain, self-deactivation is blocked, maintenance privileges remain operator-managed. |
| Saved files and saved filter | `Favorite`, POST-only idempotent save/remove, `/vault/saved/`; revoked access also hides saved records. |
| Filtered CSV inventory | `vault/exports.py`; shares the file-list selector, scopes records to the current user and escapes spreadsheet formulas. |
| Nested folders and file search/type/uploader/sort filters | Existing behavior preserved; folder filtering and independent 12-folder pages added. Files retain 25-item pagination. |
| Upload validation and early size feedback | Existing server limits retained; browser size feedback restored. |
| Chat history and polling | Existing submission already covers the latest 50 messages, earlier pages, visible-tab polling, posting limits and replay protection. Verified with two browser sessions. |
| Own notifications and unread indicators | `workspace/notifications.py`, `/notifications/`, visible-tab unread refresh; registration alerts for Admins and access updates for recipients. |
| Dashboard group/chat information | Shared conversation preview, approved-account count and own saved-file count. Existing file/storage/Admin activity summaries retained. |
| Activity history | Existing Admin-only searchable, paginated activity log retained. |
| Authentication and email throttles | `workspace/throttling.py`; database-backed counters store keyed identity digests. |
| Retention and session cleanup | `python manage.py prune_history`; configurable 30-day authentication and 90-day activity defaults, expired limits/sessions, and `--dry-run`. |
| Local fictional demo data | `python manage.py seed_demo`; generated passwords for new demo accounts, real tiny files, saved data/chat, repeat-safe behavior; disabled with DEBUG=False. |
| Privacy information | `/privacy/`; operator contact and configured retention periods. |
| Liveness and readiness | `/health/live/`, `/health/ready/`; existing `/health/` remains the Render database check. |
| Friendly errors | Existing 403/404/500 pages retained; branded bad-request/CSRF failures and rate-limit feedback restored. |
| Light/dark/system themes | Immediate two-state button, persistent preference, cross-tab synchronization, live device-theme selection in Account settings; pale logo-green light navigation and charcoal dark navigation. |

The original SQLite fallback and container deployment are outside this
submission's selected PostgreSQL/native-local/Render setup. The original
`legacy/` React/Supabase implementation remains reference material. Supabase Auth
users and legacy SQL are not imported into Django's account schema.

## Running and configuring the update

Run from the submission folder containing `manage.py`, using the existing native
PostgreSQL setup and `.env`:

```bash
python manage.py migrate
python manage.py test
```

No new runtime packages are needed beyond the existing `requirements.txt`.
The optional standalone JavaScript regression checks need Node:

```bash
node scripts/test_theme.cjs
```

For a local demonstration only, run `python manage.py seed_demo`. It prints
credentials only for newly created fictional accounts and leaves existing
passwords unchanged. It creates shared demo files; existing personal folders
are not made shared. `--extra-files N` optionally adds up to 10,000 actual small
files for local scale checks. Review the target database before running it.

Local debug email defaults to Django's console backend: use the verification
and reset links printed in the terminal. On Render, keep DEBUG=False, set the
SMTP environment variables shown in `.env.example`, authorize the sender with
your provider, and test real delivery. Leave SITE_URL unset to use Render's
automatic HTTPS hostname, or set it to your canonical HTTPS deployment origin.
Do not copy the example's localhost SITE_URL into production.

Render Free blocks outbound SMTP ports 25, 465 and 587. Use a provider and port
that your hosting plan permits; the example's port 2525 applies only if your
provider supports it. Email delivery has been tested with Django's in-memory
backend; real hosted SMTP credentials/delivery remain owner-configured.
See [Render Free limitations](https://render.com/docs/free) and
[Django email configuration](https://docs.djangoproject.com/en/5.2/topics/email/).

Set PRIVACY_CONTACT to the real operator contact. Schedule
`python manage.py prune_history --dry-run` for review, then schedule the normal
command daily using an operator-managed scheduler. Existing private-object
cleanup continues through `process_storage_deletions` and startup retries.

## Verification evidence

- Full native PostgreSQL suite: **218 tests, OK, no skips**, 9.482 seconds.
  [Captured output](original-parity/test-results.txt).
- Theme regression suite: **8 tests passed**: first-click switching from both
  system themes, persistence, blocked storage, invalid preferences, device-theme
  changes, cross-tab synchronization and head-script initialization.
- Browser: isolated headless Brave against a fresh disposable local PostgreSQL
  preview, 1440-pixel desktop and 390-pixel mobile. Nine recorded journeys
  passed with **zero JavaScript errors**. [Results](original-parity/browser-results.json).
- Actual file upload/download bytes matched. Both role dashboards, direct role
  denial, live cross-session chat, avatars/profile save, saved files/CSV,
  notifications, mobile menu/Escape and custom 404 were exercised.
- Existing-account upgrade and root-file migration tests preserve account/file
  identities, ownership and private storage keys. Existing sessions/accounts
  are preserved according to the new verification compatibility rule.
- Django system checks, migration drift checks, Python dependency checks and
  `git diff --check` pass. Production checks pass at ERROR level and compressed
  manifest static collection succeeds with offline storage placeholders. The
  existing optional HSTS subdomain/preload warnings remain operator decisions.

Screenshots contain fictional local demo data:
[light desktop](original-parity/light-desktop.png),
[dark desktop](original-parity/dark-desktop.png),
[portrait settings](original-parity/portrait-settings.png),
[light mobile menu](original-parity/light-mobile-navigation.png),
[dark mobile](original-parity/dark-mobile.png).

## Branches and owner-operated PR order

Each work branch was created from local `develop`. Every feature, hardening
change, styling change and follow-up fix has its own commit. See the
[implementation commit list](original-parity/commits.txt). Integration into
`develop` must happen through GitHub PRs. Local `develop` has been restored to
`origin/develop`; the earlier local integration history is preserved on
`backup/original-feature-integration-20261206`. All implementation commits
remain on their retained work branches. GitHub writes and deployment remain
with the owner, and no agent commits were made on `main`.

Publish the branches below and merge their PRs into remote `develop` in this
order. Use **Create a merge commit**, keeping the separate commits and branches.
Later branches include prerequisite local integration history. Merge earlier
work PRs before later ones so their diffs contain only the remaining work.

| Order | Work branch | PR base |
| --- | --- | --- |
| 1 | `fix/theme-toggle` | `develop` |
| 2 | `fix/original-account-features` | `develop` |
| 3 | `fix/original-vault-features` | `develop` |
| 4 | `fix/original-workspace-features` | `develop` |
| 5 | `fix/light-navigation` | `develop` |
| 6 | `hardening/original-operational-controls` | `develop` |
| 7 | `fix/navigation-profile-contrast` | `develop` |
| 8 | `fix/original-parity-followups` | `develop` |
| 9 | `test/original-feature-parity` | `develop` |
| 10 | `fix/sdd-chat-retention` | `develop` |
| 11 | `hardening/sdd-storage-keys` | `develop` |
| 12 | `test/sdd-compatibility` | `develop` |

Publish the work branches only; do not push local integration commits directly
to `develop`. Update local `develop` from `origin/develop` after its GitHub PRs
merge. After all work PRs pass checks and merge, create a separate release PR with
**base `main`, compare `develop`**. Render deploys `main` through the existing
build/start scripts. Startup applies the additive migrations; original records
are not replaced. Configure and verify hosted email before accepting new
registrations. Confirm hosted Admin/Member journeys and Supabase persistence
after the owner-operated release; local checks do not establish hosted delivery
or storage acceptance.
