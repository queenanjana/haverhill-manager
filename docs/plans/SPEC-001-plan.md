# SPEC-001 Implementation Plan: Family task scheduler and reminders

- Spec: [SPEC-001](../specs/SPEC-001-family-task-scheduler.md)
- Status: Approved
- Author: Anjana (drafted with Claude)
- Created: 2026-12-12T19:10:00.000Z
- PR: #2
- Approved by: 223433117+queenanjana@users.noreply.github.com (chat)
- Approved at: 2026-12-13T04:26:47.000Z

<!-- Status: Draft → In Review → Approved → Implemented (or Superseded).
     Same approval as a spec. See the dev-standards rule implementation-plans. -->

Acceptance criteria are the spec's EARS criteria, written as Given (requirement) / When / Then, each mapped to its pending acceptance test from the SPEC-001 PR (#1).

## Overview
Ten phases, each the smallest release a family member would notice. Sign-in comes first because every other screen needs it; invitations next so the rest of the family can join; then one-off tasks (the core loop of seeing and ticking things off), recurrence, and reminders. Practice, reports, the System pages, the Android app and rewards build on those. Phases 06, 08, 09 and 10 depend only on phase 05 (06 → 07 is the only later chain), so they can run in parallel once reminders ship.

| Phase | Name | Depends on | Delivers |
|---|---|---|---|
| SPEC-001-PHASE-01 | Administrator signs in | none | REQ-001, REQ-004, REQ-005, REQ-008, REQ-009, REQ-032 |
| SPEC-001-PHASE-02 | Invite the family | PHASE-01 | REQ-002, REQ-003, REQ-006, REQ-007, REQ-010 |
| SPEC-001-PHASE-03 | Family members, tasks, events and reminders | PHASE-02 | REQ-011, REQ-012, REQ-015, REQ-016, REQ-037, REQ-040, REQ-041, REQ-042 |
| SPEC-001-PHASE-04 | Recurring schedules and task rotation | PHASE-03 | REQ-013, REQ-014, REQ-036 |
| SPEC-001-PHASE-05 | Reminder notifications | PHASE-04 | REQ-018, REQ-019, REQ-020, REQ-033, REQ-034, REQ-035 |
| SPEC-001-PHASE-06 | Music practice and calendar | PHASE-05 | REQ-017 |
| SPEC-001-PHASE-07 | Reports and trends | PHASE-06 | REQ-021, REQ-022, REQ-023, REQ-024 |
| SPEC-001-PHASE-08 | System pages in the console | PHASE-05 | REQ-025, REQ-026, REQ-027, REQ-028, REQ-029 |
| SPEC-001-PHASE-09 | Installable app and Android APK | PHASE-05 | REQ-030, REQ-031 |
| SPEC-001-PHASE-10 | Rewards and points | PHASE-05 | REQ-038, REQ-039 |

## Staging and local test execution
Staging runs as LXC containers spun up on the MacBook Pro (Anjana, 2026-12-12), so phase-end and pre-release test runs happen on the Mac with no CI.

- **Host:** Colima with the Incus runtime (`colima start --runtime incus`) provides an Incus/LXC host inside a lightweight Linux VM on macOS.
- **Containers** (Debian 12, same image family as the home server): `hvh-stg-app` (Caddy, gunicorn, Huey worker, ntfy, SQLite), built with the same `deploy/lxc/setup.sh` as production; `hvh-stg-doubles` (Mailpit for email, fake Twilio/Android SMS gateway, fake Telegram Bot API, browser-push sink).
- **`scripts/test/staging-up.sh [--target <name>]`:** starts Colima if needed, launches fresh containers from the `deploy/staging/` Incus profile, deploys the current worktree's build, applies migrations, seeds test accounts from a gitignored `config.yml`, waits for `GET /v1/health`, and exports `ACCEPTANCE_BASE_URL` (plus Mailpit and fake-provider URLs) for the test scripts. Non-zero exit stops the run.
- **`scripts/test/staging-down.sh`:** deletes the containers; every run starts from a clean database.
- **Per phase:** each worktree (`../haverhill-manager-pNN`) gets its own container names (`hvh-stg-pNN-*`), so parallel phases don't share data.
- **Runs:** `scripts/test/integration.sh` then `scripts/test/acceptance.sh` against that staging at phase end; after each merge to `main`, the same full suite before `release` moves forward. Unit tests stay on the Mac with no containers (pre-push hook).
- **Production** remains the single LXC on the home server; it is never a test target.

## Phases

### SPEC-001-PHASE-01: Administrator signs in
- Branch: `spec-001/phase-01-admin-sign-in`
- Depends on: none
- User-visible result: The home server runs the app over HTTPS at its LAN address (also reachable from tailnet devices); the administrator signs in with password and a texted or emailed code, and signs out.
- Delivers: REQ-001, REQ-004, REQ-005, REQ-008, REQ-009, REQ-032

#### SPEC-001-UC-001: Set up the project and deploy an empty app
- As the administrator, I want the app running on the home server, so that the family can reach it at home, or away from home through the tailnet.
- Requirements: REQ-032, REQ-008
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-032: Home server deployment | the container boots | the system shall start the web and worker services and apply pending migrations | `tests/integration/deploy/test_lxc_services.py::test_req032_c1_container_boots` |
| 2 | REQ-032: Home server deployment | a device on the home network, or on the tailnet, opens the app's address | the system shall serve it over HTTPS with a certificate the device trusts | `tests/integration/deploy/test_lxc_services.py::test_req032_c2_device_home_network_tailnet_opens_app` |
| 3 | REQ-008: Home and tailnet access only | a request arrives from an address outside `ALLOWED_NETWORKS` | the system shall respond 403 without processing it | `tests/acceptance/accounts/test_network_allowlist.py::test_req008_c1_request_arrives_address_outside_allowed_networks` |
| 4 | REQ-008: Home and tailnet access only | the server starts without `ALLOWED_NETWORKS` set | the system shall refuse to start | `tests/acceptance/accounts/test_network_allowlist.py::test_req008_c2_server_starts_without_allowed_networks_set` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-001-T01 | Initialize git repo, install dev-standards (`claude-project`, local workflow with pre-push hook), `.gitignore`, `.env.example`, `CHANGELOG.md` | none |
| SPEC-001-UC-001-T02 | Scaffold Django project (uv, ruff, mypy strict, pytest, settings from env, UTC helpers, RFC 9457 handler, request ID middleware) | T01 |
| SPEC-001-UC-001-T03 | Scaffold Vite + React + TS frontend served by Django (whitenoise), shared `datetime.ts` | T01 |
| SPEC-001-UC-001-T04 | Network allowlist middleware | T02 |
| SPEC-001-UC-001-T05 | LXC setup script (`deploy/lxc/setup.sh`), systemd units, Caddy internal CA and root-certificate install guide (incl. GrapheneOS); document the Tailscale subnet route | T02, T03 |
| SPEC-001-UC-001-T06 | Staging on the MacBook Pro: Colima with the Incus runtime, `deploy/staging/` profile, and `scripts/test/staging-up.sh` that launches fresh LXC containers (app and test doubles), runs the same `setup.sh`, seeds test accounts and exports `ACCEPTANCE_BASE_URL`; `scripts/test/staging-down.sh` removes them | T05 |

#### SPEC-001-UC-002: Bootstrap the first administrator
- As the operator, I want to create the first admin from the command line, so that there is no public sign-up.
- Requirements: REQ-001
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-001: Bootstrap the first administrator | the operator runs `create-admin` with an email or mobile number and no administrator exists | the system shall create an active administrator account and print a one-time password-setup link | `tests/acceptance/accounts/test_bootstrap_admin.py::test_req001_c1_operator_runs_create_admin_email_mobile` |
| 2 | REQ-001: Bootstrap the first administrator | `create-admin` runs and an administrator already exists | the system shall refuse unless `--force` is given | `tests/acceptance/accounts/test_bootstrap_admin.py::test_req001_c2_create_admin_runs_administrator_already_exists` |
| 3 | REQ-001: Bootstrap the first administrator | anyone requests an account-creation endpoint without a valid invitation | the system shall respond 404 | `tests/acceptance/accounts/test_bootstrap_admin.py::test_req001_c3_anyone_requests_account_creation_endpoint_without` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-002-T01 | `users` model (UUIDv7, roles, Argon2) and migration | none |
| SPEC-001-UC-002-T02 | `create-admin` management command and password-setup link | T01 |

#### SPEC-001-UC-003: Sign in with password and code
- As a user, I want a code sent to my phone or email at sign-in, so that a stolen password is not enough.
- Requirements: REQ-004, REQ-005, REQ-009
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-004: Sign in with a password and an enforced second factor | a user submits a correct identifier and password | the system shall send a 6-digit code valid for 10 minutes to the user's second-factor channel and respond 202 without starting a session | `tests/acceptance/accounts/test_sign_in.py::test_req004_c1_submits_correct_identifier_password` |
| 2 | REQ-004: Sign in with a password and an enforced second factor | the user submits the correct code before it expires | the system shall start a session and respond 200 with the user's profile | `tests/acceptance/accounts/test_sign_in.py::test_req004_c2_submits_correct_code_before_expires` |
| 3 | REQ-004: Sign in with a password and an enforced second factor | a wrong identifier or password is submitted | the system shall respond 401 with the same problem detail whether or not the account exists | `tests/acceptance/accounts/test_sign_in.py::test_req004_c3_wrong_identifier_password_submitted` |
| 4 | REQ-004: Sign in with a password and an enforced second factor | a code is wrong 5 times | the system shall invalidate that challenge | `tests/acceptance/accounts/test_sign_in.py::test_req004_c4_code_wrong_5_times` |
| 5 | REQ-004: Sign in with a password and an enforced second factor | the user turns on "trust this device" at sign-in | the system shall skip the code on that device for up to 30 days (admin-configurable, never more than 30) | `tests/acceptance/accounts/test_sign_in.py::test_req004_c5_turns_trust_device_sign` |
| 6 | REQ-004: Sign in with a password and an enforced second factor | 30 days have passed since a user last entered a password and code on a device | the system shall require a full sign-in there, trusted or not | `tests/acceptance/accounts/test_sign_in.py::test_req004_c6_30_days_passed_since_last_entered` |
| 7 | REQ-005: Sessions and sign-out | a session is idle for 14 days or is 30 days old | the system shall end it, so every user signs in fully at least every 30 days | `tests/acceptance/accounts/test_sessions.py::test_req005_c1_session_idle_14_days_30_days` |
| 8 | REQ-005: Sessions and sign-out | a user signs out | the system shall end the session and respond 204 | `tests/acceptance/accounts/test_sessions.py::test_req005_c2_signs_out` |
| 9 | REQ-005: Sessions and sign-out | a request without a valid session reaches a protected endpoint | the system shall respond 401 | `tests/acceptance/accounts/test_sessions.py::test_req005_c3_request_without_valid_session_reaches_protected` |
| 10 | REQ-009: Throttle authentication | an identifier or address exceeds 10 failed sign-ins in 15 minutes | the system shall respond 429 with `Retry-After` | `tests/acceptance/accounts/test_auth_throttle.py::test_req009_c1_identifier_address_exceeds_10_failed_sign` |
| 11 | REQ-009: Throttle authentication | more than 5 codes are requested for one user in an hour | the system shall respond 429 | `tests/acceptance/accounts/test_auth_throttle.py::test_req009_c2_more_5_codes_requested_one_hour` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-003-T01 | Email and SMS client modules (timeouts, retries, test doubles) | none |
| SPEC-001-UC-003-T02 | `mfa_challenges`, `trusted_devices` models; sign-in and verification endpoints | T01 |
| SPEC-001-UC-003-T03 | Session settings, current-session and sign-out endpoints | T02 |
| SPEC-001-UC-003-T04 | Rate limiting on auth endpoints | T02 |
| SPEC-001-UC-003-T05 | `SignIn` screen with code step and "trust this device" toggle | T02 |

### SPEC-001-PHASE-02: Invite the family
- Branch: `spec-001/phase-02-invite-family`
- Depends on: SPEC-001-PHASE-01 (blocked until it merges)
- User-visible result: The administrator invites people by email or SMS; invitees set a password and sign in; everyone can reset a password and manage their own account.
- Delivers: REQ-002, REQ-003, REQ-006, REQ-007, REQ-010

#### SPEC-001-UC-004: Invite by email or SMS
- As the administrator, I want to invite family by email or text, so that only people I choose can get in.
- Requirements: REQ-002, REQ-007
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-002: Invite a designated user by email or SMS | an administrator creates an invitation with an email address | the system shall send an email containing a single-use link that expires after 72 hours | `tests/acceptance/accounts/test_invitations.py::test_req002_c1_administrator_creates_invitation_email_address` |
| 2 | REQ-002: Invite a designated user by email or SMS | an administrator creates an invitation with a mobile number | the system shall send an SMS containing a single-use link that expires after 72 hours | `tests/acceptance/accounts/test_invitations.py::test_req002_c2_administrator_creates_invitation_mobile_number` |
| 3 | REQ-002: Invite a designated user by email or SMS | an administrator revokes or re-sends an invitation | the system shall invalidate the previous link | `tests/acceptance/accounts/test_invitations.py::test_req002_c3_administrator_revokes_re_sends_invitation` |
| 4 | REQ-002: Invite a designated user by email or SMS | a non-administrator creates an invitation | the system shall respond 403 | `tests/acceptance/accounts/test_invitations.py::test_req002_c4_non_administrator_creates_invitation` |
| 5 | REQ-007: Roles and authorization | a user requests an object outside their role's access | the system shall respond 404 for reads and 403 for writes to objects they can see | `tests/acceptance/accounts/test_authorization.py::test_req007_c1_requests_object_outside_role_s_access` |
| 6 | REQ-007: Roles and authorization | a `member` requests occurrences | the system shall return only those assigned to their own member profile or to members they watch | `tests/acceptance/accounts/test_authorization.py::test_req007_c2_member_requests_occurrences` |
| 7 | REQ-007: Roles and authorization | a non-admin requests any `/v1/admin/` endpoint | the system shall respond 403 | `tests/acceptance/accounts/test_authorization.py::test_req007_c3_non_admin_requests_v1_admin_endpoint` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-004-T01 | `invitations` model and endpoints | none |
| SPEC-001-UC-004-T02 | Role permission classes and object-level checks | none |
| SPEC-001-UC-004-T03 | `AdminInvitations` screen | T01 |

#### SPEC-001-UC-005: Accept an invitation
- As an invitee, I want to set my password and confirm my contact, so that I can start using the app.
- Requirements: REQ-003
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-003: Accept an invitation | an invitee opens a valid invitation link | the system shall show the household name, role and masked destination | `tests/acceptance/accounts/test_accept_invitation.py::test_req003_c1_invitee_opens_valid_invitation_link` |
| 2 | REQ-003: Accept an invitation | an invitee submits a password of at least 12 characters that is not on the breached-password list | the system shall send a verification code to the invited destination | `tests/acceptance/accounts/test_accept_invitation.py::test_req003_c2_invitee_submits_password_least_12_characters` |
| 3 | REQ-003: Accept an invitation | the invitee enters the correct code | the system shall activate the account, mark the invitation accepted and sign the invitee in | `tests/acceptance/accounts/test_accept_invitation.py::test_req003_c3_invitee_enters_correct_code` |
| 4 | REQ-003: Accept an invitation | an expired, revoked or used invitation link is opened | the system shall respond 410 with a problem detail | `tests/acceptance/accounts/test_accept_invitation.py::test_req003_c4_expired_revoked_used_invitation_link_opened` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-005-T01 | Token preview and acceptance endpoints, breached-password list | none |
| SPEC-001-UC-005-T02 | `AcceptInvitation` screen | T01 |

#### SPEC-001-UC-006: Reset a forgotten password
- As a user, I want to reset my password with a code, so that I am not locked out.
- Requirements: REQ-006
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-006: Reset a forgotten password | a reset is requested for any identifier | the system shall respond 202 and, only if the account exists and is active, send a code | `tests/acceptance/accounts/test_password_reset.py::test_req006_c1_reset_requested_identifier` |
| 2 | REQ-006: Reset a forgotten password | the correct code and a valid new password are submitted | the system shall change the password and end all of the user's sessions and trusted devices | `tests/acceptance/accounts/test_password_reset.py::test_req006_c2_correct_code_valid_new_password_submitted` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-006-T01 | Reset endpoints | none |
| SPEC-001-UC-006-T02 | `PasswordReset` screen | T01 |

#### SPEC-001-UC-007: Manage my account
- As a user, I want to change my name, display time zone, contact, second-factor channel and password, so that my account stays current.
- Requirements: REQ-010
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-010: Manage my own account | a user changes their email or mobile number | the system shall keep the old value until the new one is verified with a code | `tests/acceptance/accounts/test_my_account.py::test_req010_c1_changes_email_mobile_number` |
| 2 | REQ-010: Manage my own account | a user changes their password | the system shall require the current password and end their other sessions | `tests/acceptance/accounts/test_my_account.py::test_req010_c2_changes_password` |
| 3 | REQ-010: Manage my own account | a user sets a preferred time zone (an IANA name such as `America/Edmonton`) | the system shall show all times to that user in that zone, while storing and exchanging them in UTC | `tests/acceptance/accounts/test_my_account.py::test_req010_c3_sets_preferred_time_zone_iana_name` |
| 4 | REQ-010: Manage my own account | a user has not chosen a time zone | the system shall use the household time zone (default `America/Edmonton`, UTC-06:00 year-round since 2026-11-01) | `tests/acceptance/accounts/test_my_account.py::test_req010_c4_not_chosen_time_zone` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-007-T01 | `/v1/me` endpoints (incl. `timezone`) and trusted-device management | none |
| SPEC-001-UC-007-T02 | `MyAccount` screen; `datetime.ts` formats in the user's zone | T01 |

### SPEC-001-PHASE-03: Family members, tasks, events and reminders
- Branch: `spec-001/phase-03-members-and-items`
- Depends on: SPEC-001-PHASE-02 (blocked until it merges)
- User-visible result: Parents use the parent console to add family members and create one-off tasks (each with a linked calendar event and reminder), calendar events and standalone reminders; everyone sees a Today view, marks tasks done or skipped and acknowledges reminders.
- Delivers: REQ-011, REQ-012, REQ-015, REQ-016, REQ-037, REQ-040, REQ-041, REQ-042

#### SPEC-001-UC-008: Manage family members
- As a guardian, I want a profile for each family member, so that I can assign them things even if they have no sign-in.
- Requirements: REQ-011
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-011: Family member profiles | a guardian creates a member with a display name and colour | the system shall return it with a UUID | `tests/acceptance/members/test_members.py::test_req011_c1_guardian_creates_member_display_name_colour` |
| 2 | REQ-011: Family member profiles | a member with history is deleted | the system shall archive it instead, keeping its history in reports | `tests/acceptance/members/test_members.py::test_req011_c2_member_history_deleted` |
| 3 | REQ-011: Family member profiles | a member has no linked account | the system shall send that member's reminders to its watchers | `tests/acceptance/members/test_members.py::test_req011_c3_member_no_linked_account` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-008-T01 | `members`, `member_watchers` models and endpoints | none |
| SPEC-001-UC-008-T02 | `Members` screen | T01 |

#### SPEC-001-UC-009: Create one-off items of three kinds
- As a parent or a kid, I want to create tasks, calendar events and reminders, so that everyone knows what is coming up.
- Requirements: REQ-012
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-012: Three kinds of item: tasks, calendar events and reminders | a user creates an item | the system shall require `type` to be `task`, `event` or `reminder`, plus a title, a start and at least one assigned member, and SHALL respond 201 with a `Location` header | `tests/acceptance/scheduling/test_items.py::test_req012_c1_creates_item` |
| 2 | REQ-012: Three kinds of item: tasks, calendar events and reminders | a `member` creates an item of any kind assigned only to their own profile | the system shall accept it with every option (recurrence, reminders, notes, duration), and SHALL respond 403 for an item assigned to anyone else | `tests/acceptance/scheduling/test_items.py::test_req012_c2_member_creates_item_kind_assigned_only` |
| 3 | REQ-012: Three kinds of item: tasks, calendar events and reminders | a `member` edits or deletes an item | the system shall allow it only for items they created; guardians and admins may edit or delete any item, including those kids created, and may add more items for any member | `tests/acceptance/scheduling/test_items.py::test_req012_c3_member_edits_deletes_item` |
| 4 | REQ-012: Three kinds of item: tasks, calendar events and reminders | an item is updated with a stale `If-Match` ETag | the system shall respond 412 | `tests/acceptance/scheduling/test_items.py::test_req012_c4_item_updated_stale_if_match_etag` |
| 5 | REQ-012: Three kinds of item: tasks, calendar events and reminders | an item is deleted | the system shall archive it and its linked items, remove their future occurrences and keep past ones | `tests/acceptance/scheduling/test_items.py::test_req012_c5_item_deleted` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-009-T01 | `items` (type, parent link), `item_assignees`, `occurrences` models; single-occurrence generation | none |
| SPEC-001-UC-009-T02 | Items endpoints with ETag/If-Match | T01 |
| SPEC-001-UC-009-T03 | `ItemEditor` screen with kind picker (no recurrence yet) | T02 |

#### SPEC-001-UC-010: Tasks come with a calendar event and a reminder
- As a parent, I want each task to appear on the calendar and remind its owner, so that I set it up once.
- Requirements: REQ-040
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-040: Tasks create a linked calendar event and reminder | a task is created | the system shall create a linked calendar event with the task's start, duration and recurrence, and a linked reminder at the task's start (or the reminders given in the request) | `tests/acceptance/scheduling/test_tasks.py::test_req040_c1_task_created` |
| 2 | REQ-040: Tasks create a linked calendar event and reminder | a task's schedule changes | the system shall apply the same change to its linked event and reminders | `tests/acceptance/scheduling/test_tasks.py::test_req040_c2_task_s_schedule_changes` |
| 3 | REQ-040: Tasks create a linked calendar event and reminder | a task occurrence is completed or skipped | the system shall stop its linked reminders for that occurrence and show the status on the calendar event | `tests/acceptance/scheduling/test_tasks.py::test_req040_c3_task_occurrence_completed_skipped` |
| 4 | REQ-040: Tasks create a linked calendar event and reminder | any user, including a member for their own task, creates a task | the system shall set `counts_for_rewards` to true; only a guardian or admin can turn it off | `tests/acceptance/scheduling/test_tasks.py::test_req040_c4_including_member_own_task_creates_task` |
| 5 | REQ-040: Tasks create a linked calendar event and reminder | a user edits a linked event's time directly | the system shall respond 409 and point to the task, because the task owns the schedule | `tests/acceptance/scheduling/test_tasks.py::test_req040_c5_edits_linked_event_s_time_directly` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-010-T01 | Task service creating and syncing linked event and reminder items | none |
| SPEC-001-UC-010-T02 | Task status on calendar entries; reward flag rules | T01 |

#### SPEC-001-UC-011: Calendar events with reminders
- As a family member, I want appointments on the calendar with reminders before them, so that nobody forgets a lesson.
- Requirements: REQ-041
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-041: Calendar events with optional reminders | an event is created with reminders | the system shall create one linked reminder per entry, each at its offset before the event (e.g. 1 day, 1 hour) | `tests/acceptance/scheduling/test_events.py::test_req041_c1_event_created_reminders` |
| 2 | REQ-041: Calendar events with optional reminders | an event occurrence is cancelled | the system shall cancel its reminders for that occurrence | `tests/acceptance/scheduling/test_events.py::test_req041_c2_event_occurrence_cancelled` |
| 3 | REQ-041: Calendar events with optional reminders | events are reported | the system shall exclude them from completion reports and rewards | `tests/acceptance/scheduling/test_events.py::test_req041_c3_events_reported` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-011-T01 | Event reminder links and cancellation endpoint | none |
| SPEC-001-UC-011-T02 | Reminder list in `ItemEditor` for events | T01 |

#### SPEC-001-UC-012: Standalone reminders
- As a kid, I want a reminder for anything, like studying or calling a friend, so that I remember without making it a task.
- Requirements: REQ-042
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-042: Standalone reminders | a standalone reminder's time arrives | the system shall notify its member on their channels | `tests/acceptance/scheduling/test_reminders_standalone.py::test_req042_c1_standalone_reminder_s_time_arrives` |
| 2 | REQ-042: Standalone reminders | the member acknowledges it | the system shall stop repeats for that occurrence and mark it `acknowledged` | `tests/acceptance/scheduling/test_reminders_standalone.py::test_req042_c2_member_acknowledges` |
| 3 | REQ-042: Standalone reminders | a reminder occurrence is never acknowledged | the system shall mark it `expired` after its repeats end, with no reward penalty | `tests/acceptance/scheduling/test_reminders_standalone.py::test_req042_c3_reminder_occurrence_never_acknowledged` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-012-T01 | Acknowledgement endpoint and `expired` handling in `mark_missed` | none |
| SPEC-001-UC-012-T02 | Acknowledge button on `Today` | T01 |

#### SPEC-001-UC-013: See today's agenda
- As a family member, I want to see what is due today, so that I know what to do next.
- Requirements: REQ-015
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-015: Agenda and calendar | a user requests occurrences for a range | the system shall return those they may see, ordered by time, paginated by cursor | `tests/acceptance/scheduling/test_agenda.py::test_req015_c1_requests_occurrences_range` |
| 2 | REQ-015: Agenda and calendar | a task occurrence is still pending after its due time plus the task's grace period | the system shall mark it `missed` | `tests/acceptance/scheduling/test_agenda.py::test_req015_c2_task_occurrence_still_pending_after_due` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-013-T01 | Occurrence list endpoint and visibility filter | none |
| SPEC-001-UC-013-T02 | Huey worker, `mark_missed` job, heartbeat | none |
| SPEC-001-UC-013-T03 | `Today` screen | T01 |

#### SPEC-001-UC-014: Complete, skip, undo, reschedule
- As a family member, I want to tick things off, so that everyone sees they are done.
- Requirements: REQ-016
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-016: Complete, skip, undo and reschedule tasks | an allowed user completes a task occurrence | the system shall record who completed it and when, and stop its reminders | `tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c1_allowed_completes_task_occurrence` |
| 2 | REQ-016: Complete, skip, undo and reschedule tasks | a user skips a task occurrence with a reason | the system shall mark it `skipped` | `tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c2_skips_task_occurrence_reason` |
| 3 | REQ-016: Complete, skip, undo and reschedule tasks | a completion is undone within 24 hours | the system shall return the occurrence to `pending` or `missed` | `tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c3_completion_undone_within_24_hours` |
| 4 | REQ-016: Complete, skip, undo and reschedule tasks | a single occurrence is rescheduled | the system shall move it, and for a task its linked event and reminders, without changing the series | `tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c4_single_occurrence_rescheduled` |
| 5 | REQ-016: Complete, skip, undo and reschedule tasks | someone tries to complete an event or reminder occurrence | the system shall respond 422 | `tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c5_someone_tries_complete_event_reminder_occurrence` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-014-T01 | Completion, skip, undo and patch endpoints | none |
| SPEC-001-UC-014-T02 | One-tap complete and skip in `Today` | T01 |

#### SPEC-001-UC-015: Use the parent console
- As a parent, I want one console to manage everyone's schedules and reminders, so that I can set up and adjust the family's routine.
- Requirements: REQ-037
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-037: Parent console | a guardian opens the console | the system shall show Members, Schedules, Rewards and Reports, and hide System | `tests/acceptance/scheduling/test_parent_console.py::test_req037_c1_guardian_opens_console` |
| 2 | REQ-037: Parent console | an admin opens the console | the system shall also show System | `tests/acceptance/scheduling/test_parent_console.py::test_req037_c2_admin_opens_console` |
| 3 | REQ-037: Parent console | a member opens a console address | the system shall show their own Today view instead | `tests/acceptance/scheduling/test_parent_console.py::test_req037_c3_member_opens_console_address` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-015-T01 | Console layout and role-based navigation | none |
| SPEC-001-UC-015-T02 | `ConsoleSchedules` (all members' items, incl. kids' own) and `ConsoleMembers` | T01 |
| SPEC-001-UC-015-T03 | Move invitations screen under System | T01 |

### SPEC-001-PHASE-04: Recurring schedules and task rotation
- Branch: `spec-001/phase-04-recurrence`
- Depends on: SPEC-001-PHASE-03 (blocked until it merges)
- User-visible result: Tasks, events and reminders repeat by minute, hour, day, week or month in household time, tasks can rotate between family members, and kids add and configure their own tasks and reminders.
- Delivers: REQ-013, REQ-014, REQ-036

#### SPEC-001-UC-016: Repeat items
- As a guardian, I want items to repeat, so that I do not re-enter daily chores and reminders.
- Requirements: REQ-013
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-013: One-off and recurring schedules | an item is saved without a recurrence | the system shall create exactly one occurrence | `tests/acceptance/scheduling/test_recurrence.py::test_req013_c1_item_saved_without_recurrence` |
| 2 | REQ-013: One-off and recurring schedules | an item has a recurrence with frequency minutely, hourly, daily, weekly or monthly | the system shall create occurrences for the next 60 days and extend the window daily | `tests/acceptance/scheduling/test_recurrence.py::test_req013_c2_item_recurrence_frequency_minutely_hourly_daily` |
| 3 | REQ-013: One-off and recurring schedules | a minutely recurrence has an interval under 5 minutes | the system shall respond 422 | `tests/acceptance/scheduling/test_recurrence.py::test_req013_c3_minutely_recurrence_interval_under_5_minutes` |
| 4 | REQ-013: One-off and recurring schedules | a recurring item's rule or start changes | the system shall regenerate future pending occurrences and leave completed, skipped, acknowledged and past ones unchanged | `tests/acceptance/scheduling/test_recurrence.py::test_req013_c4_recurring_item_s_rule_start_changes` |
| 5 | REQ-013: One-off and recurring schedules | the household time zone observes daylight saving | the system shall keep occurrences at the same local time | `tests/acceptance/scheduling/test_recurrence.py::test_req013_c5_household_time_zone_observes_daylight_saving` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-016-T01 | Recurrence expansion service (dateutil + zoneinfo), `extend_occurrences` job | none |
| SPEC-001-UC-016-T02 | Regeneration on edit and on time-zone change | T01 |
| SPEC-001-UC-016-T03 | Recurrence builder in `ItemEditor` (minute, hour, day, week, month; active window) | T01 |

#### SPEC-001-UC-017: Rotate and share tasks
- As a guardian, I want chores to take turns or be shared, so that work is fair.
- Requirements: REQ-014
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-014: Task assignment modes and rotation | a task uses `rotate` | the system shall assign successive occurrences to the next assignee in order | `tests/acceptance/scheduling/test_assignment_modes.py::test_req014_c1_task_uses_rotate` |
| 2 | REQ-014: Task assignment modes and rotation | a task uses `any` and one assignee completes it | the system shall mark it done for all | `tests/acceptance/scheduling/test_assignment_modes.py::test_req014_c2_task_uses_one_assignee_completes` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-017-T01 | Assignment-mode resolution in generation | none |
| SPEC-001-UC-017-T02 | Mode picker in `ItemEditor` | T01 |

#### SPEC-001-UC-018: Kids add their own tasks, events and reminders
- As a kid, I want to add my own task, event or reminder in a few taps and tweak it later, so that I can organize my own things.
- Requirements: REQ-036
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-036: Quick add for kids' own tasks, events and reminders | a member opens quick add | the system shall ask only for kind, title, time, repeat preset and optional end date, with sensible defaults (reminder, today, next whole hour, once) | `tests/acceptance/scheduling/test_quick_add.py::test_req036_c1_member_opens_quick_add` |
| 2 | REQ-036: Quick add for kids' own tasks, events and reminders | a member saves a quick task | the system shall create it for their own profile with its linked event and reminder, counting toward rewards | `tests/acceptance/scheduling/test_quick_add.py::test_req036_c2_member_saves_quick_task` |
| 3 | REQ-036: Quick add for kids' own tasks, events and reminders | a member opens one of their own items | the system shall let them change any of its settings in the full editor | `tests/acceptance/scheduling/test_quick_add.py::test_req036_c3_member_opens_one_own_items` |
| 4 | REQ-036: Quick add for kids' own tasks, events and reminders | a guardian changes or deletes an item a kid created | the system shall notify the kid of the change | `tests/acceptance/scheduling/test_quick_add.py::test_req036_c4_guardian_changes_deletes_item_kid_created` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-018-T01 | Preset-to-RRULE mapping (shared with `ItemEditor`) | none |
| SPEC-001-UC-018-T02 | `QuickAdd` screen and "+ Add" button; full `ItemEditor` for members' own items | T01 |
| SPEC-001-UC-018-T03 | Change notice to the kid (in-app now; on channels once phase 05 ships) | T01 |

### SPEC-001-PHASE-05: Reminder notifications
- Branch: `spec-001/phase-05-reminders`
- Depends on: SPEC-001-PHASE-04 (blocked until it merges)
- User-visible result: Family members get reminders by ntfy, Telegram, email, SMS or browser push, with quiet hours and repeat-until-done nags; works on GrapheneOS phones without Google services.
- Delivers: REQ-018, REQ-019, REQ-020, REQ-033, REQ-034, REQ-035

#### SPEC-001-UC-019: Get reminded
- As a family member, I want a reminder when something is due, so that I do not forget.
- Requirements: REQ-018
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-018: Reminder notifications | a reminder's send time arrives and it is still relevant (its task occurrence is pending, its event is not cancelled, or it is standalone and unacknowledged) | the system shall send it on each channel the recipient has enabled within 60 seconds | `tests/acceptance/notifications/test_reminders.py::test_req018_c1_reminder_s_send_time_arrives_still` |
| 2 | REQ-018: Reminder notifications | a reminder has `repeat_every_minutes` | the system shall repeat it until its task is completed or skipped, it is acknowledged, or `repeat_max` is reached | `tests/acceptance/notifications/test_reminders.py::test_req018_c2_reminder_repeat_every_minutes` |
| 3 | REQ-018: Reminder notifications | a delivery fails | the system shall retry up to 3 times with backoff and record the failure | `tests/acceptance/notifications/test_reminders.py::test_req018_c3_delivery_fails` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-019-T01 | Email client reuse and `notifications` model, `queue_reminders` and `send_notification` jobs | none |
| SPEC-001-UC-019-T02 | Reminder editing in `ItemEditor` | T01 |

#### SPEC-001-UC-020: Get reminders through ntfy
- As a family member on GrapheneOS, I want reminders in the ntfy app, so that they arrive without Google services.
- Requirements: REQ-033
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-033: ntfy notifications | a user enables ntfy | the system shall give them a private topic and a subscribe link or QR code | `tests/acceptance/notifications/test_ntfy.py::test_req033_c1_enables_ntfy` |
| 2 | REQ-033: ntfy notifications | a reminder is due for a user with ntfy enabled | the system shall publish it to their topic with the title, time and a link that opens the occurrence | `tests/acceptance/notifications/test_ntfy.py::test_req033_c2_reminder_due_ntfy_enabled` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-020-T01 | ntfy server in the container (auth on, private topics) and ntfy client module | none |
| SPEC-001-UC-020-T02 | ntfy subscription endpoints and QR code in `NotificationSettings` | T01 |

#### SPEC-001-UC-021: Get reminders on Telegram
- As a family member, I want reminders in Telegram with a Done button, so that I can tick things off from the message.
- Requirements: REQ-034
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-034: Telegram notifications | a user starts linking | the system shall give a one-time link to the bot that expires after 15 minutes, and SHALL link the chat when the user presses Start | `tests/acceptance/notifications/test_telegram.py::test_req034_c1_starts_linking` |
| 2 | REQ-034: Telegram notifications | a reminder is due for a linked user with Telegram enabled | the system shall send it to their chat with Done and Snooze 10 min buttons | `tests/acceptance/notifications/test_telegram.py::test_req034_c2_reminder_due_linked_telegram_enabled` |
| 3 | REQ-034: Telegram notifications | the user presses Done | the system shall complete the occurrence as that user, applying the same permission checks as the app | `tests/acceptance/notifications/test_telegram.py::test_req034_c3_presses_done` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-021-T01 | Telegram client module and `telegram_poll` long-polling job | none |
| SPEC-001-UC-021-T02 | Link endpoints and `NotificationSettings` section | T01 |
| SPEC-001-UC-021-T03 | Done and Snooze callbacks | T01 |

#### SPEC-001-UC-022: Choose an SMS provider
- As the administrator, I want SMS to be optional and swappable, so that I control cost.
- Requirements: REQ-035
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-035: Pluggable SMS provider | the SMS provider is `none` | the system shall hide SMS everywhere and refuse SMS invitations with 422 | `tests/acceptance/notifications/test_sms_provider.py::test_req035_c1_sms_provider_none` |
| 2 | REQ-035: Pluggable SMS provider | the provider is changed | the system shall use the new provider for the next message without a restart | `tests/acceptance/notifications/test_sms_provider.py::test_req035_c2_provider_changed` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-022-T01 | SMS provider interface with `twilio`, `android_gateway` and `none` implementations | none |
| SPEC-001-UC-022-T02 | Provider setting wired into invitations, codes and reminders | T01 |

#### SPEC-001-UC-023: Control my notifications
- As a user, I want to choose channels and quiet hours, so that reminders do not wake me.
- Requirements: REQ-019, REQ-020
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-019: Notification preferences and quiet hours | a reminder falls within the recipient's quiet hours and the item is not marked urgent | the system shall send it when quiet hours end | `tests/acceptance/notifications/test_preferences.py::test_req019_c1_reminder_falls_within_recipient_s_quiet` |
| 2 | REQ-019: Notification preferences and quiet hours | a user turns a channel off | the system shall stop using it for that user | `tests/acceptance/notifications/test_preferences.py::test_req019_c2_turns_channel_off` |
| 3 | REQ-020: Browser push subscriptions | a client registers a push subscription | the system shall store it for the signed-in user and use it for push reminders | `tests/acceptance/notifications/test_push_subscriptions.py::test_req020_c1_client_registers_push_subscription` |
| 4 | REQ-020: Browser push subscriptions | the push service reports a subscription gone (404 or 410) | the system shall delete it | `tests/acceptance/notifications/test_push_subscriptions.py::test_req020_c2_push_service_reports_subscription_gone_404` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-023-T01 | Preferences and browser push-subscription endpoints, VAPID client | none |
| SPEC-001-UC-023-T02 | Service worker push handling, `NotificationSettings` screen | T01 |
| SPEC-001-UC-023-T03 | Acceptance tests for the phase's channels against the staging doubles | T02 |

### SPEC-001-PHASE-06: Music practice and calendar
- Branch: `spec-001/phase-06-practice-calendar`
- Depends on: SPEC-001-PHASE-05 (blocked until it merges)
- User-visible result: Practice items record minutes per instrument, unscheduled practice can be logged, and a week/month calendar shows events.
- Delivers: REQ-017

#### SPEC-001-UC-024: Log music practice
- As a parent, I want practice minutes recorded, so that I can see progress.
- Requirements: REQ-017
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-017: Music practice tasks | a practice task occurrence is completed with `practice_minutes` | the system shall store the minutes against the member and instrument | `tests/acceptance/scheduling/test_practice.py::test_req017_c1_practice_task_occurrence_completed_practice_minutes` |
| 2 | REQ-017: Music practice tasks | a user logs an unscheduled practice session | the system shall store it and include it in practice reports | `tests/acceptance/scheduling/test_practice.py::test_req017_c2_logs_unscheduled_practice_session` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-024-T01 | `practice_sessions` model and endpoints | none |
| SPEC-001-UC-024-T02 | Practice timer and `PracticeLog` screen | T01 |
| SPEC-001-UC-024-T03 | Acceptance tests for practice | T01 |

#### SPEC-001-UC-025: See the family calendar
- As a family member, I want a week and month view, so that I can plan around events.
- Requirements: REQ-015
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-015: Agenda and calendar (also in an earlier use case) | a user requests occurrences for a range | the system shall return those they may see, ordered by time, paginated by cursor | `tests/acceptance/scheduling/test_agenda.py::test_req015_c1_requests_occurrences_range` |
| 2 | REQ-015: Agenda and calendar (also in an earlier use case) | a task occurrence is still pending after its due time plus the task's grace period | the system shall mark it `missed` | `tests/acceptance/scheduling/test_agenda.py::test_req015_c2_task_occurrence_still_pending_after_due` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-025-T01 | `Calendar` screen (week/month) on the occurrences endpoint | none |

### SPEC-001-PHASE-07: Reports and trends
- Branch: `spec-001/phase-07-reports`
- Depends on: SPEC-001-PHASE-06 (blocked until it merges)
- User-visible result: A dashboard and reports show completion, on-time rate, practice minutes and streaks over time, with CSV export.
- Delivers: REQ-021, REQ-022, REQ-023, REQ-024

#### SPEC-001-UC-026: See completion trends
- As a parent, I want task trends per child and per task, so that I can see who needs help.
- Requirements: REQ-021
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-021: Completion trends | a user requests a completion report for a range and interval | the system shall return one bucket per interval per group, including empty buckets | `tests/acceptance/reports/test_completion_report.py::test_req021_c1_requests_completion_report_range_interval` |
| 2 | REQ-021: Completion trends | a `member` requests a report | the system shall include only their own and watched members' data | `tests/acceptance/reports/test_completion_report.py::test_req021_c2_member_requests_report` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-026-T01 | Report aggregation service (SQL, household-local buckets) | none |
| SPEC-001-UC-026-T02 | Completion endpoint | T01 |
| SPEC-001-UC-026-T03 | `Reports` screen charts | T02 |

#### SPEC-001-UC-027: See practice trends
- As a parent, I want minutes against targets over time, so that I can encourage practice.
- Requirements: REQ-022
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-022: Practice trends | a practice report is requested | the system shall return total minutes, target minutes and session count per interval | `tests/acceptance/reports/test_practice_report.py::test_req022_c1_practice_report_requested` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-027-T01 | Practice report endpoint and chart | none |

#### SPEC-001-UC-028: Dashboard and streaks
- As a family member, I want to see today's progress and streaks, so that keeping it up feels rewarding.
- Requirements: REQ-023
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-023: Streaks and summary | a summary is requested | the system shall return per member: due today, done today, current streak and best streak | `tests/acceptance/reports/test_summary.py::test_req023_c1_summary_requested` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-028-T01 | Streak calculation, summary and streaks endpoints | none |
| SPEC-001-UC-028-T02 | `Dashboard` screen | T01 |

#### SPEC-001-UC-029: Export CSV
- As a parent, I want CSV exports, so that I can keep or analyze the data elsewhere.
- Requirements: REQ-024
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-024: CSV export | a report is requested with `format=csv` | the system shall return `text/csv` with a header row and the same data as the JSON report | `tests/acceptance/reports/test_csv_export.py::test_req024_c1_report_requested_format_csv` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-029-T01 | CSV export endpoint and download buttons | none |
| SPEC-001-UC-029-T02 | Acceptance tests for the phase's reports | T01 |

### SPEC-001-PHASE-08: System pages in the console
- Branch: `spec-001/phase-08-system-pages`
- Depends on: SPEC-001-PHASE-05 (blocked until it merges)
- User-visible result: In the console's System section, administrators manage users and settings, see the audit and delivery logs, and take and download backups.
- Delivers: REQ-025, REQ-026, REQ-027, REQ-028, REQ-029

#### SPEC-001-UC-030: Manage users
- As the administrator, I want to change roles and disable accounts, so that access stays right.
- Requirements: REQ-025
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-025: Manage users | an administrator disables a user | the system shall end the user's sessions and refuse their sign-in | `tests/acceptance/admin/test_manage_users.py::test_req025_c1_administrator_disables` |
| 2 | REQ-025: Manage users | an administrator would remove the last active administrator | the system shall respond 409 | `tests/acceptance/admin/test_manage_users.py::test_req025_c2_administrator_would_remove_last_active_administrator` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-030-T01 | Admin user endpoints | none |
| SPEC-001-UC-030-T02 | `AdminUsers` screen | T01 |

#### SPEC-001-UC-031: Manage settings
- As the administrator, I want to set the household time zone and check messaging, so that reminders work.
- Requirements: REQ-026
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-026: System settings | an administrator changes the household time zone | the system shall regenerate future pending occurrences | `tests/acceptance/admin/test_settings.py::test_req026_c1_administrator_changes_household_time_zone` |
| 2 | REQ-026: System settings | an administrator sends a test message | the system shall report delivery success or the provider's error | `tests/acceptance/admin/test_settings.py::test_req026_c2_administrator_sends_test_message` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-031-T01 | Settings and test-message endpoints | none |
| SPEC-001-UC-031-T02 | `AdminSettings` screen | T01 |

#### SPEC-001-UC-032: Review the audit log
- As the administrator, I want a record of sign-ins and changes, so that I can spot problems.
- Requirements: REQ-027
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-027: Audit log | a sign-in, failed sign-in, invitation, role change, password change or settings change happens | the system shall record actor, action, target, address and time | `tests/acceptance/admin/test_audit_log.py::test_req027_c1_sign_failed_sign_invitation_role_change` |
| 2 | REQ-027: Audit log | an administrator lists audit events | the system shall return them newest first, filterable by action and actor | `tests/acceptance/admin/test_audit_log.py::test_req027_c2_administrator_lists_audit_events` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-032-T01 | Audit recorder (signals in accounts, invitations, settings) | none |
| SPEC-001-UC-032-T02 | Audit endpoint and `AdminAudit` screen | T01 |

#### SPEC-001-UC-033: Back up and check health
- As the administrator, I want nightly backups and a health view, so that family data is safe.
- Requirements: REQ-028, REQ-029
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-028: Backups | the nightly backup time arrives | the system shall write `backup_<compact UTC>.db` and delete backups older than 30 days | `tests/acceptance/admin/test_backups.py::test_req028_c1_nightly_backup_time_arrives` |
| 2 | REQ-028: Backups | an administrator requests a backup | the system shall respond 202 and list it once written | `tests/acceptance/admin/test_backups.py::test_req028_c2_administrator_requests_backup` |
| 3 | REQ-029: Delivery log and health | an administrator lists notifications with `status=failed` | the system shall return failed deliveries with the provider error | `tests/acceptance/admin/test_health.py::test_req029_c1_administrator_lists_notifications_status_failed` |
| 4 | REQ-029: Delivery log and health | `GET /v1/health` is called | the system shall respond 200 with database and worker status and no personal data | `tests/acceptance/admin/test_health.py::test_req029_c2_get_v1_health_called` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-033-T01 | Backup job and endpoints | none |
| SPEC-001-UC-033-T02 | Delivery log and health endpoints | none |
| SPEC-001-UC-033-T03 | `AdminBackups`, `AdminDeliveries` screens | T01, T02 |

### SPEC-001-PHASE-09: Installable app and Android APK
- Branch: `spec-001/phase-09-pwa-android`
- Depends on: SPEC-001-PHASE-05 (blocked until it merges)
- User-visible result: The app installs as a PWA on phones and PCs, and a sideloaded Android APK shows reminders as system notifications through UnifiedPush, including on GrapheneOS without Google services.
- Delivers: REQ-030, REQ-031

#### SPEC-001-UC-034: Install the web app
- As a family member, I want to install the app on my phone, so that it opens like any other app.
- Requirements: REQ-030
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-030: Responsive, installable web app | the app is opened at widths from 360 px to 1920 px | the system shall show every screen without horizontal scrolling | `tests/acceptance/clients/test_web_app.py::test_req030_c1_app_opened_widths_360_px_1920` |
| 2 | REQ-030: Responsive, installable web app | a supported browser visits over HTTPS | the system shall offer installation and show cached screens while offline, read-only | `tests/acceptance/clients/test_web_app.py::test_req030_c2_supported_browser_visits_over_https` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-034-T01 | PWA manifest, icons, offline caching via `vite-plugin-pwa` | none |

#### SPEC-001-UC-035: Use the Android app
- As a family member with a GrapheneOS phone, I want the app to show reminders as phone notifications, so that I see them at home or on the tailnet.
- Requirements: REQ-031
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-031: Sideloaded Android app | the APK is installed on a phone with a UnifiedPush distributor (ntfy) and the user signs in | the system shall register for notifications and show reminders as Android notifications, with no Google services required | `tests/acceptance/clients/test_android_app.py::test_req031_c1_apk_installed_phone_unifiedpush_distributor_ntfy` |
| 2 | REQ-031: Sideloaded Android app | the phone is not on the home network or tailnet | the system shall show a clear "not connected" screen | `tests/acceptance/clients/test_android_app.py::test_req031_c2_phone_not_home_network_tailnet` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-035-T01 | Capacitor project and build script | none |
| SPEC-001-UC-035-T02 | UnifiedPush connector registering with the ntfy distributor | T01 |
| SPEC-001-UC-035-T03 | Not-connected screen and signed release APK | T01 |

### SPEC-001-PHASE-10: Rewards and points
- Branch: `spec-001/phase-10-rewards`
- Depends on: SPEC-001-PHASE-05 (blocked until it merges)
- User-visible result: Kids earn points for days and weeks with every task done (their own tasks included) and lose points for tasks missed at week's end; parents see balances, adjust points and record redemptions.
- Delivers: REQ-038, REQ-039

#### SPEC-001-UC-036: Earn and lose points automatically
- As a kid, I want points for keeping up, so that finishing everything feels worth it.
- Requirements: REQ-038
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-038: Reward points | a household-local day ends and every counting task occurrence due that day for a member was done that day | the system shall add the daily reward (default +10) to that member's points | `tests/acceptance/rewards/test_reward_points.py::test_req038_c1_household_local_day_ends_every_counting` |
| 2 | REQ-038: Reward points | a household-local week (Monday to Sunday) ends and every counting task occurrence due that week for a member is done | the system shall add the weekly reward (default +20) | `tests/acceptance/rewards/test_reward_points.py::test_req038_c2_household_local_week_monday_sunday_ends` |
| 3 | REQ-038: Reward points | a week ends | the system shall subtract the missed penalty (default 5) for each counting task occurrence of that member still `missed` or `pending` | `tests/acceptance/rewards/test_reward_points.py::test_req038_c3_week_ends` |
| 4 | REQ-038: Reward points | a member had no counting task occurrences in a day or week | the system shall award nothing for that period | `tests/acceptance/rewards/test_reward_points.py::test_req038_c4_member_had_no_counting_task_occurrences` |
| 5 | REQ-038: Reward points | a guardian skips a task occurrence | the system shall treat it as excused (not counted), and WHEN a member skips one THE SYSTEM SHALL treat it as not done | `tests/acceptance/rewards/test_reward_points.py::test_req038_c5_guardian_skips_task_occurrence` |
| 6 | REQ-038: Reward points | a period has been evaluated | the system shall not evaluate it again, so later completions do not change its points | `tests/acceptance/rewards/test_reward_points.py::test_req038_c6_period_been_evaluated` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-036-T01 | `points_ledger` model, `counts_for_rewards` field, reward settings | none |
| SPEC-001-UC-036-T02 | Daily and weekly evaluation jobs (idempotent per member and period) | T01 |
| SPEC-001-UC-036-T03 | "Counts for rewards" toggle in `ItemEditor` | T01 |

#### SPEC-001-UC-037: See and manage points
- As a parent, I want to see balances and adjust or redeem points, so that rewards stay fair and fun.
- Requirements: REQ-039
- Acceptance criteria:

| # | Given | When | Then | Tests |
|---|---|---|---|---|
| 1 | REQ-039: Points balance, history and adjustments | a user requests balances | the system shall return each visible member's current balance and this week's earned and lost points | `tests/acceptance/rewards/test_points_ledger.py::test_req039_c1_requests_balances` |
| 2 | REQ-039: Points balance, history and adjustments | a guardian adds an adjustment or redemption with a note | the system shall record it in the ledger and update the balance | `tests/acceptance/rewards/test_points_ledger.py::test_req039_c2_guardian_adds_adjustment_redemption_note` |
| 3 | REQ-039: Points balance, history and adjustments | a member tries to add a ledger entry | the system shall respond 403 | `tests/acceptance/rewards/test_points_ledger.py::test_req039_c3_member_tries_add_ledger_entry` |
| 4 | REQ-039: Points balance, history and adjustments | a member earns or loses points | the system shall notify them with the reason | `tests/acceptance/rewards/test_points_ledger.py::test_req039_c4_member_earns_loses_points` |

- Tasks:

| Task | Summary | Depends on |
|---|---|---|
| SPEC-001-UC-037-T01 | Points endpoints | none |
| SPEC-001-UC-037-T02 | `Points` screen for kids | T01 |
| SPEC-001-UC-037-T03 | `ConsoleRewards` (balances, ledger, adjustments, point values) | T01 |
| SPEC-001-UC-037-T04 | Points notifications | T01 |

## Coverage
<!-- Every acceptance criterion in the spec maps to at least one use case. -->
| Spec requirement | Use cases |
|---|---|
| REQ-001 | SPEC-001-UC-002 |
| REQ-002 | SPEC-001-UC-004 |
| REQ-003 | SPEC-001-UC-005 |
| REQ-004 | SPEC-001-UC-003 |
| REQ-005 | SPEC-001-UC-003 |
| REQ-006 | SPEC-001-UC-006 |
| REQ-007 | SPEC-001-UC-004 |
| REQ-008 | SPEC-001-UC-001 |
| REQ-009 | SPEC-001-UC-003 |
| REQ-010 | SPEC-001-UC-007 |
| REQ-011 | SPEC-001-UC-008 |
| REQ-012 | SPEC-001-UC-009 |
| REQ-013 | SPEC-001-UC-016 |
| REQ-014 | SPEC-001-UC-017 |
| REQ-015 | SPEC-001-UC-013, SPEC-001-UC-025 |
| REQ-016 | SPEC-001-UC-014 |
| REQ-017 | SPEC-001-UC-024 |
| REQ-018 | SPEC-001-UC-019 |
| REQ-019 | SPEC-001-UC-023 |
| REQ-020 | SPEC-001-UC-023 |
| REQ-021 | SPEC-001-UC-026 |
| REQ-022 | SPEC-001-UC-027 |
| REQ-023 | SPEC-001-UC-028 |
| REQ-024 | SPEC-001-UC-029 |
| REQ-025 | SPEC-001-UC-030 |
| REQ-026 | SPEC-001-UC-031 |
| REQ-027 | SPEC-001-UC-032 |
| REQ-028 | SPEC-001-UC-033 |
| REQ-029 | SPEC-001-UC-033 |
| REQ-030 | SPEC-001-UC-034 |
| REQ-031 | SPEC-001-UC-035 |
| REQ-032 | SPEC-001-UC-001 |
| REQ-033 | SPEC-001-UC-020 |
| REQ-034 | SPEC-001-UC-021 |
| REQ-035 | SPEC-001-UC-022 |
| REQ-036 | SPEC-001-UC-018 |
| REQ-037 | SPEC-001-UC-015 |
| REQ-038 | SPEC-001-UC-036 |
| REQ-039 | SPEC-001-UC-037 |
| REQ-040 | SPEC-001-UC-010 |
| REQ-041 | SPEC-001-UC-011 |
| REQ-042 | SPEC-001-UC-012 |

## Status
<!-- One row per task. PR is the phase PR. States: Not started · Blocked · In progress · Done · Released · Deprecated -->
| Phase | Use case | Task | Phase PR | State |
|---|---|---|---|---|
| PHASE-01 | UC-001 | T01 | #3 | Released |
| PHASE-01 | UC-001 | T02 | #3 | Released |
| PHASE-01 | UC-001 | T03 | #3 | Released |
| PHASE-01 | UC-001 | T04 | #3 | Released |
| PHASE-01 | UC-001 | T05 | #3 | Released |
| PHASE-01 | UC-001 | T06 | #3 | Released |
| PHASE-01 | UC-002 | T01 | #3 | Released |
| PHASE-01 | UC-002 | T02 | #3 | Released |
| PHASE-01 | UC-003 | T01 | #3 | Released |
| PHASE-01 | UC-003 | T02 | #3 | Released |
| PHASE-01 | UC-003 | T03 | #3 | Released |
| PHASE-01 | UC-003 | T04 | #3 | Released |
| PHASE-01 | UC-003 | T05 | #3 | Released |
| PHASE-02 | UC-004 | T01 | #4 | Released |
| PHASE-02 | UC-004 | T02 | #4 | Released |
| PHASE-02 | UC-004 | T03 | #4 | Released |
| PHASE-02 | UC-005 | T01 | #4 | Released |
| PHASE-02 | UC-005 | T02 | #4 | Released |
| PHASE-02 | UC-006 | T01 | #4 | Released |
| PHASE-02 | UC-006 | T02 | #4 | Released |
| PHASE-02 | UC-007 | T01 | #4 | Released |
| PHASE-02 | UC-007 | T02 | #4 | Released |
| PHASE-03 | UC-008 | T01 | #5 | Released |
| PHASE-03 | UC-008 | T02 | #5 | Released |
| PHASE-03 | UC-009 | T01 | #5 | Released |
| PHASE-03 | UC-009 | T02 | #5 | Released |
| PHASE-03 | UC-009 | T03 | #5 | Released |
| PHASE-03 | UC-010 | T01 | #5 | Released |
| PHASE-03 | UC-010 | T02 | #5 | Released |
| PHASE-03 | UC-011 | T01 | #5 | Released |
| PHASE-03 | UC-011 | T02 | #5 | Released |
| PHASE-03 | UC-012 | T01 | #5 | Released |
| PHASE-03 | UC-012 | T02 | #5 | Released |
| PHASE-03 | UC-013 | T01 | #5 | Released |
| PHASE-03 | UC-013 | T02 | #5 | Released |
| PHASE-03 | UC-013 | T03 | #5 | Released |
| PHASE-03 | UC-014 | T01 | #5 | Released |
| PHASE-03 | UC-014 | T02 | #5 | Released |
| PHASE-03 | UC-015 | T01 | #5 | Released |
| PHASE-03 | UC-015 | T02 | #5 | Released |
| PHASE-03 | UC-015 | T03 | #5 | Released |
| PHASE-04 | UC-016 | T01 | #6 | Released |
| PHASE-04 | UC-016 | T02 | #6 | Released |
| PHASE-04 | UC-016 | T03 | #6 | Released |
| PHASE-04 | UC-017 | T01 | #6 | Released |
| PHASE-04 | UC-017 | T02 | #6 | Released |
| PHASE-04 | UC-018 | T01 | #6 | Released |
| PHASE-04 | UC-018 | T02 | #6 | Released |
| PHASE-04 | UC-018 | T03 | #6 | Released |
| PHASE-05 | UC-019 | T01 | #7 | Released |
| PHASE-05 | UC-019 | T02 | #7 | Released |
| PHASE-05 | UC-020 | T01 | #7 | Released |
| PHASE-05 | UC-020 | T02 | #7 | Released |
| PHASE-05 | UC-021 | T01 | #7 | Released |
| PHASE-05 | UC-021 | T02 | #7 | Released |
| PHASE-05 | UC-021 | T03 | #7 | Released |
| PHASE-05 | UC-022 | T01 | #7 | Released |
| PHASE-05 | UC-022 | T02 | #7 | Released |
| PHASE-05 | UC-023 | T01 | #7 | Released |
| PHASE-05 | UC-023 | T02 | #7 | Released |
| PHASE-05 | UC-023 | T03 | #7 | Released |
| PHASE-06 | UC-024 | T01 | #8 | Released |
| PHASE-06 | UC-024 | T02 | #8 | Released |
| PHASE-06 | UC-024 | T03 | #8 | Released |
| PHASE-06 | UC-025 | T01 | #8 | Released |
| PHASE-07 | UC-026 | T01 | #9 | Released |
| PHASE-07 | UC-026 | T02 | #9 | Released |
| PHASE-07 | UC-026 | T03 | #9 | Released |
| PHASE-07 | UC-027 | T01 | #9 | Released |
| PHASE-07 | UC-028 | T01 | #9 | Released |
| PHASE-07 | UC-028 | T02 | #9 | Released |
| PHASE-07 | UC-029 | T01 | #9 | Released |
| PHASE-07 | UC-029 | T02 | #9 | Released |
| PHASE-08 | UC-030 | T01 | #10 | Released |
| PHASE-08 | UC-030 | T02 | #10 | Released |
| PHASE-08 | UC-031 | T01 | #10 | Released |
| PHASE-08 | UC-031 | T02 | #10 | Released |
| PHASE-08 | UC-032 | T01 | #10 | Released |
| PHASE-08 | UC-032 | T02 | #10 | Released |
| PHASE-08 | UC-033 | T01 | #10 | Released |
| PHASE-08 | UC-033 | T02 | #10 | Released |
| PHASE-08 | UC-033 | T03 | #10 | Released |
| PHASE-09 | UC-034 | T01 | #11 | Released |
| PHASE-09 | UC-035 | T01 | #11 | Released |
| PHASE-09 | UC-035 | T02 | #11 | Released |
| PHASE-09 | UC-035 | T03 | #11 | Released |
| PHASE-10 | UC-036 | T01 | #12 | Released |
| PHASE-10 | UC-036 | T02 | #12 | Released |
| PHASE-10 | UC-036 | T03 | #12 | Released |
| PHASE-10 | UC-037 | T01 | #12 | Released |
| PHASE-10 | UC-037 | T02 | #12 | Released |
| PHASE-10 | UC-037 | T03 | #12 | Released |
| PHASE-10 | UC-037 | T04 | #12 | Released |

## Risks and Open Questions
- All open questions are answered (2026-12-12). Reward point values and skip rules use the defaults in the spec until changed in settings. HTTPS uses Caddy's internal CA until a domain is bought. SMS starts as `none`, so phases 01 and 02 send codes and invitations by email.
- Phases 01 (setup, deployment, sign-in) and 03 (members plus three item kinds) are the largest. If either PR is too big to review, split it (e.g. deployment, or events and standalone reminders, into their own phase).
- Phase 05 is large (five channels). If its PR is too big, split ntfy and Telegram into their own phase.
- The UnifiedPush connector for Capacitor (phase 09) is the least proven piece; a short spike during phase 05 is recommended.
- Local workflow: phases are developed on the Mac in worktrees (`../haverhill-manager-pNN`), one at a time by default; parallel phases each need their own staging.
- Colima with Incus on Apple Silicon runs arm64 containers while the home server may be x86_64; `setup.sh` must avoid architecture-specific binaries (ntfy and Caddy ship both).

## Change Log
<!-- Newest first. ISO 8601 UTC. Every plan change after approval: what changed, why, PR, approval, use cases added / changed / deprecated. -->
| Date | Change | Reason | PR | Approved by | Use cases affected |
|---|---|---|---|---|---|
| 2026-12-13T07:50:00.000Z | SPEC-001-UC-036-T01 adds `occurrences.skipped_by`, a `reward_evaluations` table and `points_ledger.notified_at`; SPEC-001-UC-036-T03 was already delivered with the `ItemEditor` in SPEC-001-PHASE-03; member-skipped occurrences count toward the week's missed penalty (REQ-038 c5 "not done") | The spec's data model had no way to tell who skipped, to remember an evaluated period that earned nothing, or to hold a notice through quiet hours | #12 | Pending: Anjana | SPEC-001-UC-036, SPEC-001-UC-037 (changed) |
| 2026-12-13T07:30:00.000Z | SPEC-001-UC-034-T01 builds the service worker with a small in-repo Vite step (`frontend/sw/build.ts`) and Workbox runtime modules instead of `vite-plugin-pwa`, whose build-time dependencies fail the dependency audit; SPEC-001-UC-035: the Android app is a Capacitor WebView on the server address with native UnifiedPush code (connector 3.3.6), its unit tests live in `tests/unit/android/` and run from `scripts/test/unit.sh`; the REQ-031 acceptance tests drive an emulator through adb, and the REQ-031 c1 test needs the ntfy app prepared on the device (`scripts/test/android-device.sh`, added before the staging run) | No Capacitor UnifiedPush plugin exists; the plan names the device setup only implicitly | #11 | Pending: Anjana | SPEC-001-UC-035 (changed) |
| 2026-12-13T06:40:00.000Z | SPEC-001-UC-033-T02 also enables the deferred REQ-018 c3 and REQ-035 tests; the delivery log endpoint landed with UC-033-T01; staging shortens retry backoff (`NOTIFICATION_BACKOFF_SECONDS`) and its Telegram double fails chats below 0 so a failed delivery can be observed | Needed to verify the failure record and provider switch through the new admin pages | #10 | Pending: Anjana | SPEC-001-UC-019, SPEC-001-UC-022, SPEC-001-UC-033 (changed) |
| 2026-12-13T05:53:59.267Z | SPEC-001-UC-011 criterion 3 (REQ-041 c3) moves to SPEC-001-PHASE-10, where rewards arrive (its report half is in place in PHASE-07); task SPEC-001-UC-029-T02 added for the acceptance tests | REQ-041 c3 covers rewards too, which PHASE-10 adds | #9 | Pending: Anjana | SPEC-001-UC-011, SPEC-001-UC-029 (changed) |
| 2026-12-13T05:47:00.098Z | The practice-report half of SPEC-001-UC-024 criterion 2 (REQ-017 c2) is verified by the REQ-022 report test in SPEC-001-PHASE-07; task SPEC-001-UC-024-T03 added for the acceptance tests | Practice reports arrive in PHASE-07 | #8 | Pending: Anjana | SPEC-001-UC-024, SPEC-001-UC-027 (changed) |
| 2026-12-13T05:42:17.695Z | SPEC-001-UC-019 criterion for REQ-018 c3 (record the failure) and SPEC-001-UC-022 (REQ-035 c1, c2) are verified in SPEC-001-PHASE-08; ntfy is served on its own HTTPS port; kid change notices use the kid's chosen channels; task SPEC-001-UC-023-T03 added for the acceptance tests; the phase 05 branch is `spec-001/phase-05-reminders` | The failure record and the SMS provider setting are reached through the admin pages that PHASE-08 adds; ntfy cannot be served under a path; PHASE-05 brings real channels | #7 | Pending: Anjana | SPEC-001-UC-018, SPEC-001-UC-019, SPEC-001-UC-022, SPEC-001-UC-023 (changed) |
| 2026-12-13T05:27:37.000Z | SPEC-001-UC-018-T03 sends the change notice on the kid's sign-in channel (email or SMS) instead of in-app; occurrences gain an internal `slot_at` column; a staging hook sets the household time zone for the daylight-saving test | The spec has no in-app notice surface; `slot_at` keeps moved occurrences from being refilled; America/Edmonton no longer observes daylight saving | #6 | Pending: Anjana | SPEC-001-UC-016, SPEC-001-UC-018 (changed) |
| 2026-12-13T05:17:31.000Z | SPEC-001-UC-008 criterion 3 (REQ-011 c3) and SPEC-001-UC-012 criterion 1 (REQ-042 c1) are verified in SPEC-001-PHASE-05; SPEC-001-UC-011 criterion 3 (REQ-041 c3) in SPEC-001-PHASE-07; the phase 03 branch is `spec-001/phase-03-members-items` | Reminder delivery arrives in PHASE-05 and reports in PHASE-07; their tests stay pending until then | #5 | Pending: Anjana | SPEC-001-UC-008, SPEC-001-UC-011, SPEC-001-UC-012 (changed) |
| 2026-12-13T05:05:44.000Z | SPEC-001-UC-004 criteria 5 and 6 (REQ-007 c1, c2) are verified in SPEC-001-PHASE-03 instead of PHASE-02 | They need member profiles, items and occurrences, which PHASE-03 adds; their tests stay pending until then | #4 | Pending: Anjana | SPEC-001-UC-004 (changed) |
