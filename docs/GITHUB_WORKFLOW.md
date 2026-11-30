# GitHub workflow — owner-operated

GitHub remains read-only for agent work. All changes are prepared in the same
repository with local commits. The agent has not pushed branches, created/merged
remote PRs, changed visibility/protection, or deployed the app. Local `main`
remains at its stable baseline; no direct commits were made there.

## Prepared work branches

| Branch | Scope |
| --- | --- |
| `fix/pd3-test-runner` | Native test runner, CI and setup |
| `hardening/pd3-vault-integrity` | Core validation, permissions and transactions |
| `fix/pd3-cascade-cleanup` | Durable cleanup and cascade regressions |
| `test/pd3-regressions-report` | PD3 tests, report and evidence |
| `fix/render-storage-cleanup-limit` | Render cleanup command argument fix |
| `fix/admin-member-approval` | Pending/approved accounts and Admin management |
| `fix/wefiles-branding` | Supplied SVG and green/yellow themes |
| `fix/sdd-core-completion` | Missing SDD workflows with separate commits per feature/fix/update |

Branches are retained. Local `develop` includes prerequisite integration merges;
core completion is prepared on its work branch. Do not push integrated local
`develop` ahead of its work PRs, which can leave those PRs without a useful diff.

## Publish and merge

Use the ordered commands and base/compare table in the
[Render deployment walkthrough](RENDER_DEPLOYMENT.md#1-push-the-local-work-branches-to-github).
Continue after already completed steps rather than recreating existing PRs.

1. Keep the same GitHub repository, verify the required Public visibility and
   repository name, and retain its existing history.
2. Publish the remaining work branches. Open each PR with base `develop`, in the
   order above, and wait for its checks before merging.
3. Use **Create a merge commit** to preserve the separate feature/fix/UI commits.
   Keep merged branches; disable automatic branch deletion if necessary.
4. When integration is accepted, open a separate `develop` → `main` PR, check CI,
   and merge it. Deploy the released commit yourself.
5. Record actual merged PR URLs and hosted evidence in the report. Local Git
   commits and merges do not count as GitHub pull requests.

The PD3 minimum remains three merged work PRs into `develop` and one merged
release PR from `develop` into `main`. This checkout prepares more than three
work branches, but the actual remote evidence remains to be supplied by the owner.

## Core completion history

[SDD core completion](SDD_CORE_COMPLETION.md#separate-implementation-commits)
lists the feature, fix and UI commits. Documentation/rollout changes have their
own commits. Do not combine these into a squash commit if retaining per-feature
history is part of the submission evidence.

Keep `.env`, generated static/media files, local tools and test database artifacts
ignored. Test credentials for the temporary local preview are not hosted accounts
and must not be presented as production credentials or final submission accounts.
