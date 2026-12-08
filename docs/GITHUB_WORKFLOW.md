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

PD2 report PR #48, account fix PR #49 into develop and release PR #50 into main
are merged. The owner confirms the latest main is deployed on Render.

1. `deploy/readme-test-accounts` -> `develop`: the owner-provided hosted test
   accounts, completed deployment steps, current readiness evidence and Released
   SDD status. Account documentation and SDD changes have separate commits.
2. `develop` -> `main`: publish the final documentation after checks pass.

The deployment-documentation branch starts from latest origin/develop. No direct
commit is made on develop or main. The agent has not pushed, merged a GitHub PR
or operated the deployment. Keep merged branches.

From the project folder:

```bash
git switch deploy/readme-test-accounts
git push -u origin deploy/readme-test-accounts
```

Create a PR with **base develop, compare deploy/readme-test-accounts**. After its
checks pass and it merges, open the release PR into main. These documentation
changes do not add a migration or alter application behavior. The existing
released account workflow needs no SMTP provider.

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
