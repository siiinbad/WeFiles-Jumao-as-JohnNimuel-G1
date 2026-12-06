# SDD compatibility review

Reviewed **December 7, 2026**, against the supplied **Jumao-as-John_Nimuel-SDD 1.pdf**,
version 0.1, October 7, 2026, Draft (14 PDF pages). The source was recovered from
the moved Downloads document folder, extracted in full, and the file/chat data
dictionary was also inspected visually. Source SHA-256:
`e132a3ba350b24d5ddd1cd90f78e68432553dcf35c52cd867daabbe35d09ce41`.

## Result

The restored account, file, folder, group chat and Admin workflows preserve the
SDD's core behavior. Two conflicts found in this review are corrected locally:

- Account erasure no longer deletes group messages to bypass the sender's
  protected ForeignKey. Accounts with chat history must be deactivated by an
  Admin. The service rejects deletion before transferring folders, deleting
  uploads or changing audit attribution. The confirmation screen and privacy
  information explain this restriction.
- File storage keys now have database uniqueness and nonempty constraints.
  Two metadata records cannot share one storage object. The migration preserves
  valid existing IDs, names, ownership and keys, and stops without changing
  records or objects if it encounters blank or duplicate legacy keys.

This is a behavioral mapping to the existing Django implementation. It is not
a claim that every column/type in the SDD's illustrative schema is reproduced,
or that hosted configuration has been verified by this local review.

## Core features

| SDD feature | Result in the current submission | Evidence |
| --- | --- | --- |
| F-01 Authentication | Registration, username/email login, password recovery/change and POST logout. Protected content requires an active, approved account; new public registrations also require email verification. | `accounts/tests/test_registration.py`, `test_database.py`, `test_recovery.py`, `test_verification.py` |
| F-02 Approval | New accounts are Pending Members; Admins approve, reject, deactivate and reactivate. | `accounts/tests/test_approval.py` |
| F-03 Roles | Admin/Member permissions checked in views and mutation services; Members cannot change their role/status. Self-demotion requires another approved Admin; self-deactivation and removal of the last Admin are blocked. | `accounts/tests/test_approval.py`, `test_self_role.py`, `test_approval_concurrency.py` |
| F-04 Profile | Own profile fields, names and portrait selection; privileged fields cannot be submitted through the profile form. | `accounts/tests/test_profiles.py`, `test_avatars.py`, `test_approval.py` |
| F-05 Upload | A folder and authenticated uploader are required. Original name, MIME, size and opaque stored filename/path are retained; positive size and upload/quota limits enforced. | `vault/tests_folders_required.py`, `tests_metadata.py`, `tests_storage_keys.py`, `workspace/tests_quota_concurrency.py` |
| F-06 Download | Private content is scoped to uploader/Admin; approved members may download explicitly shared content. No public storage URL is generated. | `vault/tests_database.py`, `tests_sharing.py`, `tests_deployment.py` |
| F-07 Delete | Only uploader/Admin, confirmed POST; metadata deletion queues durable object cleanup. A nonempty folder cannot be deleted. | `vault/tests_database.py`, `tests_hardening.py`, `tests_commands.py`, `tests_folders_required.py` |
| F-08 Preview | Authenticated supported image and escaped text previews, with download fallback for other formats. | `vault/tests_previews.py` |
| F-09 Folders | Nested folders, rename/move and deletion; self-parent/cycle/depth checks; existing folders remain private. | `vault/tests_database.py`, `tests_sharing.py`, `tests_hardening.py` |
| F-10 Search/filter | Name/original name/description, type/uploader/access/folder filters, deterministic sorting and pagination. Saved files and filtered CSV retain the same visibility rules. | `vault/tests_filters.py`, `tests_favorites.py`, `tests_exports.py`, `tests_folder_pages.py` |
| F-11 Group chat | One shared, persistent, approved-member conversation with polling and paginated history. No file, folder or recipient relation. Sender attribution survives deactivation. | `workspace/tests_chat.py`, `accounts/tests/test_erasure.py`, `test_sdd_compatibility.py` |
| F-12 Admin dashboard | Account/approval totals, file and tracked-storage information, quota and recent activity. Member dashboard stays role scoped. | `workspace/tests_dashboard.py`, `tests_conversation_preview.py`, `accounts/tests/test_roles.py` |
| F-13 Activity | User, file, folder, chat and administrative actions logged with actor attribution; Admin-only searchable log. | `workspace/tests_activity.py` |
| F-14 Sessions | Django database sessions, expiry and session-version revocation. Restored endpoints also deny expired, revoked, unapproved and unverified sessions. | `accounts/tests/test_sdd_compatibility.py`, `test_approval.py`, `test_sessions.py` |
| F-15 Configuration | Admin-only validated upload and workspace quota settings with atomic saves, stale-form checks and concurrent quota enforcement. | `workspace/tests_settings.py`, `tests_quota_concurrency.py` |

## Business rules

| SDD rules | Enforcement and regression coverage |
| --- | --- |
| BR-01 unique email; BR-02 valid role | Case-insensitive database email uniqueness, role choices/check constraint, registration validation. `accounts/models.py`, `accounts/tests/test_database.py`, `test_approval.py`. |
| BR-03 Pending registration; BR-04 Admin account decisions; BR-05 approved access; BR-06 no Member privilege changes | Registration assigns fixed defaults; guarded views and freshly authorized services. Tests also forge role/status/profile fields and deny forced sessions. `accounts/tests/test_approval.py`, `test_sdd_compatibility.py`. |
| BR-07 one uploader; BR-08 one required folder with restricted deletion | Non-null ForeignKeys, folder RESTRICT and upload-service checks; legacy root files safely migrated. `vault/tests_folders_required.py`. |
| BR-09 uploader/Admin deletion | Scoped records, locked authorization and confirmed POST. Shared readers do not receive edit/delete permission. `vault/tests_database.py`, `tests_sharing.py`, `tests_hardening.py`. |
| BR-10 upload metadata; BR-11 nonnegative/bounded size | Original metadata retained, unique nonempty object key, positive size (stricter than nonnegative), configured maximum and quota. `vault/tests_metadata.py`, `tests_storage_keys.py`, `workspace/tests_settings.py`, `tests_quota_concurrency.py`. |
| BR-12 optional parent; BR-13 no folder cycles | Nullable single parent, self-parent database constraint, service validation of ancestors/descendants. `vault/models.py`, `vault/tests_database.py`, `tests_hardening.py`. |
| BR-14 approved chat sender; BR-15 one sender/nonempty content; BR-16 one independent group conversation | Approved-account service checks, non-null protected sender, nonempty/length checks and no file/folder/recipient links. Erasure cannot bypass sender protection. `workspace/tests_chat.py`, `accounts/tests/test_erasure.py`. |
| BR-17 important actions logged; BR-18 responsible actor | Structured activities reference the authenticated actor, SET_NULL when deletion is permitted. `workspace/tests_activity.py`, `workspace/models.py`. |
| BR-19 Admin-only settings | View and service checks, atomic validated changes. `workspace/tests_settings.py`. |
| BR-20 unique expiring sessions; BR-21 expired/revoked access denied | Django session primary key/expiry, HMAC authentication hash including session version. New tests cover 13 protected read/write endpoints. `accounts/tests/test_sdd_compatibility.py`. |
| BR-22 no anonymous public files | Login, approval and visibility checks for detail/download/preview; private storage configuration. `vault/tests_requests.py`, `tests_deployment.py`, `tests_sharing.py`. |

## Intentional mappings and scope

- Existing UUID file/folder IDs and Django user/session tables are retained.
  Django session authentication and expiry implement the SDD's session behavior
  rather than introducing a second token/session system.
- Admin/Member values are stored as lowercase choices. Typed singleton settings
  replace arbitrary key/value text; the activity log records the updating Admin.
- Private folder namespaces and explicit sharing are the previously approved
  access extension. Existing records are private by default. Folder-parent
  PROTECT is stricter than the illustrative CASCADE: contents must be handled
  explicitly rather than removed incidentally.
- `blob` is the generated stored filename and private object location; a second
  redundant `stored_name` field is unnecessary. The implementation rejects empty
  uploads. MIME metadata is recorded, while supported inline previews validate
  actual image content or escape text.
- Checksums are a **Could Have** in the SDD and are not implemented. The
  illustrative `is_encrypted` column is not reproduced, and this review does not
  establish encryption at rest. Provider security configuration needs separate
  hosted verification; an application flag would not prove encryption.
- Email recovery/verification, avatars, saved files, notifications and CSV are
  restored supporting workflows. They keep core ownership and role restrictions.
  There are no public sharing links, direct messages, voice/video calls,
  collaborative editing, multiple tenants or native/sync clients.
- The branding/theme changes affect presentation. Light navigation uses pale
  logo green; dark navigation remains neutral charcoal.

## Verification

With the local native PostgreSQL test instance running, from the directory
containing `manage.py`:

```bash
python manage.py test
node scripts/test_theme.cjs
```

- **228 Django tests passed, no skips**, 14.101 seconds.
  [Full output](sdd-review/test-results.txt).
- **8 theme tests passed**. [Output](sdd-review/theme-test-results.txt).
- Django system checks, migration drift checks and `git diff --check` pass.
- The new migration is exercised against valid legacy data and blank/duplicate
  legacy keys. Tests verify that invalid data is left untouched and valid record
  identities/keys survive the upgrade.
- Existing desktop/mobile browser evidence from December 6 remains in
  [the original-feature review](ORIGINAL_FEATURE_PARITY.md). This review does
  not claim a new browser capture or a new hosted deployment.

Tests use an isolated local PostgreSQL test database and temporary local file
storage. No hosted Supabase records/accounts/objects were changed. Authenticated
Render/Supabase upload, download, deletion, email and provider encryption remain
owner-operated acceptance checks.

## Branches and PR precedence

No direct commits or local integration merges were made on `develop` or `main`.
Each branch was created from `develop`, then advanced to its prerequisite work
branch before making its own changes. Their PRs depend on the previous feature
restoration branches, so merge the remaining PRs in
[the existing order](ORIGINAL_FEATURE_PARITY.md#branches-and-owner-operated-pr-order)
first. Skip any PR already merged on GitHub.

Then use **Create a merge commit** and retain all branches:

| Order | Branch | Separate commit | PR base |
| --- | --- | --- | --- |
| 10 | `fix/sdd-chat-retention` | `ac361c5` - preserve chat senders during erasure | `develop` |
| 11 | `hardening/sdd-storage-keys` | `0f3b4ff` - unique/nonempty private object keys | `develop` |
| 12 | `test/sdd-compatibility` | `8ef14cd` - approval, expiry, revocation and chat retention checks; separate documentation commit follows | `develop` |

After these PRs merge and checks pass, create the release PR with **base `main`,
compare `develop`**. Render deploys `main`. Pushes, PRs, merges and deployment
remain with the owner.

Deployment applies `vault.0006_storage_key_integrity` with the normal migrate
step. If it reports blank/duplicate keys, review the original records and actual
storage objects before proceeding; do not invent new paths, delete records or
disable the constraints simply to pass migration. This change does not repair
invalid hosted records automatically.
