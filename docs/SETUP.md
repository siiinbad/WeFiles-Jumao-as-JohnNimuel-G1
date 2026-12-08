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

New public registrations require email verification and Admin approval.
Local verification/recovery emails appear in the Django console with local
settings. Bootstrap an Admin from a registered account as described in the
README. Django workspace Admin roles are separate from staff/superuser flags.

## Send verification emails to an inbox

Supabase PostgreSQL and Storage do not send this app's verification messages.
Accounts and confirmation tokens use Django Auth, not Supabase Auth.
The default local console backend prints links in the Django terminal.

For real email, configure an SMTP provider and verify its sender. A compatible
example is Brevo on port 2525. In the ignored local .env, enable:

~~~dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp-relay.brevo.com
EMAIL_PORT=2525
EMAIL_HOST_USER=YOUR_SMTP_LOGIN
EMAIL_HOST_PASSWORD=YOUR_SMTP_KEY
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=WeFiles <YOUR_VERIFIED_SENDER_EMAIL>
SITE_URL=http://127.0.0.1:8000
~~~

Replace placeholders privately; use the provider's SMTP key, not an API key.
Restart Django after changing .env. Run Django's existing diagnostic command
with an inbox you control:

~~~text
python manage.py sendtestemail YOUR_OWN_EMAIL_ADDRESS
~~~

For Render, enter the same SMTP values in its Environment settings and set
SITE_URL=https://we-files.onrender.com. Save/redeploy there. Do not copy the local
SITE_URL or enable production DEBUG. Then use Resend verification and inspect
inbox/spam. SMTP acceptance is not proof of inbox delivery; inspect the
provider's transactional logs for delivery/bounce status.

See [Render email setup](RENDER_DEPLOYMENT.md#email-provider-setup) for the
provider steps and hosting-port restrictions. Credentials stay out of Git/chat.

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

See .env.example for the supported SMTP email settings. Keep .env ignored.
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
A passing PostgreSQL test does not prove S3/email delivery.

See [verification](VERIFICATION.md) for recorded results and repeatable
acceptance checks. See [report generation](REPORT_GENERATION.md) for optional
documentation dependencies.
