# SDD core feature completion

**Current review: December 7, 2026.** See the
[SDD compatibility review](SDD_COMPATIBILITY_REVIEW.md) for all 15 features,
22 business rules, schema mappings, 228 passing Django tests and PR precedence.
The original completion/verification history below is retained as a dated
baseline. Account erasure preserves protected chat senders, and private storage
keys now have unique/nonempty database constraints.

This follow-up implements the missing core workflows from the supplied WeFiles
SDD, using the supplied green/yellow SVG branding. It is prepared on the local
`fix/sdd-core-completion` branch. Features, fixes and UI/documentation updates
are kept in separate commits. GitHub pushes, PRs and hosted deployment remain
owner-operated.

## Feature mapping

| SDD feature | Current behavior | Main evidence |
| --- | --- | --- |
| F-01 Authentication | Registration, password login and POST logout; protected resources require an approved, active account. | `accounts/tests/test_database.py`, `test_sessions.py`, `test_approval.py` |
| F-02 Approval | New registrations are Pending Members. Admins approve, reject, deactivate and reactivate accounts. | `accounts/tests/test_approval.py` |
| F-03 Roles | Admin/Member checks in views and services; access changes revoke existing sessions. Self-demotion requires another approved Admin; self-deactivation and maintenance-account edits are blocked. | `accounts/tests/test_approval.py`, `test_self_role.py`, `test_approval_concurrency.py` |
| F-04 Profile | A user edits only their own permitted profile fields. Role and account status are read-only. | `accounts/tests/test_profiles.py`, `test_database.py` |
| F-05 Upload | Every file requires a folder. Uploader, original filename, stored key, MIME metadata and size are retained. | `vault/tests_folders_required.py`, `tests_metadata.py`, `tests_database.py` |
| F-06 Download | Authenticated attachment downloads, scoped to private ownership or explicit shared access. | `vault/tests_database.py`, `tests_sharing.py` |
| F-07 Deletion | Only uploader/Admin may delete a file; POST confirmation and durable storage cleanup remain enforced. | `vault/tests_database.py`, `tests_hardening.py`, `tests_commands.py` |
| F-08 Preview | Authenticated image and escaped text previews, with format/size checks and download fallback. | `vault/tests_previews.py` |
| F-09 Folders | Nested folders, rename/move, private/shared access, cycle/depth checks, and confirmed empty-folder deletion. | `vault/tests_database.py`, `tests_sharing.py` |
| F-10 Search/filter | Name, original name and description search; type, uploader and access filters; stable sorting and 25-file pages. | `vault/tests_filters.py`, `tests_requests.py` |
| F-11 Group chat | One persistent conversation for approved accounts, automatic updates and paginated history, independent of files/folders. | `workspace/tests_chat.py` |
| F-12 Admin dashboard | Accounts, approvals, file totals, tracked storage, app quota, recent activity and management links. | `workspace/tests_dashboard.py` |
| F-13 Activity | Registration, sign-in/out, profile/access changes, file/folder mutations, downloads/previews, chat and settings are recorded. Admin-only filterable log. | `workspace/tests_activity.py` |
| F-14 Sessions | Django database sessions, CSRF, approval checks, session-version revocation and fresh authorization after write locks. | `accounts/tests/test_approval.py`, `vault/tests_hardening.py` |
| F-15 Configuration | Admin-only per-file upload limits and optional workspace storage quota, with confirmation, stale-form protection and database constraints. | `workspace/tests_settings.py`, `tests_quota_concurrency.py` |

## Private and shared access

Existing folders and migrated files stay **Private**. A folder owner may explicitly
choose **Shared with approved members** when creating an empty folder. Approved
members may read/download shared files and upload to shared folders; uploads
always retain the signed-in uploader as owner. Reading a shared file does not
grant edit/delete rights: those remain with the uploader and Admins. Folder
editing remains with its owner and Admins.

Only empty folders may change sharing, and a folder and its parent must have the
same sharing setting. Move files to a newly created shared folder when you want
to share existing content. Shared access is an application permission: keep the
Supabase Storage bucket private.

## Upgrade and data preservation

Install the updated `requirements.txt`, including Pillow, and run:

```text
python manage.py migrate
```

`vault.0002_require_file_folder` moves legacy root uploads into a private
**Imported files** folder for each owner before requiring the folder ForeignKey.
It retains file IDs, owners and storage keys; uploaded bytes are not moved.
`vault.0003_original_file_metadata` captures the best filename currently available
for legacy records. An original filename lost to a rename before this update
cannot be reconstructed; future renames preserve it.
`vault.0004_folder_visibility_and_more` defaults existing folders to Private.
Workspace migrations add activity, chat and typed system settings.

`vault.0006_storage_key_integrity` adds unique/nonempty storage keys without
renaming objects. It stops before changing data when legacy blank/duplicate
keys require operator review; see the current review's upgrade guidance.

New registrations still need approval. Bootstrap the first workspace Admin with
`python manage.py promote_workspace_admin USERNAME`, then use **Manage accounts**.
This command does not grant Django maintenance staff privileges.

## Supported previews

PNG, JPEG, GIF and WebP previews validate actual image content using Pillow,
with a 10 MiB file limit and 25-million-pixel ceiling. Inline MIME types are
server-detected. SVG/HTML and other active formats are not served as inline
previews. TXT, Markdown, CSV, log and JSON previews escape markup and display
at most 64 KiB. Unsupported formats, including PDFs and Office documents, use
the original-file download path.

## Chat behavior

Group chat stores messages in PostgreSQL and checks for new messages through
authenticated HTTP polling every three seconds. This works with the existing
WSGI/Render startup and needs no extra messaging service. Each history page
contains up to 50 messages; each update returns at most 100. The live page keeps
up to 200 rendered messages, while older messages remain in database history.
JavaScript-disabled users can send messages and refresh the conversation.

Messages are plain text, limited to 4,000 characters. A per-user submission UUID
prevents duplicate posts; each sender may send at most 30 new messages per
minute. Message IDs travel as strings in updates to preserve bigint precision.
Chat has no recipient, file or folder relationship. Message senders use PROTECT
so account deletion cannot erase conversation attribution; use account deactivation
for departed members.

## Storage policy

An Admin may choose a maximum upload size from 1–50 MiB, within the server's hard
ceiling, and an optional total app quota in MiB. No additional total quota applies
until configured. Quota checks serialize uploads with a locked settings row so
simultaneous requests cannot overrun the policy. Limits cannot be reduced below
current tracked file usage.

The dashboard shows tracked file bytes and remaining **app quota**. The storage
provider's actual allocation remains separate and can include objects awaiting
cleanup. No provider capacity or encryption-at-rest guarantee is inferred from
these counters.

## Schema compatibility

The existing Django schema and UUID file/folder URLs are preserved. Admin/Member
roles keep their existing lowercase stored values; approval statuses match the
SDD's uppercase choices. Structured settings fields provide validated limits
rather than arbitrary text values. These are implementation mappings to the SDD's
behavior, rather than a replacement of the repository with its illustrative SQL
schema.

## Verification and remaining evidence

The core-completion baseline passed **176 tests, with no skips**. The latest
PD3 checklist follow-up passes **182 tests** with the saved local environment;
see [current output](pd3/checklist-test-results.txt). The original
[core-completion run](sdd-core-test-results.txt) and [UI reference](UI_REFERENCE.md)
remain available. Tests cover
real migrations with legacy data, private/shared authorization, invalid inputs,
CSRF, read-only GET behavior, duplicate submissions, stale sessions, storage
failures and concurrent quota changes/uploads.

The browser bridge remains unavailable. An authorized headless Brave session
captured real desktop validation, Member/Admin access denial and the hosted
custom 404; these images and the full test-output browser capture are embedded
in the completed PD3 report. Comprehensive mobile, live chat and keyboard review
remain separate from these scoped checks. The report records verified merged
GitHub PRs and public Render HTTPS/health/access checks. Authenticated hosted
Supabase storage acceptance remains open.
No section of the supplied report template has been removed.

## Separate implementation commits

| Commit | Change |
| --- | --- |
| `574203d` | Activity logging and Admin log view |
| `b35e173` | Required folders and legacy root-upload migration |
| `75ab37a` | Original filenames and upload metadata |
| `34e3273` | Explicit shared folders and permission guards |
| `0d6b4db` | Authenticated image/text previews |
| `4f5c4af` | Filters, sorting and pagination |
| `53e4de3` | Workspace/session cache-header fix |
| `749c996` | Persistent group chat and live updates |
| `17c640f` | Admin limits and concurrent storage quotas |
| `4f225d9` | Fresh authorization and consistent account row locks |
| `0144002` | Admin dashboard activity/storage integration |
| `b10b5d1` | Branded workflow UI and accessibility labels |

Documentation and rollout updates follow in their own commits. These are local
commits, not merged GitHub PRs.


Local HTTP acceptance also passed using normal Django settings and local demo
accounts: login/logout, health, private/shared uploads, original metadata,
text/PNG previews, downloads, blocked unauthorized edits, chat update JSON and
Admin pages. See the captured [HTTP results](sdd-core-http-results.txt). These
checks exercised HTTP and templates; they do not establish browser JavaScript,
visual layout or hosted acceptance.
