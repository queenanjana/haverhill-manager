# SPEC-002: Correct SPEC-001 acceptance tests that contradict their own requirements

- Status: Approved
- Author: Claude, for Anjana
- Created: 2026-12-13T12:15:00.000Z
- PR: #15
- Approved by: 223433117+queenanjana@users.noreply.github.com (chat)
- Approved at: 2026-12-13T12:09:38.000Z
- Requirements: adds none · changes REQ-011, REQ-013, REQ-016, REQ-023, REQ-027, REQ-028, REQ-033, REQ-034 (tests only; the criteria are unchanged) · retires none
- Interfaces: `POST /v1/members` · `POST /v1/items` · `GET /v1/occurrences` · `GET /v1/occurrences/{occurrence_id}` · `GET /v1/admin/audit-events` · `GET /v1/admin/backups` · `POST /v1/me/telegram-links`
- Supersedes: none
- Plan: none needed (test corrections only, no implementation code)

## Problem / Goal
The first staging runs of SPEC-001 (reports `2026-12-13T0645-acceptance-2.txt` and the single-test reruns from `2026-12-13T1142` to `2026-12-13T1157`) failed nine acceptance tests where the application behaves as `docs/REQUIREMENTS.md` documents and the test itself is wrong. This spec corrects those tests so the regression suite checks the documented behaviour. No requirement, API or application code changes.

## Scope
- In: the nine test corrections below, and the shared `past_task` helper in `tests/acceptance/conftest.py`.
- Out: application code; the Android tests (REQ-031), which Anjana deferred on 2026-12-13.

## Requirements & Acceptance Criteria
No criterion changes. The REQs are listed under `changes` only so their regression tests may be corrected. Each test still checks the same criterion.

## Design
| Test | Why it failed | Correction |
|---|---|---|
| `admin/test_audit_log.py::test_req027_c1_…` | The admin creates two invitations; the test kept the oldest `invitation.created` event of a newest-first list | Keep each action's newest event |
| `admin/test_backups.py::test_req028_c1_…` | Moves the clock 31 days; sessions correctly end after 30 days (REQ-005), so later calls got 401. Then it took the first nightly backup it saw, which can be one run at real time as soon as the backup time is set, before the jump | Sign in again after moving the clock; wait for the nightly backup taken after the jump |
| `scheduling/test_recurrence.py::test_req013_c5_…` | Moves the clock to a week before the next daylight-saving change (about 84 days in December); same 401. Its 30-day window ended exactly on the 31st occurrence, and `to` is exclusive | Sign in again after moving the clock; end the window an hour later |
| `members/test_members.py::test_req011_c3_…` | Created a member without the required colour (REQ-011 c1), so 422 | Send a colour |
| `notifications/test_ntfy.py::test_req033_c2_…` | Read `title` at the top of an occurrence; it is `item.title`, as every other test reads it | Read `item.title` |
| `notifications/test_telegram.py::test_req034_c1_…` | Expiry measured with the test machine's clock, which runs slightly behind staging's (lifetime 15 min + 0.08 s) | Allow 5 s of clock skew |
| `reports/test_summary.py::test_req023_c1_…` (via `past_task`) | Before noon household time: looked for today's noon task only 1 hour ahead, and back-dated its completion to noon, a future time the app correctly refuses (422) | Look 24 hours ahead; complete today's task at the current time |
| `scheduling/test_complete_occurrence.py::test_req016_c3_…`, `…c4_…` | The `task_occurrence` helper passed `start_at` twice, a Python error before any request | Let callers override the helper's defaults |

## Risks, Open Questions, Alternatives Considered
- Risk: a correction could weaken a test. Each keeps every assertion of its criterion; only setup, lookup or a 5-second tolerance changes.

## Test Plan
| Requirement | Acceptance test (tests/acceptance/…) | Unit tests |
|---|---|---|
| REQ-011 | `members/test_members.py::test_req011_c3_member_no_linked_account` | none |
| REQ-013 | `scheduling/test_recurrence.py::test_req013_c5_household_time_zone_observes_daylight_saving` | none |
| REQ-016 | `scheduling/test_complete_occurrence.py::test_req016_c3_completion_undone_within_24_hours`, `::test_req016_c4_single_occurrence_rescheduled` | none |
| REQ-023 | `reports/test_summary.py::test_req023_c1_summary_requested` | none |
| REQ-027 | `admin/test_audit_log.py::test_req027_c1_sign_failed_sign_invitation_role_change` | none |
| REQ-028 | `admin/test_backups.py::test_req028_c1_nightly_backup_time_arrives` | none |
| REQ-033 | `notifications/test_ntfy.py::test_req033_c2_reminder_due_user_ntfy_enabled` | none |
| REQ-034 | `notifications/test_telegram.py::test_req034_c1_starts_linking` | none |

## Regression Impact
| Tier | Test | Covers | Originally asserted | Why it fails / risk | Decision (update / retire / keep) |
|---|---|---|---|---|---|
| Direct | `members/test_members.py::test_req011_c3_member_no_linked_account` | REQ-011 | same criterion | member created without colour, 422 | update |
| Direct | `scheduling/test_recurrence.py::test_req013_c5_household_time_zone_observes_daylight_saving` | REQ-013 | same criterion | session ended by the clock jump | update |
| Direct | `scheduling/test_complete_occurrence.py::test_req016_c3_…`, `::test_req016_c4_…` | REQ-016 | same criteria | helper error before any request | update |
| Direct | `reports/test_summary.py::test_req023_c1_summary_requested` | REQ-023 | same criterion | morning runs miss today's noon task | update (helper in conftest) |
| Direct | `admin/test_audit_log.py::test_req027_c1_sign_failed_sign_invitation_role_change` | REQ-027 | same criterion | compared the older invitation | update |
| Direct | `admin/test_backups.py::test_req028_c1_nightly_backup_time_arrives` | REQ-028 | same criterion | session ended by the clock jump | update |
| Direct | `notifications/test_ntfy.py::test_req033_c2_reminder_due_user_ntfy_enabled` | REQ-033 | same criterion | wrong field path | update |
| Direct | `notifications/test_telegram.py::test_req034_c1_starts_linking` | REQ-034 | same criterion | clock skew between machines | update |
| At risk | other users of `past_task`: `reports/test_completion_report.py`, `reports/test_csv_export.py`, `reports/test_practice_report.py` | REQ-017, REQ-021, REQ-022, REQ-024 | — | the agenda window widens to 24 h ahead; each lookup still filters by item id | keep (expected to pass) |

Tier 2 review: the corrections add no criteria, so no other requirement can contradict them.

Post-implementation check: each corrected test passed on staging when run alone (reports listed in the PR).

## Rollout / Migration
None: tests only.
