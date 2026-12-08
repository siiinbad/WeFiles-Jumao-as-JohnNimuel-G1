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

1. `docs/as-built-sdd` -> `develop`: SDD update and template formatting
   (`5795eda`, `c089b79`).
2. `docs/cleanup` -> `develop`: flat documentation folder, consolidated guides,
   relocated report inputs and updated references.
3. `fix/dashboard-recent-limit` -> `develop`: recent dashboard previews limited to three.
4. `fix/verification-email-delivery` -> `develop`: honest delivery feedback, regression tests and SMTP setup.
5. `develop` -> `main`: release after the work PRs pass checks and merge.

Skip a PR already merged. The cleanup branch was created from `origin/develop`
and advanced to the prerequisite SDD branch before its own changes, preserving
those original commit IDs. No local integration merge or direct commit was
made on `develop` or `main`.

From the project folder, publish the cleanup branch:

```bash
git switch docs/cleanup
git push -u origin docs/cleanup
```

Create a PR with **base develop, compare docs/cleanup**. Merge the SDD PR first
so the cleanup PR shows only its changes. The two later fix branches also retain
their predecessors; merge in the listed order. After the release PR merges,
manually deploy the released main commit. Configure SMTP through the
[email setup steps](RENDER_DEPLOYMENT.md#email-provider-setup) for real delivery.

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
