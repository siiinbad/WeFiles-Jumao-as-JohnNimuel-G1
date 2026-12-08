# WeFiles - Project Development 3

PD3 hardens the existing private file vault and standard account features.
It adds regression coverage and safer access, validation, and deletion handling,
including the SDD's approval, file sharing, chat, activity and configuration workflows.
GitHub changes remain owner-operated. The app is deployed at
https://we-files.onrender.com from main, with Supabase PostgreSQL and private
Storage. See the [documentation index](docs/README.md) for final reports,
setup/deployment guidance and dated verification evidence.

## Hosted test accounts

Sign in at **https://we-files.onrender.com/accounts/login/**.
These existing assessment accounts were provided by the owner on December 8,
2026; the passwords below are dedicated test passwords.

| Role | Username | Test password |
| --- | --- | --- |
| Admin | `test-account` | `test123456789` |
| Member | `memtest_user` | `member@12345` |

The owner confirms both roles and demonstration data are ready. Members can
demonstrate files, folders and group chat. Admins can also demonstrate account
approval, password changes, activity and workspace settings. Account email is
kept for manual Admin contact; WeFiles sends no verification or recovery email.

## Original WeFiles feature restoration

The submission includes Admin-managed password changes, contact email,
email or username sign-in, display names, 30 portrait avatars, editable usernames,
confirmed account deletion, member search/filters, safe Admin self-role changes,
saved files, filtered CSV export, folder pagination, notifications/unread counts,
dashboard chat previews, local demo seeding, authentication throttles, history
retention, privacy information, and separate liveness/readiness endpoints.

The theme button changes light/dark on every click. Account settings also offer
the device theme. The light header is white and the sidebar uses a pale
logo-green tint; dark mode stays charcoal. On desktop, **Minimize sidebar**
switches navigation to an icon rail and **Expand sidebar** restores the labels.
The preference is saved in your browser; mobile navigation keeps its drawer.
Existing private files remain private.

On desktop, **Group chat** opens a floating window while you browse the workspace.
**Minimize chat** retains an unsent draft on the current page and pauses updates;
**Open full chat** opens the existing conversation history. Mobile keeps the
full chat page. The window uses the same conversation and account permissions.

**Sign out** asks for confirmation. **Cancel** or Escape keeps you on the
current page. Browsers without JavaScript use a confirmation page instead.

Account settings show the current avatar. **Change avatar** opens the scrollable
portrait gallery; **Hide avatars** closes it. Choose a portrait and use
**Save changes** to apply it. The gallery also works without JavaScript.

The updated [SDD](docs/WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf) describes the
implemented features and database schema. The recorded application suite passes
**263 Django tests** in the local work tree; theme/navigation checks and dated hosted/browser evidence
are in [verification](docs/VERIFICATION.md).

## Core features

Approved members use **Files** to organize private folders, access explicitly
shared group folders, upload into a required folder, preview supported files,
search/filter/sort results, download originals, edit their uploads and confirm
deletion. Admins use **All files** to manage records across accounts. Every upload
retains its uploader, original filename, private storage key, MIME metadata and
size; renaming the display name preserves the original metadata.

Folders default to Private. **Shared with approved members** allows group reads
and uploads while edit/delete remains limited to the uploader and Admins. Only
empty folders may change sharing. Folder trees retain owner, scope, uniqueness,
cycle and depth validation. Existing root uploads migrate into each owner's
private **Imported files** folder without moving stored bytes.

**Group chat** provides a shared conversation and persistent history with automatic
updates. **Activity log** lets Admins review important account/file/system actions.
**Workspace settings** controls the per-file upload limit (up to 50 MiB) and an
optional total storage quota, enforced atomically across concurrent uploads.
The Admin dashboard links these controls and shows storage and recent activity.

Previews support validated PNG/JPEG/GIF/WebP images and escaped text from TXT,
Markdown, CSV, logs and JSON. Other formats use original-file downloads. Image
previews are limited to 10 MiB/25 million pixels; text previews show 64 KiB.
Search includes names, original filenames and descriptions, with type/uploader/
access filters, stable sorting and 25-file pages.

PostgreSQL stores accounts, sessions, file metadata, activity, messages, settings
and deletion jobs. Production bytes stay in a private Supabase Storage bucket;
Django applies sharing permissions without public links. Local filesystem storage
is allowed only in debug mode. There is no SQLite fallback.

Registration, login/POST logout, Admin/Member dashboards and own profile editing
remain included. New registrations provide a contact email and start as **Pending**
Members until an Admin approves them through **Manage accounts**
(`/accounts/manage/`). Email verification and self-service password recovery are
removed. Admins use **Change password** beside an account, confirm their own
current password and set a validated new password twice. Existing sessions are
revoked; the Admin contacts the user manually at the stored email. WeFiles sends
no automatic account email and needs no SMTP provider. Password changes preserve
role/approval; role/status changes revoke sessions and retain files. Members cannot change access fields. Workspace Admin
roles remain separate from Django maintenance staff permissions.

The interface uses the supplied WeFiles SVG, a white light header, pale
logo-green sidebar, neutral charcoal dark mode and responsive navigation.
The [SDD](docs/WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf) maps all 15 core features
and 23 business rules, including limits, schema constraints and future work.

## Local setup (Windows, Linux, or macOS)

Run this checkout with Python and a native PostgreSQL installation. The steps
below use the files already in this repository; no Docker, Podman, Supabase
account, or downloaded project helper scripts are required.

### Windows (Command Prompt)

1. Install **Python 3.14** from [python.org](https://www.python.org/downloads/)
   and **PostgreSQL 17** from the [Windows installer](https://www.postgresql.org/download/windows/).
   Keep PostgreSQL's default port (`5432`) and remember the `postgres` password.

2. Open **SQL Shell (psql)** from the Start menu. Press Enter to accept the
   default server, database, port, and username, then enter the `postgres`
   password. Run this once to create the app's database:

   ```sql
   CREATE ROLE wefiles LOGIN CREATEDB;
   SET password_encryption = 'scram-sha-256';
   \password wefiles
   CREATE DATABASE wefiles OWNER wefiles;
   \q
   ```

   When `\password` asks, choose a password for `wefiles`. Save it for step 4.
   `CREATEDB` lets this local development login create Django's test database;
   do not grant it to a production application login.
   Use a new database for this checkout, separate from older WeFiles projects.

3. Open **Command Prompt** in the project folder (where `manage.py` is), then run:

   ```bat
   py -3.14 -m venv .venv
   .venv\Scripts\activate.bat
   python -m pip install -r requirements.txt
   if not exist .env copy .env.example .env
   python -c "import secrets; print(secrets.token_urlsafe(64))"
   notepad .env
   ```

4. In Notepad, update these values and save. Use the secret printed above and
   the `wefiles` password you chose in step 2:

   ```dotenv
   SECRET_KEY=PASTE_THE_GENERATED_SECRET_HERE
   DJANGO_DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   DATABASE_URL=postgresql://wefiles:YOUR_PASSWORD@127.0.0.1:5432/wefiles
   PRIVATE_STORAGE_BACKEND=local
   ```

   URL-encode special characters in the database password, such as `@` as `%40`.
   Leave the other settings as provided in `.env.example`.

5. Back in the same Command Prompt, start the app:

   ```bat
   python manage.py migrate
   python manage.py runserver
   ```

   Open **http://127.0.0.1:8000/** and register an account. Press **Ctrl+C** to stop.
   Registration starts as Pending. To approve and activate your first Admin, stop the server and run
   `python manage.py promote_workspace_admin USERNAME`, then start it again.
   Sign in as that Admin and use **Manage accounts** to approve other users.

**Next time**, open Command Prompt in the project folder and run:

```bat
.venv\Scripts\activate.bat
python manage.py runserver
```

If the database connection is refused, open **Services** from the Start menu
and start the PostgreSQL service. Keep your existing `.env` and database when
restarting. After pulling updates, reinstall dependencies if they changed and
run `python manage.py migrate` before starting the app.

### Linux / macOS

#### 1. Install the prerequisites

- **Python 3.14** with pip and venv. The exact version is recorded in
  [`.python-version`](.python-version) (currently `3.14.10`). Install it through
  [Python's downloads](https://www.python.org/downloads/) or your version manager.
  On Linux, install the matching venv package if creating the virtual environment
  reports that `ensurepip` is missing.
- **Native PostgreSQL server and tools**, using the instructions below.
  The macOS example uses PostgreSQL 17; Linux can use a supported distribution
  version (14 or later). This project has no SQLite fallback.
- Open a terminal in the repository folder containing `manage.py`.

##### Ubuntu / Debian

Install the native packages and start the service:

```bash
sudo apt update
sudo apt install postgresql postgresql-client
sudo systemctl enable --now postgresql
sudo -u postgres psql -d postgres
```

Continue to step 2 inside `psql`. These commands assume a systemd-based desktop
or server. See the [PostgreSQL Ubuntu installation guide](https://www.postgresql.org/download/linux/ubuntu/)
for distribution packages and version-specific repositories.

##### Fedora

Install the native packages, initialize the database cluster **once on a new
installation**, and start the service. Skip `postgresql-setup` if a cluster
already exists; do not reinitialize an existing database installation.

```bash
sudo dnf install postgresql postgresql-server
sudo postgresql-setup --initdb --unit postgresql
sudo systemctl enable --now postgresql
sudo -u postgres psql -d postgres
```

Continue to step 2 inside `psql`. These commands use
[Fedora's distribution packages](https://developer.fedoraproject.org/tech/database/postgresql/about.html).
For other Linux distributions, use their native PostgreSQL packages and service
instructions from the [PostgreSQL Linux downloads page](https://www.postgresql.org/download/linux/).

##### macOS (Terminal)

With [Homebrew](https://brew.sh/) installed:

```bash
brew install postgresql@17
brew services start postgresql@17
export PATH="$(brew --prefix postgresql@17)/bin:$PATH"
psql -d postgres
```

Homebrew initializes a new cluster during installation; the initial database
administrator is normally your macOS user, so do not add `-U postgres` here.
Continue to step 2. See the [Homebrew PostgreSQL 17 formula](https://formulae.brew.sh/formula/postgresql@17)
for service details. Repeat the PATH command in new terminals, or add it to your
shell startup file (normally `~/.zshrc`).

#### 2. Create a dedicated local database

At the `psql` prompt opened above, run these commands **once**:

```sql
CREATE ROLE wefiles LOGIN CREATEDB;
SET password_encryption = 'scram-sha-256';
\password wefiles
CREATE DATABASE wefiles OWNER wefiles;
\q
```

`\password` asks you to enter and confirm a new password for `wefiles`. Save it
for the `.env` step. This local development login can create the separate database used by Django
tests. Do not grant `CREATEDB` to a production application login. If the role/database already
exists for this checkout, reuse it rather than creating it again. Use a separate
empty database from any older WeFiles checkout because the user schema and
migration history differ.

Check password authentication from your terminal:

```text
psql -h 127.0.0.1 -p 5432 -U wefiles -d wefiles -W -c "SELECT 1;"
```

Enter the `wefiles` password. A result of `1` confirms that Django's intended
connection works.

**Fedora / authentication troubleshooting:** If this check reports `Ident
authentication failed` or `no pg_hba.conf entry`, open the administrator `psql`
session again with `sudo -u postgres psql -d postgres` and run `SHOW hba_file;`.
Edit the reported file with administrator privileges, placing this rule **before
any existing matching `host` rules**:

```text
host    wefiles    wefiles    127.0.0.1/32    scram-sha-256
```

From the administrator `psql` session, run `SELECT pg_reload_conf();`, exit with
`\q`, and retry the password connection check. Keep the existing local socket
administrator rules. PostgreSQL uses the first matching rule; see the
[authentication configuration reference](https://www.postgresql.org/docs/17/auth-pg-hba-conf.html).

#### 3. Create the Python environment

Run these commands from this repository's root. Copy `.env.example` only on the
first setup; keep an existing `.env` when restarting or pulling updates.

```bash
python3.14 --version
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

#### 4. Configure `.env`

Open `.env` in a text editor. Replace the Supabase example `DATABASE_URL` and set
these values, using the secret printed in step 3 and your database password:

```dotenv
SECRET_KEY=PASTE_THE_GENERATED_SECRET_HERE
DJANGO_DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://wefiles:YOUR_URL_ENCODED_PASSWORD@127.0.0.1:5432/wefiles
PRIVATE_STORAGE_BACKEND=local
PRIVATE_MEDIA_ROOT=media
TRUST_PROXY=False
```

`SECRET_KEY` must contain at least 50 characters; use the generated value, not
the placeholder above. If the database password contains reserved URL characters
such as `@`, `:`, `/`, `#`, or `%`, URL-encode the password portion of the URL.
For example, `@` becomes `%40`. Use your actual PostgreSQL port if it differs
from `5432`.

Django automatically reads `.env` at startup. Existing environment variables in
your terminal take precedence, so remove any old exported database/debug settings
if your edits appear to be ignored. Supabase S3 settings can remain blank for
this local setup. Database records live in native PostgreSQL; uploaded files
live in the ignored `media/` directory.

#### 5. Apply migrations and start the app

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
```

Open **http://127.0.0.1:8000/** and register at `/accounts/register/`.
New accounts wait for approval before sign-in.
The database health endpoint at **http://127.0.0.1:8000/health/** should return
`{"status": "ok"}`. Keep the terminal open while using the app; press **Ctrl+C**
to stop Django. This is the local development server.

To approve and activate your first workspace Admin, run the appropriate
command in another terminal (replace `USERNAME` with the account's username):

```bash
# Linux / macOS
.venv/bin/python manage.py promote_workspace_admin USERNAME
```

Sign in as that Admin and open **Manage accounts** to approve other users.
The command does not grant Django staff/superuser privileges. Workspace Admins
cannot change their own access or maintenance accounts; another Admin handles
ordinary Admin changes, and the system operator manages maintenance access.
`createsuperuser` creates an approved, active Admin for operator use. The Django
maintenance account screens are read-only; use `changepassword USERNAME` for
operator password recovery.

When upgrading an existing database, run `python manage.py migrate` before
starting this version. Migration `accounts.0003_account_approval` preserves
existing active accounts as Approved and inactive accounts as Inactive. Only
new registrations default to Pending. Existing users must sign in again once
after this authentication update.

#### Starting again later

Open a terminal in the repository and ensure the native PostgreSQL service is
running: use `sudo systemctl start postgresql` on the Linux installations
above, or `brew services start postgresql@17` on macOS.

```bash
source .venv/bin/activate
python manage.py runserver
```

After pulling changes, install `requirements.txt` again if dependencies changed
and run `manage.py migrate` before starting the server. Do not recreate `.env`,
the database, or its role each time. Stopping Django leaves PostgreSQL and your
data intact. `.env`, `.venv/`, and `media/` are local generated files and are
ignored by Git. Production environment secrets and local database credentials
remain outside the repository. Keep private uploads outside public file serving.

## Tests

With the virtual environment activated and your local PostgreSQL service
running, run the entire suite from the project folder:

```text
python manage.py test
```

This command selects `config.test_settings` automatically. It runs the core
vault tests and the registration, login/logout, role dashboard, and profile
tests; database tests are not silently skipped. Uploads use temporary local
storage, and Django creates and drops a separate `test_<database name>` database.
Your local development database login needs `CREATEDB`:

```sql
-- Run once in an administrator psql session if the local role already exists.
ALTER ROLE wefiles CREATEDB;
```

The local setup above creates that role with `CREATEDB` already. Use this
permission only for local development/test logins, never the production login.

For a separate test login/database, put a disposable PostgreSQL connection in
`.env` as `TEST_DATABASE_URL`, then use the same test command. It must identify a
different database from `DATABASE_URL`. Remote application databases are never
used implicitly for tests. For disposable Supabase test projects, see
[SETUP](docs/SETUP.md); explicit opt-in and `--keepdb --parallel 1` are required
because that mode reuses and flushes the disposable project's tables.

To run just the checks that need no database or `.env`:

```text
python manage.py test accounts.tests.test_registration accounts.tests.test_sessions accounts.tests.test_roles accounts.tests.test_profiles vault.tests vault.tests_deployment
python manage.py check --settings=config.test_settings
```

For verbose test names use `python manage.py test --verbosity 2`. CI uses the
same full-suite command against an isolated PostgreSQL service.

Optional JavaScript regression checks use Node.js without additional packages:

```bash
node scripts/test_theme.cjs
node scripts/test_navigation.cjs
```

These cover theme changes and sidebar preferences, including blocked browser
storage, cross-tab updates, keyboard labels, mobile navigation and resizing.

If the plain command reports password authentication failure, check the saved
`TEST_DATABASE_URL` first. An old value takes precedence over the local app
connection. Update it to the intended disposable test database, or leave it
blank to use the local `DATABASE_URL` with Django's separate `test_` database.
Start PostgreSQL before running tests; never substitute the hosted application
database to work around a local connection error.

Custom 404/500 responses are used in local debug mode as well. Exception details
remain in server logs. Keep `DJANGO_DEBUG=False` on Render for production cookie,
HTTPS and other security settings.

## Render deployment

Render deploys from **`main`**. Work branches merge into `develop` for integration,
then a release PR merges `develop` into `main` before deployment.

### Deployment steps completed

The released application baseline is main commit `6bfd270`. The owner confirmed
the deployment, migration and hosted Admin password workflow on December 8, 2026.

1. Merged the account fix through [PR #49 into develop](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/49),
   then [PR #50 from develop into main](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/50).
2. Used hosted Supabase PostgreSQL for Django records and private Supabase Storage
   for file bytes. No SQLite or laptop database is used by the deployment.
3. Configured Render to deploy `main`, build with `bash build.sh`, start with
   `bash start.sh`, and check `/health/`.
4. Kept `SECRET_KEY`, `DATABASE_URL` and private storage credentials in Render's
   environment, with `DJANGO_DEBUG=False`. Settings include Render's hostname in
   `ALLOWED_HOSTS` and its HTTPS origin in `CSRF_TRUSTED_ORIGINS`.
5. Deployed the released main version. The build collects static files; startup
   applies migrations, including `accounts.0006_remove_email_verification`, and
   runs Gunicorn. WhiteNoise serves the collected static assets.
6. Checked public HTTPS, the database health response, static CSS/JS/logo assets,
   protected-page redirects and the custom 404. The owner confirmed working role
   accounts, sample data, hosted uploads/downloads and Admin password changes.

[Release CI](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/actions/runs/48072334840)
passed all **263 Django tests**, system checks, migration-drift detection and
static collection. Keep the Render and Supabase services available until final
grades are released.

Follow the [numbered deployment walkthrough](docs/RENDER_DEPLOYMENT.md):
**GitHub -> Supabase -> Render -> live verification**. It includes the exact
Git push commands, PR order, private bucket setup, production variables,
Render build/start commands, automatic table creation and troubleshooting.
Deployment remains the owner's task; no cloud service was created here.

[render.yaml](render.yaml), [build.sh](build.sh), and [start.sh](start.sh) prepare
static collection, HTTPS/proxy settings, private Supabase Storage, migrations,
Gunicorn and a database health check. Automatic deployment is disabled.
Creating a Render Blueprint still causes its first deployment; do this only
when the remaining setup is ready. No Render service was created here.

See the [documentation index](docs/README.md) for all final reports and guides.
The flat docs/ folder contains:

- The [updated SDD](docs/WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf), using the supplied
  template with deployment/repository cover links, implemented schema and future work.
- The [PD2 PDF](docs/WeFiles-Jumao-as-JohnNimuel-G1-PD2.pdf) and
  [editable Word copy](docs/WeFiles-Jumao-as-JohnNimuel-G1-PD2.docx), transferring
  the supplied November 18 draft into the completion template with pending evidence retained.
- The [PD3 PDF](docs/WeFiles-Jumao-as-JohnNimuel-G1-PD3.pdf) and
  [editable Word copy](docs/WeFiles-Jumao-as-JohnNimuel-G1-PD3.docx), retaining
  all nine sections and four genuine screenshots from the December 1 snapshot.
- The submitted [progress report](docs/WeFiles-Jumao-as-JohnNimuel-G1_Progress.pdf).
- [Setup](docs/SETUP.md), [deployment](docs/RENDER_DEPLOYMENT.md),
  [GitHub workflow](docs/GITHUB_WORKFLOW.md), [verification](docs/VERIFICATION.md)
  and [report generation](docs/REPORT_GENERATION.md).

The dated PD3 report records 182 passing tests and its then-current PR/status
evidence. Later test results and current hosted/account-release status are
distinguished in the verification guide.

Optional report builders use requirements-docs.txt. SDD generation runs with
python scripts/generate_sdd.py. PD2/PD3 generation runs with
python scripts/generate_pd2_report.py or python scripts/generate_pd3_report.py
and needs LibreOffice for PDF export; --docx-only skips the exporter.
All builders write final files directly to docs/.
Templates, fonts, screenshot originals and generation data are under
scripts/report_assets/. Old drafts and superseded notes remain in Git history.
