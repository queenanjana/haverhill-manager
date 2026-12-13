# Requirements: haverhill-manager

- Last updated: 2026-12-12T19:10:00.000Z

What the application does now. Every functionality or behaviour change updates this file in the same change.
See the dev-standards rule `requirements-specs` for the workflow.

- IDs (`REQ-NNN`) are stable and never reused.
- Status: `Proposed` (in a spec that is under review or approved, not yet built; its spec's status says which) · `Implemented` · `Retired` (kept for history).
- Acceptance criteria use EARS style: `WHEN <trigger> THE SYSTEM SHALL <response>`.
- `Interfaces` is required: every endpoint (`METHOD /path`), `screen:`, `cli:`, `field:`, `table:`, `event:` or `file:` the requirement touches, each in backticks.

## Accounts and Access

### REQ-001: Bootstrap the first administrator
- Status: Proposed
- Description: An operator creates the first administrator account from the server command line; there is no public sign-up.
- Acceptance criteria:
  - WHEN the operator runs `create-admin` with an email or mobile number and no administrator exists THE SYSTEM SHALL create an active administrator account and print a one-time password-setup link.
  - WHEN `create-admin` runs and an administrator already exists THE SYSTEM SHALL refuse unless `--force` is given.
  - WHEN anyone requests an account-creation endpoint without a valid invitation THE SYSTEM SHALL respond 404.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_bootstrap_admin.py` (acceptance, pending)
- Interfaces: `cli:create-admin` · `table:users`

### REQ-002: Invite a designated user by email or SMS
- Status: Proposed
- Description: An administrator invites a person by email address or mobile number, choosing their role and, optionally, the family member profile they represent.
- Acceptance criteria:
  - WHEN an administrator creates an invitation with an email address THE SYSTEM SHALL send an email containing a single-use link that expires after 72 hours.
  - WHEN an administrator creates an invitation with a mobile number THE SYSTEM SHALL send an SMS containing a single-use link that expires after 72 hours.
  - WHEN an administrator revokes or re-sends an invitation THE SYSTEM SHALL invalidate the previous link.
  - WHEN a non-administrator creates an invitation THE SYSTEM SHALL respond 403.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_invitations.py` (acceptance, pending)
- Interfaces: `POST /v1/invitations` · `GET /v1/invitations` · `DELETE /v1/invitations/{invitation_id}` · `POST /v1/invitations/{invitation_id}/resends` · `table:invitations` · `screen:AdminInvitations`

### REQ-003: Accept an invitation
- Status: Proposed
- Description: The invitee opens the link, sets a password and confirms their email or mobile number with a one-time code.
- Acceptance criteria:
  - WHEN an invitee opens a valid invitation link THE SYSTEM SHALL show the household name, role and masked destination.
  - WHEN an invitee submits a password of at least 12 characters that is not on the breached-password list THE SYSTEM SHALL send a verification code to the invited destination.
  - WHEN the invitee enters the correct code THE SYSTEM SHALL activate the account, mark the invitation accepted and sign the invitee in.
  - WHEN an expired, revoked or used invitation link is opened THE SYSTEM SHALL respond 410 with a problem detail.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_accept_invitation.py` (acceptance, pending)
- Interfaces: `GET /v1/invitation-tokens/{token}` · `POST /v1/invitation-tokens/{token}/acceptances` · `POST /v1/auth/mfa-verifications` · `screen:AcceptInvitation`

### REQ-004: Sign in with a password and an enforced second factor
- Status: Proposed
- Description: Users sign in with email or mobile number plus password; every sign-in then requires a one-time code sent to the user's chosen channel.
- Acceptance criteria:
  - WHEN a user submits a correct identifier and password THE SYSTEM SHALL send a 6-digit code valid for 10 minutes to the user's second-factor channel and respond 202 without starting a session.
  - WHEN the user submits the correct code before it expires THE SYSTEM SHALL start a session and respond 200 with the user's profile.
  - WHEN a wrong identifier or password is submitted THE SYSTEM SHALL respond 401 with the same problem detail whether or not the account exists.
  - WHEN a code is wrong 5 times THE SYSTEM SHALL invalidate that challenge.
  - WHEN the user turns on "trust this device" at sign-in THE SYSTEM SHALL skip the code on that device for up to 30 days (admin-configurable, never more than 30).
  - WHEN 30 days have passed since a user last entered a password and code on a device THE SYSTEM SHALL require a full sign-in there, trusted or not.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_sign_in.py` (acceptance, pending)
- Interfaces: `POST /v1/auth/sessions` · `POST /v1/auth/mfa-verifications` · `POST /v1/auth/mfa-challenges/{challenge_id}/resends` · `table:mfa_challenges` · `table:trusted_devices` · `screen:SignIn`

### REQ-005: Sessions and sign-out
- Status: Proposed
- Description: Sessions use secure, HTTP-only cookies with an idle and an absolute timeout.
- Acceptance criteria:
  - WHEN a session is idle for 14 days or is 30 days old THE SYSTEM SHALL end it, so every user signs in fully at least every 30 days.
  - WHEN a user signs out THE SYSTEM SHALL end the session and respond 204.
  - WHEN a request without a valid session reaches a protected endpoint THE SYSTEM SHALL respond 401.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_sessions.py` (acceptance, pending)
- Interfaces: `GET /v1/auth/sessions/current` · `DELETE /v1/auth/sessions/current`

### REQ-006: Reset a forgotten password
- Status: Proposed
- Description: A user requests a reset code by email or SMS and sets a new password.
- Acceptance criteria:
  - WHEN a reset is requested for any identifier THE SYSTEM SHALL respond 202 and, only if the account exists and is active, send a code.
  - WHEN the correct code and a valid new password are submitted THE SYSTEM SHALL change the password and end all of the user's sessions and trusted devices.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_password_reset.py` (acceptance, pending)
- Interfaces: `POST /v1/auth/password-resets` · `POST /v1/auth/password-resets/{reset_id}/confirmations` · `screen:PasswordReset`

### REQ-007: Roles and authorization
- Status: Proposed
- Description: Three roles: `admin` (everything, including system pages), `guardian` (shown as Parent: uses the parent console to manage members, schedules, reminders, rewards and reports), `member` (kids and other non-admin users: sees and completes their own and shared items, and adds and configures their own tasks and reminders).
- Acceptance criteria:
  - WHEN a user requests an object outside their role's access THE SYSTEM SHALL respond 404 for reads and 403 for writes to objects they can see.
  - WHEN a `member` requests occurrences THE SYSTEM SHALL return only those assigned to their own member profile or to members they watch.
  - WHEN a non-admin requests any `/v1/admin/` endpoint THE SYSTEM SHALL respond 403.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_authorization.py` (acceptance, pending)
- Interfaces: `field:users.role` · `GET /v1/occurrences` · `GET /v1/admin/users`

### REQ-008: Home and tailnet access only
- Status: Proposed
- Description: The server listens on its home LAN address (192.168.x.x) and accepts requests only from configured network ranges. Remote access is the device's concern: a device on the tailnet reaches the same LAN address, and the app needs nothing tailnet-specific.
- Acceptance criteria:
  - WHEN a request arrives from an address outside `ALLOWED_NETWORKS` THE SYSTEM SHALL respond 403 without processing it.
  - WHEN the server starts without `ALLOWED_NETWORKS` set THE SYSTEM SHALL refuse to start.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_network_allowlist.py` (acceptance, pending)
- Interfaces: `field:settings.allowed_networks`

### REQ-009: Throttle authentication
- Status: Proposed
- Description: Authentication endpoints are rate limited per identifier and per address.
- Acceptance criteria:
  - WHEN an identifier or address exceeds 10 failed sign-ins in 15 minutes THE SYSTEM SHALL respond 429 with `Retry-After`.
  - WHEN more than 5 codes are requested for one user in an hour THE SYSTEM SHALL respond 429.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_auth_throttle.py` (acceptance, pending)
- Interfaces: `POST /v1/auth/sessions` · `POST /v1/auth/password-resets` · `POST /v1/auth/mfa-challenges/{challenge_id}/resends`

### REQ-010: Manage my own account
- Status: Proposed
- Description: Users update their display name, preferred display time zone, second-factor channel, contact details (re-verified by code) and password.
- Acceptance criteria:
  - WHEN a user changes their email or mobile number THE SYSTEM SHALL keep the old value until the new one is verified with a code.
  - WHEN a user changes their password THE SYSTEM SHALL require the current password and end their other sessions.
  - WHEN a user sets a preferred time zone (an IANA name such as `America/Edmonton`) THE SYSTEM SHALL show all times to that user in that zone, while storing and exchanging them in UTC.
  - WHEN a user has not chosen a time zone THE SYSTEM SHALL use the household time zone (default `America/Edmonton`, UTC-06:00 year-round since 2026-11-01).
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/accounts/test_my_account.py` (acceptance, pending)
- Interfaces: `GET /v1/me` · `PATCH /v1/me` · `field:users.timezone` · `PUT /v1/me/password` · `GET /v1/me/trusted-devices` · `DELETE /v1/me/trusted-devices/{device_id}` · `screen:MyAccount`

## Family Members

### REQ-011: Family member profiles
- Status: Proposed
- Description: Guardians manage profiles for every family member, whether or not the member has a sign-in. A profile may be linked to one user account and watched by guardians who receive its reminders.
- Acceptance criteria:
  - WHEN a guardian creates a member with a display name and colour THE SYSTEM SHALL return it with a UUID.
  - WHEN a member with history is deleted THE SYSTEM SHALL archive it instead, keeping its history in reports.
  - WHEN a member has no linked account THE SYSTEM SHALL send that member's reminders to its watchers.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/members/test_members.py` (acceptance, pending)
- Interfaces: `GET /v1/members` · `POST /v1/members` · `GET /v1/members/{member_id}` · `PATCH /v1/members/{member_id}` · `DELETE /v1/members/{member_id}` · `table:members` · `table:member_watchers` · `screen:Members`

## Scheduling

### REQ-012: Three kinds of item: tasks, calendar events and reminders
- Status: Proposed
- Description: Everything scheduled is an item of one of three kinds. A task is something a member must do and that counts toward rewards. A calendar event is something on the calendar, not tied to a task. A reminder is an alert, either standalone or attached to a task or event. Every kind can be one-off or recurring.
- Acceptance criteria:
  - WHEN a user creates an item THE SYSTEM SHALL require `type` to be `task`, `event` or `reminder`, plus a title, a start and at least one assigned member, and SHALL respond 201 with a `Location` header.
  - WHEN a `member` creates an item of any kind assigned only to their own profile THE SYSTEM SHALL accept it with every option (recurrence, reminders, notes, duration), and SHALL respond 403 for an item assigned to anyone else.
  - WHEN a `member` edits or deletes an item THE SYSTEM SHALL allow it only for items they created; guardians and admins may edit or delete any item, including those kids created, and may add more items for any member.
  - WHEN an item is updated with a stale `If-Match` ETag THE SYSTEM SHALL respond 412.
  - WHEN an item is deleted THE SYSTEM SHALL archive it and its linked items, remove their future occurrences and keep past ones.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_items.py` (acceptance, pending)
- Interfaces: `GET /v1/items` · `POST /v1/items` · `GET /v1/items/{item_id}` · `PATCH /v1/items/{item_id}` · `DELETE /v1/items/{item_id}` · `field:items.type` · `field:items.parent_item_id` · `field:items.created_by` · `table:items` · `table:item_assignees` · `screen:ItemEditor`

### REQ-040: Tasks create a linked calendar event and reminder
- Status: Proposed
- Description: Creating a task also creates a calendar event for it (same time and duration, shown on the calendar with the task's status) and at least one reminder. The linked event and reminders follow the task's schedule. Tasks count toward rewards, including tasks kids create for themselves.
- Acceptance criteria:
  - WHEN a task is created THE SYSTEM SHALL create a linked calendar event with the task's start, duration and recurrence, and a linked reminder at the task's start (or the reminders given in the request).
  - WHEN a task's schedule changes THE SYSTEM SHALL apply the same change to its linked event and reminders.
  - WHEN a task occurrence is completed or skipped THE SYSTEM SHALL stop its linked reminders for that occurrence and show the status on the calendar event.
  - WHEN any user, including a member for their own task, creates a task THE SYSTEM SHALL set `counts_for_rewards` to true; only a guardian or admin can turn it off.
  - WHEN a user edits a linked event's time directly THE SYSTEM SHALL respond 409 and point to the task, because the task owns the schedule.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_tasks.py` (acceptance, pending)
- Interfaces: `POST /v1/items` · `field:items.parent_item_id` · `field:items.counts_for_rewards` · `screen:ItemEditor` · `screen:Calendar`

### REQ-041: Calendar events with optional reminders
- Status: Proposed
- Description: Calendar events (appointments, lessons, birthdays) are not tasks: they are not completed and never count toward rewards. Any number of reminders can be attached to an event.
- Acceptance criteria:
  - WHEN an event is created with reminders THE SYSTEM SHALL create one linked reminder per entry, each at its offset before the event (e.g. 1 day, 1 hour).
  - WHEN an event occurrence is cancelled THE SYSTEM SHALL cancel its reminders for that occurrence.
  - WHEN events are reported THE SYSTEM SHALL exclude them from completion reports and rewards.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_events.py` (acceptance, pending)
- Interfaces: `POST /v1/items` · `POST /v1/occurrences/{occurrence_id}/cancellations` · `screen:Calendar`

### REQ-042: Standalone reminders
- Status: Proposed
- Description: A reminder can stand alone, for anything ("study for the science test", "call Sam for notes by Thursday"), one-off or recurring. Reminders are acknowledged, not completed, and do not count toward rewards.
- Acceptance criteria:
  - WHEN a standalone reminder's time arrives THE SYSTEM SHALL notify its member on their channels.
  - WHEN the member acknowledges it THE SYSTEM SHALL stop repeats for that occurrence and mark it `acknowledged`.
  - WHEN a reminder occurrence is never acknowledged THE SYSTEM SHALL mark it `expired` after its repeats end, with no reward penalty.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_reminders_standalone.py` (acceptance, pending)
- Interfaces: `POST /v1/items` · `POST /v1/occurrences/{occurrence_id}/acknowledgements` · `screen:Today`

### REQ-013: One-off and recurring schedules
- Status: Proposed
- Description: Tasks, events and reminders can be one-off or recurring: every N minutes (minimum 5) or hours, at a specific minute of the hour, at specific times on chosen days, weekly on chosen weekdays, or monthly on a date or weekday (e.g. second Tuesday). Rules are RFC 5545 RRULEs expanded in the household time zone.
- Acceptance criteria:
  - WHEN an item is saved without a recurrence THE SYSTEM SHALL create exactly one occurrence.
  - WHEN an item has a recurrence with frequency minutely, hourly, daily, weekly or monthly THE SYSTEM SHALL create occurrences for the next 60 days and extend the window daily.
  - WHEN a minutely recurrence has an interval under 5 minutes THE SYSTEM SHALL respond 422.
  - WHEN a recurring item's rule or start changes THE SYSTEM SHALL regenerate future pending occurrences and leave completed, skipped, acknowledged and past ones unchanged.
  - WHEN the household time zone observes daylight saving THE SYSTEM SHALL keep occurrences at the same local time.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/scheduling/test_recurrence.py` (acceptance, pending)
- Interfaces: `field:items.rrule` · `field:settings.household_timezone` · `table:occurrences`

### REQ-014: Task assignment modes and rotation
- Status: Proposed
- Description: Each task has an assignment mode: `each` (every assignee gets their own occurrence), `any` (one shared occurrence anyone can complete) or `rotate` (assignees take turns in order). Events and reminders go to every assigned member.
- Acceptance criteria:
  - WHEN a task uses `rotate` THE SYSTEM SHALL assign successive occurrences to the next assignee in order.
  - WHEN a task uses `any` and one assignee completes it THE SYSTEM SHALL mark it done for all.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_assignment_modes.py` (acceptance, pending)
- Interfaces: `field:items.assignment_mode` · `table:item_assignees`

### REQ-015: Agenda and calendar
- Status: Proposed
- Description: Users see occurrences for a date range (today, week, month), filterable by member, kind and status. Statuses: tasks `pending`, `done`, `skipped`, `missed`; events `scheduled`, `cancelled`; reminders `pending`, `acknowledged`, `expired`.
- Acceptance criteria:
  - WHEN a user requests occurrences for a range THE SYSTEM SHALL return those they may see, ordered by time, paginated by cursor.
  - WHEN a task occurrence is still pending after its due time plus the task's grace period THE SYSTEM SHALL mark it `missed`.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_agenda.py` (acceptance, pending)
- Interfaces: `GET /v1/occurrences` · `GET /v1/occurrences/{occurrence_id}` · `screen:Today` · `screen:Calendar`

### REQ-016: Complete, skip, undo and reschedule tasks
- Status: Proposed
- Description: Assignees, watchers and guardians complete or skip a task occurrence, undo within 24 hours, or move a single occurrence of any kind.
- Acceptance criteria:
  - WHEN an allowed user completes a task occurrence THE SYSTEM SHALL record who completed it and when, and stop its reminders.
  - WHEN a user skips a task occurrence with a reason THE SYSTEM SHALL mark it `skipped`.
  - WHEN a completion is undone within 24 hours THE SYSTEM SHALL return the occurrence to `pending` or `missed`.
  - WHEN a single occurrence is rescheduled THE SYSTEM SHALL move it, and for a task its linked event and reminders, without changing the series.
  - WHEN someone tries to complete an event or reminder occurrence THE SYSTEM SHALL respond 422.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/scheduling/test_complete_occurrence.py` (acceptance, pending)
- Interfaces: `POST /v1/occurrences/{occurrence_id}/completions` · `DELETE /v1/occurrences/{occurrence_id}/completions/current` · `POST /v1/occurrences/{occurrence_id}/skips` · `PATCH /v1/occurrences/{occurrence_id}` · `table:occurrences`

### REQ-017: Music practice tasks
- Status: Proposed
- Description: A task can be a practice task with an instrument and target minutes; completing it records minutes practised. Practice can also be logged without a scheduled task.
- Acceptance criteria:
  - WHEN a practice task occurrence is completed with `practice_minutes` THE SYSTEM SHALL store the minutes against the member and instrument.
  - WHEN a user logs an unscheduled practice session THE SYSTEM SHALL store it and include it in practice reports.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_practice.py` (acceptance, pending)
- Interfaces: `POST /v1/practice-sessions` · `GET /v1/practice-sessions` · `field:items.instrument` · `table:practice_sessions` · `screen:PracticeLog`

### REQ-036: Quick add for kids' own tasks, events and reminders
- Status: Proposed
- Description: Members (kids and other non-admin users) add their own items in a few taps: kind (task, event or reminder), title, time and a repeat preset (once, every N minutes or hours, every day, school days, every week, every month). The full editor stays available to configure their own items further.
- Acceptance criteria:
  - WHEN a member opens quick add THE SYSTEM SHALL ask only for kind, title, time, repeat preset and optional end date, with sensible defaults (reminder, today, next whole hour, once).
  - WHEN a member saves a quick task THE SYSTEM SHALL create it for their own profile with its linked event and reminder, counting toward rewards.
  - WHEN a member opens one of their own items THE SYSTEM SHALL let them change any of its settings in the full editor.
  - WHEN a guardian changes or deletes an item a kid created THE SYSTEM SHALL notify the kid of the change.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_quick_add.py` (acceptance, pending)
- Interfaces: `POST /v1/items` · `PATCH /v1/items/{item_id}` · `screen:QuickAdd` · `screen:ItemEditor` · `event:item.changed_by_guardian`

### REQ-037: Parent console
- Status: Proposed
- Description: Guardians and admins sign in to a parent console that groups everything they manage: members, schedules, tasks and reminders for every family member (including the ones kids created themselves), rewards and reports. System pages (users, invitations, settings, audit, deliveries, backups) appear in the same console only for admins.
- Acceptance criteria:
  - WHEN a guardian opens the console THE SYSTEM SHALL show Members, Schedules, Rewards and Reports, and hide System.
  - WHEN an admin opens the console THE SYSTEM SHALL also show System.
  - WHEN a member opens a console address THE SYSTEM SHALL show their own Today view instead.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/scheduling/test_parent_console.py` (acceptance, pending)
- Interfaces: `screen:ConsoleSchedules` · `screen:ConsoleMembers` · `screen:ConsoleRewards` · `screen:ConsoleReports` · `screen:ConsoleSystem`

## Notifications

### REQ-018: Reminder notifications
- Status: Proposed
- Description: Reminders (standalone, or attached to a task or event at an offset before it) are delivered by any of five channels (browser push, ntfy, Telegram, email, SMS) to the member's linked user, or to watchers when there is none.
- Acceptance criteria:
  - WHEN a reminder's send time arrives and it is still relevant (its task occurrence is pending, its event is not cancelled, or it is standalone and unacknowledged) THE SYSTEM SHALL send it on each channel the recipient has enabled within 60 seconds.
  - WHEN a reminder has `repeat_every_minutes` THE SYSTEM SHALL repeat it until its task is completed or skipped, it is acknowledged, or `repeat_max` is reached.
  - WHEN a delivery fails THE SYSTEM SHALL retry up to 3 times with backoff and record the failure.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/notifications/test_reminders.py` (acceptance, pending)
- Interfaces: `field:items.offset_minutes` · `field:items.repeat_every_minutes` · `table:notifications` · `event:reminder.due`

### REQ-019: Notification preferences and quiet hours
- Status: Proposed
- Description: Users choose channels per kind (task, event, reminder) and set quiet hours; non-urgent reminders that fall in quiet hours are held until quiet hours end.
- Acceptance criteria:
  - WHEN a reminder falls within the recipient's quiet hours and the item is not marked urgent THE SYSTEM SHALL send it when quiet hours end.
  - WHEN a user turns a channel off THE SYSTEM SHALL stop using it for that user.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/notifications/test_preferences.py` (acceptance, pending)
- Interfaces: `GET /v1/me/notification-preferences` · `PUT /v1/me/notification-preferences` · `screen:NotificationSettings`

### REQ-020: Browser push subscriptions
- Status: Proposed
- Description: Desktop browsers, and phone browsers that have Google services, register for browser push notifications. (Browser push does not work in Vanadium on GrapheneOS without Google Play; those phones use ntfy, Telegram, email or SMS.)
- Acceptance criteria:
  - WHEN a client registers a push subscription THE SYSTEM SHALL store it for the signed-in user and use it for push reminders.
  - WHEN the push service reports a subscription gone (404 or 410) THE SYSTEM SHALL delete it.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/notifications/test_push_subscriptions.py` (acceptance, pending)
- Interfaces: `GET /v1/push-config` · `POST /v1/me/push-subscriptions` · `DELETE /v1/me/push-subscriptions/{subscription_id}` · `table:push_subscriptions`

### REQ-033: ntfy notifications
- Status: Proposed
- Description: A self-hosted ntfy server in the same container delivers reminders to the ntfy app (Android, including GrapheneOS without Google services, and iOS) and to the Android APK through UnifiedPush.
- Acceptance criteria:
  - WHEN a user enables ntfy THE SYSTEM SHALL give them a private topic and a subscribe link or QR code.
  - WHEN a reminder is due for a user with ntfy enabled THE SYSTEM SHALL publish it to their topic with the title, time and a link that opens the occurrence.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/notifications/test_ntfy.py` (acceptance, pending)
- Interfaces: `POST /v1/me/ntfy-subscriptions` · `GET /v1/me/ntfy-subscriptions` · `DELETE /v1/me/ntfy-subscriptions/{subscription_id}` · `table:ntfy_subscriptions` · `screen:NotificationSettings`

### REQ-034: Telegram notifications
- Status: Proposed
- Description: A household Telegram bot sends reminders to users who link their Telegram account, with Done and Snooze buttons.
- Acceptance criteria:
  - WHEN a user starts linking THE SYSTEM SHALL give a one-time link to the bot that expires after 15 minutes, and SHALL link the chat when the user presses Start.
  - WHEN a reminder is due for a linked user with Telegram enabled THE SYSTEM SHALL send it to their chat with Done and Snooze 10 min buttons.
  - WHEN the user presses Done THE SYSTEM SHALL complete the occurrence as that user, applying the same permission checks as the app.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/notifications/test_telegram.py` (acceptance, pending)
- Interfaces: `POST /v1/me/telegram-links` · `DELETE /v1/me/telegram-links/current` · `table:telegram_links` · `event:telegram.callback`

### REQ-035: Pluggable SMS provider
- Status: Proposed
- Description: SMS (for sign-in codes, invitations and reminders) goes through a configurable provider: `twilio`, `android_gateway` (a spare Android phone that sends texts on its own plan) or `none`. With `none`, SMS is hidden as a channel and second-factor codes go by email.
- Acceptance criteria:
  - WHEN the SMS provider is `none` THE SYSTEM SHALL hide SMS everywhere and refuse SMS invitations with 422.
  - WHEN the provider is changed THE SYSTEM SHALL use the new provider for the next message without a restart.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/notifications/test_sms_provider.py` (acceptance, pending)
- Interfaces: `field:settings.sms_provider` · `PATCH /v1/admin/settings`

## Reporting

### REQ-021: Completion trends
- Status: Proposed
- Description: Reports show task completed, skipped and missed counts and on-time rate per member or per task, by day, week or month. Events and reminders are not included.
- Acceptance criteria:
  - WHEN a user requests a completion report for a range and interval THE SYSTEM SHALL return one bucket per interval per group, including empty buckets.
  - WHEN a `member` requests a report THE SYSTEM SHALL include only their own and watched members' data.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/reports/test_completion_report.py` (acceptance, pending)
- Interfaces: `GET /v1/reports/completion` · `screen:Reports`

### REQ-022: Practice trends
- Status: Proposed
- Description: Reports show minutes practised per member and instrument over time against targets.
- Acceptance criteria:
  - WHEN a practice report is requested THE SYSTEM SHALL return total minutes, target minutes and session count per interval.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/reports/test_practice_report.py` (acceptance, pending)
- Interfaces: `GET /v1/reports/practice` · `screen:Reports`

### REQ-023: Streaks and summary
- Status: Proposed
- Description: A dashboard summary shows today's progress and current and best streaks per member and item.
- Acceptance criteria:
  - WHEN a summary is requested THE SYSTEM SHALL return per member: due today, done today, current streak and best streak.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/reports/test_summary.py` (acceptance, pending)
- Interfaces: `GET /v1/reports/summary` · `GET /v1/reports/streaks` · `screen:Dashboard`

### REQ-024: CSV export
- Status: Proposed
- Description: Any report can be downloaded as CSV with UTC timestamps.
- Acceptance criteria:
  - WHEN a report is requested with `format=csv` THE SYSTEM SHALL return `text/csv` with a header row and the same data as the JSON report.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/reports/test_csv_export.py` (acceptance, pending)
- Interfaces: `GET /v1/reports/exports` · `file:exports/*.csv`

## Rewards

### REQ-038: Reward points
- Status: Proposed
- Description: Each member earns points for keeping up with tasks: a larger daily reward for finishing every task due that day, a smaller weekly reward for finishing every task due that week (even late), and a penalty for each task still missed when the week ends. All tasks count, including those kids create for themselves, unless a guardian turns a task off; events and reminders never count.
- Acceptance criteria:
  - WHEN a household-local day ends and every counting task occurrence due that day for a member was done that day THE SYSTEM SHALL add the daily reward (default +10) to that member's points.
  - WHEN a household-local week (Monday to Sunday) ends and every counting task occurrence due that week for a member is done THE SYSTEM SHALL add the weekly reward (default +20).
  - WHEN a week ends THE SYSTEM SHALL subtract the missed penalty (default 5) for each counting task occurrence of that member still `missed` or `pending`.
  - WHEN a member had no counting task occurrences in a day or week THE SYSTEM SHALL award nothing for that period.
  - WHEN a guardian skips a task occurrence THE SYSTEM SHALL treat it as excused (not counted), and WHEN a member skips one THE SYSTEM SHALL treat it as not done.
  - WHEN a period has been evaluated THE SYSTEM SHALL not evaluate it again, so later completions do not change its points.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/rewards/test_reward_points.py` (acceptance, pending)
- Interfaces: `field:items.counts_for_rewards` · `field:occurrences.skipped_by` · `table:points_ledger` · `table:reward_evaluations` · `GET /v1/reward-settings` · `PATCH /v1/reward-settings` · `screen:ConsoleRewards`

### REQ-039: Points balance, history and adjustments
- Status: Proposed
- Description: Members see their balance and history; guardians see everyone's, add bonus or penalty adjustments with a note, and record redemptions when points are spent on a reward.
- Acceptance criteria:
  - WHEN a user requests balances THE SYSTEM SHALL return each visible member's current balance and this week's earned and lost points.
  - WHEN a guardian adds an adjustment or redemption with a note THE SYSTEM SHALL record it in the ledger and update the balance.
  - WHEN a member tries to add a ledger entry THE SYSTEM SHALL respond 403.
  - WHEN a member earns or loses points THE SYSTEM SHALL notify them with the reason.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/rewards/test_points_ledger.py` (acceptance, pending)
- Interfaces: `GET /v1/points/balances` · `GET /v1/points/ledger-entries` · `POST /v1/points/ledger-entries` · `field:points_ledger.notified_at` · `screen:Points` · `screen:ConsoleRewards`

## Administration

### REQ-025: Manage users
- Status: Proposed
- Description: Administrators list users, change roles, disable or re-enable accounts, end sessions and reset a user's second factor.
- Acceptance criteria:
  - WHEN an administrator disables a user THE SYSTEM SHALL end the user's sessions and refuse their sign-in.
  - WHEN an administrator would remove the last active administrator THE SYSTEM SHALL respond 409.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/admin/test_manage_users.py` (acceptance, pending)
- Interfaces: `GET /v1/admin/users` · `PATCH /v1/admin/users/{user_id}` · `POST /v1/admin/users/{user_id}/session-revocations` · `screen:AdminUsers`

### REQ-026: System settings
- Status: Proposed
- Description: Administrators edit household name and time zone, trusted-device policy, default reminder channels and the SMS provider, and see whether each channel (email, SMS, Telegram, ntfy, browser push) is configured; they can send a test message on any channel.
- Acceptance criteria:
  - WHEN an administrator changes the household time zone THE SYSTEM SHALL regenerate future pending occurrences.
  - WHEN an administrator sends a test message THE SYSTEM SHALL report delivery success or the provider's error.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/admin/test_settings.py` (acceptance, pending)
- Interfaces: `GET /v1/admin/settings` · `PATCH /v1/admin/settings` · `POST /v1/admin/test-messages` · `table:settings` · `screen:AdminSettings`

### REQ-027: Audit log
- Status: Proposed
- Description: Security-relevant and administrative actions are recorded and viewable by administrators.
- Acceptance criteria:
  - WHEN a sign-in, failed sign-in, invitation, role change, password change or settings change happens THE SYSTEM SHALL record actor, action, target, address and time.
  - WHEN an administrator lists audit events THE SYSTEM SHALL return them newest first, filterable by action and actor.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/admin/test_audit_log.py` (acceptance, pending)
- Interfaces: `GET /v1/admin/audit-events` · `table:audit_events` · `screen:AdminAudit`

### REQ-028: Backups
- Status: Proposed
- Description: The SQLite database is backed up nightly with the online backup API, keeping 30 days; administrators can trigger and download a backup.
- Acceptance criteria:
  - WHEN the nightly backup time arrives THE SYSTEM SHALL write `backup_<compact UTC>.db` and delete backups older than 30 days.
  - WHEN an administrator requests a backup THE SYSTEM SHALL respond 202 and list it once written.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md) · [SPEC-002](specs/SPEC-002-correct-spec-001-acceptance-tests.md) (test corrections)
- Tests: `tests/acceptance/admin/test_backups.py` (acceptance, pending)
- Interfaces: `GET /v1/admin/backups` · `POST /v1/admin/backups` · `GET /v1/admin/backups/{backup_id}/file` · `file:backups/*.db`

### REQ-029: Delivery log and health
- Status: Proposed
- Description: Administrators see notification deliveries and failures; a health endpoint reports service status.
- Acceptance criteria:
  - WHEN an administrator lists notifications with `status=failed` THE SYSTEM SHALL return failed deliveries with the provider error.
  - WHEN `GET /v1/health` is called THE SYSTEM SHALL respond 200 with database and worker status and no personal data.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/admin/test_health.py` (acceptance, pending)
- Interfaces: `GET /v1/admin/notifications` · `GET /v1/health` · `screen:AdminDeliveries`

## Clients and Deployment

### REQ-030: Responsive, installable web app
- Status: Proposed
- Description: The web app works in desktop and phone browsers and can be installed as a PWA.
- Acceptance criteria:
  - WHEN the app is opened at widths from 360 px to 1920 px THE SYSTEM SHALL show every screen without horizontal scrolling.
  - WHEN a supported browser visits over HTTPS THE SYSTEM SHALL offer installation and show cached screens while offline, read-only.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/clients/test_web_app.py` (acceptance, pending)
- Interfaces: `screen:Today` · `file:manifest.webmanifest`

### REQ-031: Sideloaded Android app
- Status: Proposed
- Description: An Android APK wraps the web app and receives reminders through UnifiedPush (with the ntfy app as distributor), so it works on GrapheneOS and other phones without Google services.
- Acceptance criteria:
  - WHEN the APK is installed on a phone with a UnifiedPush distributor (ntfy) and the user signs in THE SYSTEM SHALL register for notifications and show reminders as Android notifications, with no Google services required.
  - WHEN the phone is not on the home network or tailnet THE SYSTEM SHALL show a clear "not connected" screen.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/acceptance/clients/test_android_app.py` (acceptance, pending)
- Interfaces: `file:android/app-release.apk` · `POST /v1/me/push-subscriptions`

### REQ-032: Home server deployment
- Status: Proposed
- Description: The backend, worker, web app and an ntfy server run in one LXC container under systemd, served over HTTPS at a fixed LAN address.
- Acceptance criteria:
  - WHEN the container boots THE SYSTEM SHALL start the web and worker services and apply pending migrations.
  - WHEN a device on the home network, or on the tailnet, opens the app's address THE SYSTEM SHALL serve it over HTTPS with a certificate the device trusts.
- Specs: [SPEC-001](specs/SPEC-001-family-task-scheduler.md)
- Tests: `tests/integration/deploy/test_lxc_services.py` (integration, pending)
- Interfaces: `file:deploy/systemd/*.service` · `file:deploy/caddy/Caddyfile` · `cli:migrate`

## Changelog
<!-- Newest first. ISO 8601 UTC. One line per change: what changed and why. -->
- 2026-12-13T12:15:00.000Z: SPEC-002 (Approved) corrects nine SPEC-001 acceptance tests for REQ-011, REQ-013, REQ-016, REQ-023, REQ-027, REQ-028, REQ-033 and REQ-034 that failed on staging because of mistakes in the tests; no criterion changes.
- 2026-12-13T12:05:00.000Z: The service worker now starts in browsers, restoring documented behaviour (REQ-030): its build left Node's `process.env.NODE_ENV` in Workbox's code, so the worker failed on load and the app could not be installed or used offline.
- 2026-12-13T08:30:00.000Z: Fixes found by the first full staging run, restoring documented behaviour: the web app manifest is served as `application/manifest+json` (REQ-030), audit events list newest first by their recorded time even when staging moves the clock (REQ-027), and a failed Telegram delivery records Telegram's own reason (REQ-018, REQ-029).
- 2026-12-13T07:50:00.000Z: REQ-038 and REQ-039 interfaces list what SPEC-001-PHASE-10 needed beyond the spec's table list: `occurrences.skipped_by` (a parent's skip is excused, a member's is not), `reward_evaluations` (each member's day and week is evaluated once, even when it earns nothing) and `points_ledger.notified_at` (points notices wait for quiet hours to end).
- 2026-12-12T19:10:00.000Z: REQ-001 to REQ-042 proposed (SPEC-001), revised with Anjana's answers to the open questions (network, notification channels, time zones, SMS, trusted devices, kids' own tasks and reminders, parent console, rewards, and the task / calendar event / reminder model).
