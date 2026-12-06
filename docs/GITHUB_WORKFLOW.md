# GitHub workflow — owner-operated

GitHub remains read-only for agent actions. Remote facts below were verified
on 2026-12-01 in the Public repository
[siiinbad/WeFiles-Jumao-as-JohnNimuel-G1](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1).
The owner performed these pushes and merges; the agent did not change GitHub.

Render deploys the **`main`** branch. `develop` is the integration branch;
approved changes reach deployment through a release PR from `develop` into `main`.

## Current original-feature restoration

The December 6 work is prepared on nine local work branches, with separate
feature/fix/styling commits. Follow the [current PR order](ORIGINAL_FEATURE_PARITY.md#branches-and-owner-operated-pr-order)
before releasing `develop` into `main`. The older checklist-follow-up instructions
below describe the previous increment.

## Verified branch and PR evidence

| Work or release branch | Target | PR | Observed state |
| --- | --- | --- | --- |
| `fix/pd3-test-runner` | `develop` | [#5](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/5) | Merged |
| `hardening/pd3-vault-integrity` | `develop` | [#6](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/6) | Merged |
| `fix/pd3-cascade-cleanup` | `develop` | [#7](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/7) | Merged |
| `test/pd3-regressions-report` | `develop` | [#8](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/8) | Merged |
| `fix/render-storage-cleanup-limit` | `main` | [#10](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/10) | Merged |
| `fix/admin-member-approval` | `develop` | [#11](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/11) | Merged |
| `fix/admin-member-approval` | `main` | [#12](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/12) | Merged |
| `main` | `develop` | [#13](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/13) | Closed without merge |
| `main` | `develop` | [#14](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/14) | Merged |
| `fix/wefiles-branding` | `develop` | [#15](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/15) | Merged |
| `fix/sdd-core-completion` | `develop` | [#16](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/16) | Merged |
| `develop` | `main` | [#9](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/9) | Merged |
| `develop` | `main` | [#17](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/17) | Merged |

The PD3 minimum is met by work PRs #5-8 into `develop` and release PR #9
from `develop` into `main`. Later feature/branding work also merged through
#15/#16 and release #17. PRs #10 and #12 targeted `main` directly; record
these workflow deviations rather than changing the historical targets.
PR #13 was closed without merging; #14 reconciled `main` into `develop`.
See the [captured read-only evidence](pd3/github-evidence.json).

## Publish the checklist follow-up

The author identifies the current follow-up as
[PR #18(Current)](https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1/pull/18).
The read-only GitHub check returned 404 on 2026-12-01, so its creation and merge
status are recorded as pending verification. This reference is not counted as
a verified merged PR.

The retained `fix/pd3-checklist` branch was created from the refreshed
`origin/develop` after release #17. It contains the safe-error-page fix and
updated evidence/report in separate local commits.

From the folder containing `manage.py`, the owner runs:

```bash
git push -u origin fix/pd3-checklist
```

1. Open a PR with base `develop`, compare `fix/pd3-checklist`.
2. Wait for checks, review, and choose **Create a merge commit** to preserve the
   separate feature/fix/documentation commits. Keep merged branches.
3. Open a separate PR with base `main`, compare `develop`; review checks and
   merge the release. The owner then deploys the latest `main` commit on Render.
4. Record these new PR URLs in the final evidence when available. The already
   merged PRs above do not publish this new follow-up automatically.

Keep `.env`, generated static/media, local tools and test database artifacts
ignored. Demo credentials in the report refer only to the isolated local
evidence instance, never hosted accounts. No direct local commits were made
on `main`, and no work branches were deleted.

The [SDD history](SDD_CORE_COMPLETION.md#separate-implementation-commits)
lists the original individual feature/fix/UI commits.
