# Setup and environment

Run commands from the repository root containing manage.py. The
[project README](../README.md#local-setup-windows-linux-or-macos) has the complete
Windows, Linux and macOS setup with native PostgreSQL. No Docker or Podman is
needed.

The deployed app is https://we-files.onrender.com/. Render uses main;
develop integrates reviewed work before a release PR.

## Local development

1. Install the Python version in .python-version and native PostgreSQL.
2. Create a dedicated local database/login using the README commands. The local
   login needs CREATEDB for Django's separate test database.
3. Create/activate .venv and install requirements.txt.
4. Copy .env.example to .env, then configure a random SECRET_KEY of at least
   50 characters, local PostgreSQL DATABASE_URL, DJANGO_DEBUG=True and
   PRIVATE_STORAGE_BACKEND=local.
5. Apply migrations and start Django:

~~~text
python manage.py migrate
python manage.py runserver
~~~

Keep PostgreSQL running for later sessions. Do not recreate the database, .env
or account each time. Local uploads go to the ignored private media directory.
They are served only after Django authorization.

New public registrations provide a contact email and require Admin approval.
Bootstrap an Admin from a registered account as described in the README.
Django workspace Admin roles are separate from staff/superuser flags.

## Admin-managed accounts and passwords

Email is required, validated and unique. It remains a contact address and can
also be used to sign in. WeFiles does not send verification or recovery emails;
no SMTP provider or Supabase Auth configuration is needed.

1. Register with a username, contact email and password. New Members stay Pending.
2. An approved Admin opens **Manage accounts**, reviews the account and approves it.
3. For password help, the user contacts their workspace Admin.
4. The Admin selects **Change password** for that account, enters the new password
   twice, confirms their own current Admin password and confirms the change.
5. The Admin contacts the user manually at the email shown on the account.
   WeFiles does not send that message or show stored passwords.

A successful change signs out existing sessions. If an Admin changes their own
password, their current session stays signed in. Changing a password never
approves or reactivates an account. Profile contact-email edits take effect
immediately and do not change role or approval.

Maintenance staff/superuser passwords remain operator-managed. If the only
Admin is locked out, the operator can run this against the intended app database:

~~~text
python manage.py changepassword USERNAME
~~~

Deploying this change requires `python manage.py migrate`. Migration 0006 removes
verification metadata while preserving the current email, password hash,
profile, approval status and files. An old unconfirmed pending email is discarded;
users can edit their current contact email after sign-in. Old verification and
self-service recovery URLs return the custom 404 page.

## Environment reference

| Variable | Purpose |
| --- | --- |
| SECRET_KEY | Random secret of at least 50 characters; never commit the real value |
| DJANGO_DEBUG | True locally; False on Render |
| DATABASE_URL | PostgreSQL connection; hosted session pooler or local native database |
| ALLOWED_HOSTS | Explicit hosts; Render hostname is added automatically |
| CSRF_TRUSTED_ORIGINS | HTTPS origins; Render origin is added automatically |
| TRUST_PROXY | True only behind the trusted production proxy |
| PRIVATE_STORAGE_BACKEND | local with debug; supabase in production |
| PRIVATE_MEDIA_ROOT | Optional local private upload directory |
| SUPABASE_S3_ENDPOINT_URL | HTTPS S3 endpoint from Supabase |
| SUPABASE_S3_REGION | Storage region |
| SUPABASE_S3_ACCESS_KEY_ID | Server-only S3 access key |
| SUPABASE_S3_SECRET_ACCESS_KEY | Server-only S3 secret |
| SUPABASE_STORAGE_BUCKET | Existing private bucket |
| TEST_DATABASE_URL | Optional separate disposable PostgreSQL test connection |
| ALLOW_DISPOSABLE_SUPABASE_TESTS | yes only for an explicitly disposable Supabase test project |

Keep .env ignored. Account contact emails require no mail-provider settings.
Production refuses debug-only local storage. No SQLite fallback exists.

## Hosted PostgreSQL and private storage

Use [Render deployment](RENDER_DEPLOYMENT.md) for the complete production steps.
Django owns accounts, sessions and schema migrations. Do not use Supabase Auth
to create an application Admin or import the original separate system's SQL.

Copy the Supabase **Connect -> Session pooler** URL on port 5432, URL-encoding
the password. Remote PostgreSQL uses SSL. Transaction pooler port 6543 is also
handled with persistent connections and server-side cursors disabled.

The Django server enforces roles and record ownership. Disable the Supabase
Data API if unused, or exclude/restrict access to the Django schema. Django IDs
are not Supabase Auth user IDs.

Use a private bucket with capacity for the app's 50 MiB maximum, subject to
provider/global limits. Copy the real endpoint, region, bucket and S3 key pair
to server environment variables. These privileged credentials must never reach
browser code. Downloads/previews stream through Django; no public object URL
is generated. Local objects are not automatically copied to Supabase.

## Tests

With local PostgreSQL running and the virtual environment active:

~~~text
python manage.py test
~~~

The command selects config.test_settings automatically, stores test bytes
temporarily and creates/drops a separate test_<database> database. Leave
TEST_DATABASE_URL blank to use this local behavior. A stale explicit test URL
takes precedence; correct it instead of pointing tests at production.

For a dedicated disposable Supabase test project only, set its different URL
as TEST_DATABASE_URL and explicitly opt in:

~~~text
ALLOW_DISPOSABLE_SUPABASE_TESTS=yes
python manage.py test --settings=config.test_settings --keepdb --parallel 1
~~~

Set the variable through your shell or .env. This mode reuses and flushes that
disposable project's tables. Never use the deployed application project.
A passing PostgreSQL test does not prove hosted S3 access.

See [verification](VERIFICATION.md) for recorded results and repeatable
acceptance checks. See [report generation](REPORT_GENERATION.md) for optional
documentation dependencies.
