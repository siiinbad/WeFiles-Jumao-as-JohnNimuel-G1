# GitHub and release workflow

Use the same public
[repository](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1).

- `main` contains stable deployment code. Render deploys this branch.
- `develop` integrates reviewed work.
- Create work branches from the latest `origin/develop`: `fix/<issue>`,
  `hardening/<area>`, `test/<area>` or `docs/<update>`.
- Keep separate commits for distinct features, fixes and documentation updates.
- Open work PRs into `develop`, wait for checks, then use **Create a merge commit**.
- Release through a separate `develop` -> `main` PR. Keep merged branches.
- Do not commit directly to `develop` or `main`.

Pushes, PRs, merges, repository settings and deployment remain owner-operated.
Agent GitHub access is read-only.

## Current PR order

The SDD, documentation cleanup, dashboard limit and earlier email-delivery PRs
are already in develop. The new account workflow supersedes the email feature.

1. `docs/pd2-template` -> `develop`: the separately committed PD2 template report
   (`30013f2`), if not yet published/merged. This is an independent docs branch.
2. `fix/admin-managed-passwords` -> `develop`: removal of verification, Admin-only
   password management, tests, current guides and updated SDD. Its feature and
   documentation changes are separate commits.
3. `develop` -> `main`: release after the work PRs pass checks and merge.

Both work branches were created from origin/develop. No direct commit was made
on develop or main. Keep merged branches. The owner pushes, creates and merges
PRs; the agent has not published or deployed these changes.

From the project folder, publish the account-workflow branch:

```bash
git switch fix/admin-managed-passwords
git push -u origin fix/admin-managed-passwords
```

Create a PR with **base develop, compare fix/admin-managed-passwords**. After
its checks pass and it merges, open the release PR into main and deploy the
released main commit. Ensure the account migration completes before checking
the new workflow. No SMTP setup is required.

## Checks and historical evidence

The Django workflow runs system checks, migration drift detection, the complete
PostgreSQL test suite and static collection for PRs into develop and main.
[Verification](VERIFICATION.md) identifies the recorded application baseline.

The dated PD3 report retains its original branch evidence, recorded workflow
deviations and `PR #18(Current)` label. Its historical "current" label does not
identify today's newest PR. It records the required merged work/release PRs;
local commits alone do not count as merged GitHub PRs.

Keep .env, virtual environments, local uploads, generated static files and
temporary database/browser artifacts ignored.
