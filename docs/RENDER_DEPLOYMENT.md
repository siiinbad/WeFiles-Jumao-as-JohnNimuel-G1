# GitHub, Supabase and Render deployment

The existing app is https://we-files.onrender.com/. Use the same public
[repository](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1).
Render deploys main; develop is the integration branch.

The owner confirmed production variables, migrations, hosted accounts/sample
data and upload/download on December 8, 2026. Verification-email delivery is
currently open: no email provider has been configured.
[Verification](VERIFICATION.md) separates those confirmations from public checks.
For an existing service, check its settings rather than recreating cloud resources.

## 1. Release through GitHub

From the repository root, push the relevant work branch. Open its PR into
develop, wait for checks and merge with **Create a merge commit**. Then open a
separate develop -> main release PR. Keep branches and separate commits.
[GitHub workflow](GITHUB_WORKFLOW.md) lists the current documentation PR order.

Do not commit or push unreviewed work directly onto develop/main. GitHub writes
and deployment remain owner-operated.

## 2. Configure Supabase PostgreSQL

For a new deployment, create a project dedicated to this Django schema. Save
the database password privately. Do not import the original separate app's SQL.

Open **Connect -> Session pooler**, copy its PostgreSQL URL on port 5432 and
replace the password placeholder with the URL-encoded database password.
Save the full connection as DATABASE_URL in Render. This is not the project API
URL, anon key or Supabase Auth password. Remote connections use SSL.

Django owns authentication and sessions. Disable the Supabase Data API if unused,
or remove/restrict the Django schema from exposed API access. Never expose the
database password to browser code.

## 3. Configure private Supabase Storage

Create or retain a private bucket, for example wefiles-private:

| Setting | Required behavior |
| --- | --- |
| Public bucket | Off |
| Upload limit | Allow intended uploads, up to 52,428,800 bytes / 50 MiB |
| Allowed file types | General-purpose vault; leave unrestricted unless deliberately configuring a narrower bucket policy |

Provider/global limits may be lower; check that intended demonstration files fit.
The app records MIME metadata and validates supported inline previews; it does
not claim antivirus scanning or a general upload MIME allowlist.

Open Storage S3 settings and obtain the endpoint, region and server-side S3 key
pair. Keep these privileged credentials outside browser code and Git.

## 4. Configure the Render web service

Use the connected repository and these project settings:

| Setting | Value |
| --- | --- |
| Branch | main |
| Runtime | Native Python, using .python-version |
| Root directory | Repository root where manage.py lives; blank for this repository |
| Build | bash build.sh |
| Start | bash start.sh |
| Health path | /health/ |
| Auto-deployment | Owner-controlled; render.yaml sets autoDeployTrigger: off |

A newly created Blueprint triggers an initial deployment even when later
automatic deployments are disabled. Review the selected service plan. Free-tier
cold starts and provider limits can affect the first request; keep services
active until final grades.

## 5. Add production environment variables

Generate a random secret locally if creating a new service:

~~~text
python -c "import secrets; print(secrets.token_urlsafe(64))"
~~~

Paste the value into Render, never into tracked code. Keep an existing deployed
secret stable unless deliberately rotating it.

| Variable | Value |
| --- | --- |
| SECRET_KEY | Random secret, at least 50 characters |
| DATABASE_URL | Hosted PostgreSQL URL from step 2 |
| DJANGO_DEBUG | False |
| TRUST_PROXY | True behind Render's proxy |
| PRIVATE_STORAGE_BACKEND | supabase |
| SUPABASE_S3_ENDPOINT_URL | Exact HTTPS S3 endpoint from Supabase |
| SUPABASE_S3_REGION | Exact storage region |
| SUPABASE_S3_ACCESS_KEY_ID | Server-side S3 access key |
| SUPABASE_S3_SECRET_ACCESS_KEY | Server-side S3 secret |
| SUPABASE_STORAGE_BUCKET | Existing private bucket name |

Configure SMTP through the supported EMAIL_* variables in .env.example for real
verification/recovery delivery. Keep credentials in Render's environment.
Do not copy local TEST_DATABASE_URL or config.test_settings into production.

The app adds Render's provided hostname and HTTPS CSRF origin automatically.
For a custom domain, add its hostname to ALLOWED_HOSTS and its full HTTPS origin
to CSRF_TRUSTED_ORIGINS.

### Email provider setup

This app uses Django Auth with Supabase PostgreSQL/Storage. Supabase Auth's
built-in email service is not called by WeFiles. Configure the mail provider
in Render's Environment, not only in Supabase Auth.
[Supabase Auth SMTP documentation](https://supabase.com/docs/guides/auth/auth-smtp).

[Render Free blocks ports 25, 465 and 587](https://render.com/docs/free).
Use a provider with a supported alternative. Brevo supports port 2525 and a
free plan with 300 daily sends; activation, sender verification and provider
limits still apply.
[Ports](https://help.brevo.com/hc/en-us/articles/10905415650322-Which-SMTP-port-should-I-use-Port-587-465-or-2525),
[free-plan limits](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan).

1. Create the provider account and complete transactional-mail activation.
2. Add and verify your sender address. Authenticate its domain where required;
   a free Render subdomain does not give you control of sender DNS.
3. Copy the SMTP login and generate an SMTP key. Use those values, not an API
   key or the account password.
4. Add these values in Render's Environment:

~~~dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp-relay.brevo.com
EMAIL_PORT=2525
EMAIL_HOST_USER=YOUR_SMTP_LOGIN
EMAIL_HOST_PASSWORD=YOUR_SMTP_KEY
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=WeFiles <YOUR_VERIFIED_SENDER_EMAIL>
SITE_URL=https://we-files.onrender.com
~~~

5. Replace every placeholder, save and redeploy. Use Resend verification for
   your own pending account; inspect inbox/spam and the provider's delivery logs.
6. Confirm the link opens the hosted app and verification plus Admin approval
   permit sign-in. Password recovery uses the same email settings.

For local delivery, use the same SMTP settings with the local SITE_URL and
restart Django. Without them, links appear only in the terminal.
[SMTP setup](https://help.brevo.com/hc/en-us/articles/7924908994450-Send-transactional-emails-using-Brevo-SMTP),
[sender verification](https://help.brevo.com/hc/en-us/articles/208836149-Create-a-new-sender-From-name-and-From-email).

## 6. Deploy and apply migrations

Deploy the released main commit. Inspect build/start logs:

1. build.sh installs requirements, checks production settings and runs collectstatic.
2. start.sh runs migrate --noinput against the hosted database, retries storage
   deletion jobs and starts Gunicorn on Render's port.
3. Render checks /health/ for readiness.

WhiteNoise serves collected static assets. Do not use runserver in production.
There is no need to paste CREATE TABLE SQL into Supabase: committed migrations
create accounts, vault, workspace and Django framework tables.

Health checks prove a database query, not bucket access or migration completeness.
Confirm successful migration logs separately. Because migrations run at startup,
coordinate a separate migration step before scaling to multiple instances.

## 7. Verify the live system

Keep a working test account per role and sample files/data. Register through the
Django app, verify email, and bootstrap the first Admin with the supported
server command if needed:

~~~text
python manage.py promote_workspace_admin YOUR_REGISTERED_USERNAME
~~~

Use Render Shell where available or a deliberately configured server-side
environment with the hosted database. Workspace Admin is separate from Django
maintenance privileges. Never run automated tests against this database.

Check these flows with disposable demonstration data:

1. Public HTTPS, static CSS/JS/logo and custom 404; no hosting-platform login.
2. Registration/email verification/Admin approval; Pending and deactivated users
   are denied. Login/logout confirmation, role dashboards and own-profile edits.
3. Create a private folder, upload a valid file, preview/download and compare
   bytes, edit metadata and confirm deletion.
4. Reject empty/oversized uploads, invalid folders, quota overrun, cycle/depth
   violations and deletion of occupied folders.
5. A second Member cannot access the first Member's private IDs or Admin views.
   Explicit shared folders allow approved reading/uploads while preserving
   uploader/owner edit/delete rules.
6. Persistent group chat, desktop window, notifications, Admin activity and settings.
7. Restart/redeploy and confirm account/file records and private objects persist.
8. Keep enough sample data and working role accounts for the final demonstration.

The historical report's local demo credentials are not hosted accounts. Current
hosted credentials are not published in documentation. The owner has already
confirmed hosted accounts/data and upload/download. Email awaits provider setup; repeat acceptance
after material changes.

## Maintenance and troubleshooting

Cleanup jobs retry after deletion and at startup. If a storage outage leaves
jobs pending, retry after restoring connectivity:

~~~text
python manage.py process_storage_deletions --limit 100
~~~

| Symptom | Check |
| --- | --- |
| Database connection fails | Exact pooler host/port, URL-encoded password, intended ready project and SSL |
| SECRET_KEY error | At least 50 random characters supplied as a hosting variable |
| Health passes but files fail | Private bucket, S3 endpoint/region/key pair and upload limits |
| CSS is missing | collectstatic build output and WhiteNoise configuration |
| POST returns 403 | Correct HTTPS domain, trusted origin, fresh CSRF form |
| First request is slow | Free-service idle wake-up; open before demonstrating |
| Files disappear on redeploy | Supabase storage selected; no production local media backend |
| Migration/startup fails | Released main commit, migration logs and intended hosted connection |

Retain backups, monitor failures and test recovery. Automated schedules,
alerting and backup drills are not established merely by having health endpoints.

References: [Supabase connections](https://supabase.com/docs/guides/database/connecting-to-postgres),
[private buckets](https://supabase.com/docs/guides/storage/buckets/creating-buckets),
[S3 credentials](https://supabase.com/docs/guides/storage/s3/authentication),
[Render Django](https://render.com/docs/deploy-django),
[free-service limits](https://render.com/docs/free).
