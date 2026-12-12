# SPEC-001: Family task scheduler and reminders

- Status: Approved
- Author: Anjana (drafted with Claude)
- Created: 2026-12-12T19:10:00.000Z
- PR: #1
- Approved by: 223433117+queenanjana@users.noreply.github.com (chat)
- Approved at: 2026-12-12T20:19:43.000Z
- Requirements: adds REQ-001 to REQ-042 · changes none · retires none
- Interfaces: `POST /v1/auth/sessions` · `POST /v1/auth/mfa-verifications` · `POST /v1/invitations` · `GET /v1/members` · `POST /v1/items` · `GET /v1/occurrences` · `POST /v1/occurrences/{occurrence_id}/completions` · `GET /v1/reports/completion` · `GET /v1/admin/users` · `GET /v1/points/balances` · `cli:create-admin` · `table:users` · `table:items` · `table:occurrences` · `screen:Today` · `screen:Reports` · `screen:AdminUsers`
- Supersedes: none

<!-- Status: Draft → In Review → Approved → Implemented (or Rejected / Superseded).
     Only a listed approver can approve. See the dev-standards rule requirements-specs. -->

## Problem / Goal
Keep the family on track with tasks (chores, homework, music practice), calendar events and reminders (drink water, bring dishes to the sink, study for a test), from any browser or a sideloaded Android phone, without sending family data to a third-party cloud. The app runs on the home server, is reachable only at home or over the tailnet, and shows how each person is doing over time.

## Scope
- In:
  - Invitation-only accounts (email or mobile number + password) with an enforced emailed or texted second factor.
  - Family member profiles, including children without sign-ins.
  - Three kinds of item: tasks (chores, homework, music practice; each creates a linked calendar event and reminder and counts toward rewards), calendar events (with optional reminders), and standalone reminders. All one-off or recurring (every N minutes or hours, daily, weekly, monthly). Task assignment modes include chore rotation.
  - Reminder notifications on five channels: ntfy, Telegram, email, SMS and browser push; quiet hours; repeat-until-done nags.
  - Kids and other non-admin users add and configure their own tasks and reminders (quick add in a few taps, or the full editor); parents manage everything, including those, from a parent console.
  - Reward points for tasks: a daily reward for finishing every task due that day, a smaller weekly reward, and a penalty for each task missed at week's end; parents adjust and record redemptions.
  - Completion, practice and streak reports with trends over time; CSV export.
  - Admin console: users, invitations, settings, audit log, delivery log, backups, health.
  - Responsive PWA and a sideloaded Android APK.
  - Deployment to one LXC container on the home server.
- Out (possible later specs):
  - Money allowances and a reward catalogue or shop (points are redeemed by a parent recording a redemption).
  - Two-way sync with Google or Apple calendars (a read-only iCal feed is a likely next spec).
  - iOS app; public internet access; multiple households; authenticator-app (TOTP) or passkey second factors.

## Requirements & Acceptance Criteria
Full descriptions and interfaces are in `docs/REQUIREMENTS.md`.

### Accounts and Access

#### REQ-001: Bootstrap the first administrator
- WHEN the operator runs `create-admin` with an email or mobile number and no administrator exists THE SYSTEM SHALL create an active administrator account and print a one-time password-setup link.
- WHEN `create-admin` runs and an administrator already exists THE SYSTEM SHALL refuse unless `--force` is given.
- WHEN anyone requests an account-creation endpoint without a valid invitation THE SYSTEM SHALL respond 404.

#### REQ-002: Invite a designated user by email or SMS
- WHEN an administrator creates an invitation with an email address THE SYSTEM SHALL send an email containing a single-use link that expires after 72 hours.
- WHEN an administrator creates an invitation with a mobile number THE SYSTEM SHALL send an SMS containing a single-use link that expires after 72 hours.
- WHEN an administrator revokes or re-sends an invitation THE SYSTEM SHALL invalidate the previous link.
- WHEN a non-administrator creates an invitation THE SYSTEM SHALL respond 403.

#### REQ-003: Accept an invitation
- WHEN an invitee opens a valid invitation link THE SYSTEM SHALL show the household name, role and masked destination.
- WHEN an invitee submits a password of at least 12 characters that is not on the breached-password list THE SYSTEM SHALL send a verification code to the invited destination.
- WHEN the invitee enters the correct code THE SYSTEM SHALL activate the account, mark the invitation accepted and sign the invitee in.
- WHEN an expired, revoked or used invitation link is opened THE SYSTEM SHALL respond 410 with a problem detail.

#### REQ-004: Sign in with a password and an enforced second factor
- WHEN a user submits a correct identifier and password THE SYSTEM SHALL send a 6-digit code valid for 10 minutes to the user's second-factor channel and respond 202 without starting a session.
- WHEN the user submits the correct code before it expires THE SYSTEM SHALL start a session and respond 200 with the user's profile.
- WHEN a wrong identifier or password is submitted THE SYSTEM SHALL respond 401 with the same problem detail whether or not the account exists.
- WHEN a code is wrong 5 times THE SYSTEM SHALL invalidate that challenge.
- WHEN the user turns on "trust this device" at sign-in THE SYSTEM SHALL skip the code on that device for up to 30 days (admin-configurable, never more than 30).
- WHEN 30 days have passed since a user last entered a password and code on a device THE SYSTEM SHALL require a full sign-in there, trusted or not.

#### REQ-005: Sessions and sign-out
- WHEN a session is idle for 14 days or is 30 days old THE SYSTEM SHALL end it, so every user signs in fully at least every 30 days.
- WHEN a user signs out THE SYSTEM SHALL end the session and respond 204.
- WHEN a request without a valid session reaches a protected endpoint THE SYSTEM SHALL respond 401.

#### REQ-006: Reset a forgotten password
- WHEN a reset is requested for any identifier THE SYSTEM SHALL respond 202 and, only if the account exists and is active, send a code.
- WHEN the correct code and a valid new password are submitted THE SYSTEM SHALL change the password and end all of the user's sessions and trusted devices.

#### REQ-007: Roles and authorization
- WHEN a user requests an object outside their role's access THE SYSTEM SHALL respond 404 for reads and 403 for writes to objects they can see.
- WHEN a `member` requests occurrences THE SYSTEM SHALL return only those assigned to their own member profile or to members they watch.
- WHEN a non-admin requests any `/v1/admin/` endpoint THE SYSTEM SHALL respond 403.

#### REQ-008: Home and tailnet access only
- WHEN a request arrives from an address outside `ALLOWED_NETWORKS` THE SYSTEM SHALL respond 403 without processing it.
- WHEN the server starts without `ALLOWED_NETWORKS` set THE SYSTEM SHALL refuse to start.

#### REQ-009: Throttle authentication
- WHEN an identifier or address exceeds 10 failed sign-ins in 15 minutes THE SYSTEM SHALL respond 429 with `Retry-After`.
- WHEN more than 5 codes are requested for one user in an hour THE SYSTEM SHALL respond 429.

#### REQ-010: Manage my own account
- WHEN a user changes their email or mobile number THE SYSTEM SHALL keep the old value until the new one is verified with a code.
- WHEN a user changes their password THE SYSTEM SHALL require the current password and end their other sessions.
- WHEN a user sets a preferred time zone (an IANA name such as `America/Edmonton`) THE SYSTEM SHALL show all times to that user in that zone, while storing and exchanging them in UTC.
- WHEN a user has not chosen a time zone THE SYSTEM SHALL use the household time zone (default `America/Edmonton`, UTC-06:00 year-round since 2026-11-01).

### Family Members

#### REQ-011: Family member profiles
- WHEN a guardian creates a member with a display name and colour THE SYSTEM SHALL return it with a UUID.
- WHEN a member with history is deleted THE SYSTEM SHALL archive it instead, keeping its history in reports.
- WHEN a member has no linked account THE SYSTEM SHALL send that member's reminders to its watchers.

### Scheduling

#### REQ-012: Three kinds of item: tasks, calendar events and reminders
- WHEN a user creates an item THE SYSTEM SHALL require `type` to be `task`, `event` or `reminder`, plus a title, a start and at least one assigned member, and SHALL respond 201 with a `Location` header.
- WHEN a `member` creates an item of any kind assigned only to their own profile THE SYSTEM SHALL accept it with every option (recurrence, reminders, notes, duration), and SHALL respond 403 for an item assigned to anyone else.
- WHEN a `member` edits or deletes an item THE SYSTEM SHALL allow it only for items they created; guardians and admins may edit or delete any item, including those kids created, and may add more items for any member.
- WHEN an item is updated with a stale `If-Match` ETag THE SYSTEM SHALL respond 412.
- WHEN an item is deleted THE SYSTEM SHALL archive it and its linked items, remove their future occurrences and keep past ones.

#### REQ-040: Tasks create a linked calendar event and reminder
- WHEN a task is created THE SYSTEM SHALL create a linked calendar event with the task's start, duration and recurrence, and a linked reminder at the task's start (or the reminders given in the request).
- WHEN a task's schedule changes THE SYSTEM SHALL apply the same change to its linked event and reminders.
- WHEN a task occurrence is completed or skipped THE SYSTEM SHALL stop its linked reminders for that occurrence and show the status on the calendar event.
- WHEN any user, including a member for their own task, creates a task THE SYSTEM SHALL set `counts_for_rewards` to true; only a guardian or admin can turn it off.
- WHEN a user edits a linked event's time directly THE SYSTEM SHALL respond 409 and point to the task, because the task owns the schedule.

#### REQ-041: Calendar events with optional reminders
- WHEN an event is created with reminders THE SYSTEM SHALL create one linked reminder per entry, each at its offset before the event (e.g. 1 day, 1 hour).
- WHEN an event occurrence is cancelled THE SYSTEM SHALL cancel its reminders for that occurrence.
- WHEN events are reported THE SYSTEM SHALL exclude them from completion reports and rewards.

#### REQ-042: Standalone reminders
- WHEN a standalone reminder's time arrives THE SYSTEM SHALL notify its member on their channels.
- WHEN the member acknowledges it THE SYSTEM SHALL stop repeats for that occurrence and mark it `acknowledged`.
- WHEN a reminder occurrence is never acknowledged THE SYSTEM SHALL mark it `expired` after its repeats end, with no reward penalty.

#### REQ-013: One-off and recurring schedules
- WHEN an item is saved without a recurrence THE SYSTEM SHALL create exactly one occurrence.
- WHEN an item has a recurrence with frequency minutely, hourly, daily, weekly or monthly THE SYSTEM SHALL create occurrences for the next 60 days and extend the window daily.
- WHEN a minutely recurrence has an interval under 5 minutes THE SYSTEM SHALL respond 422.
- WHEN a recurring item's rule or start changes THE SYSTEM SHALL regenerate future pending occurrences and leave completed, skipped, acknowledged and past ones unchanged.
- WHEN the household time zone observes daylight saving THE SYSTEM SHALL keep occurrences at the same local time.

#### REQ-014: Task assignment modes and rotation
- WHEN a task uses `rotate` THE SYSTEM SHALL assign successive occurrences to the next assignee in order.
- WHEN a task uses `any` and one assignee completes it THE SYSTEM SHALL mark it done for all.

#### REQ-015: Agenda and calendar
- WHEN a user requests occurrences for a range THE SYSTEM SHALL return those they may see, ordered by time, paginated by cursor.
- WHEN a task occurrence is still pending after its due time plus the task's grace period THE SYSTEM SHALL mark it `missed`.

#### REQ-016: Complete, skip, undo and reschedule tasks
- WHEN an allowed user completes a task occurrence THE SYSTEM SHALL record who completed it and when, and stop its reminders.
- WHEN a user skips a task occurrence with a reason THE SYSTEM SHALL mark it `skipped`.
- WHEN a completion is undone within 24 hours THE SYSTEM SHALL return the occurrence to `pending` or `missed`.
- WHEN a single occurrence is rescheduled THE SYSTEM SHALL move it, and for a task its linked event and reminders, without changing the series.
- WHEN someone tries to complete an event or reminder occurrence THE SYSTEM SHALL respond 422.

#### REQ-017: Music practice tasks
- WHEN a practice task occurrence is completed with `practice_minutes` THE SYSTEM SHALL store the minutes against the member and instrument.
- WHEN a user logs an unscheduled practice session THE SYSTEM SHALL store it and include it in practice reports.

#### REQ-036: Quick add for kids' own tasks, events and reminders
- WHEN a member opens quick add THE SYSTEM SHALL ask only for kind, title, time, repeat preset and optional end date, with sensible defaults (reminder, today, next whole hour, once).
- WHEN a member saves a quick task THE SYSTEM SHALL create it for their own profile with its linked event and reminder, counting toward rewards.
- WHEN a member opens one of their own items THE SYSTEM SHALL let them change any of its settings in the full editor.
- WHEN a guardian changes or deletes an item a kid created THE SYSTEM SHALL notify the kid of the change.

#### REQ-037: Parent console
- WHEN a guardian opens the console THE SYSTEM SHALL show Members, Schedules, Rewards and Reports, and hide System.
- WHEN an admin opens the console THE SYSTEM SHALL also show System.
- WHEN a member opens a console address THE SYSTEM SHALL show their own Today view instead.

### Notifications

#### REQ-018: Reminder notifications
- WHEN a reminder's send time arrives and it is still relevant (its task occurrence is pending, its event is not cancelled, or it is standalone and unacknowledged) THE SYSTEM SHALL send it on each channel the recipient has enabled within 60 seconds.
- WHEN a reminder has `repeat_every_minutes` THE SYSTEM SHALL repeat it until its task is completed or skipped, it is acknowledged, or `repeat_max` is reached.
- WHEN a delivery fails THE SYSTEM SHALL retry up to 3 times with backoff and record the failure.

#### REQ-019: Notification preferences and quiet hours
- WHEN a reminder falls within the recipient's quiet hours and the item is not marked urgent THE SYSTEM SHALL send it when quiet hours end.
- WHEN a user turns a channel off THE SYSTEM SHALL stop using it for that user.

#### REQ-020: Browser push subscriptions
- WHEN a client registers a push subscription THE SYSTEM SHALL store it for the signed-in user and use it for push reminders.
- WHEN the push service reports a subscription gone (404 or 410) THE SYSTEM SHALL delete it.

#### REQ-033: ntfy notifications
- WHEN a user enables ntfy THE SYSTEM SHALL give them a private topic and a subscribe link or QR code.
- WHEN a reminder is due for a user with ntfy enabled THE SYSTEM SHALL publish it to their topic with the title, time and a link that opens the occurrence.

#### REQ-034: Telegram notifications
- WHEN a user starts linking THE SYSTEM SHALL give a one-time link to the bot that expires after 15 minutes, and SHALL link the chat when the user presses Start.
- WHEN a reminder is due for a linked user with Telegram enabled THE SYSTEM SHALL send it to their chat with Done and Snooze 10 min buttons.
- WHEN the user presses Done THE SYSTEM SHALL complete the occurrence as that user, applying the same permission checks as the app.

#### REQ-035: Pluggable SMS provider
- WHEN the SMS provider is `none` THE SYSTEM SHALL hide SMS everywhere and refuse SMS invitations with 422.
- WHEN the provider is changed THE SYSTEM SHALL use the new provider for the next message without a restart.

### Reporting

#### REQ-021: Completion trends
- WHEN a user requests a completion report for a range and interval THE SYSTEM SHALL return one bucket per interval per group, including empty buckets.
- WHEN a `member` requests a report THE SYSTEM SHALL include only their own and watched members' data.

#### REQ-022: Practice trends
- WHEN a practice report is requested THE SYSTEM SHALL return total minutes, target minutes and session count per interval.

#### REQ-023: Streaks and summary
- WHEN a summary is requested THE SYSTEM SHALL return per member: due today, done today, current streak and best streak.

#### REQ-024: CSV export
- WHEN a report is requested with `format=csv` THE SYSTEM SHALL return `text/csv` with a header row and the same data as the JSON report.

### Rewards

#### REQ-038: Reward points
- WHEN a household-local day ends and every counting task occurrence due that day for a member was done that day THE SYSTEM SHALL add the daily reward (default +10) to that member's points.
- WHEN a household-local week (Monday to Sunday) ends and every counting task occurrence due that week for a member is done THE SYSTEM SHALL add the weekly reward (default +20).
- WHEN a week ends THE SYSTEM SHALL subtract the missed penalty (default 5) for each counting task occurrence of that member still `missed` or `pending`.
- WHEN a member had no counting task occurrences in a day or week THE SYSTEM SHALL award nothing for that period.
- WHEN a guardian skips a task occurrence THE SYSTEM SHALL treat it as excused (not counted), and WHEN a member skips one THE SYSTEM SHALL treat it as not done.
- WHEN a period has been evaluated THE SYSTEM SHALL not evaluate it again, so later completions do not change its points.

#### REQ-039: Points balance, history and adjustments
- WHEN a user requests balances THE SYSTEM SHALL return each visible member's current balance and this week's earned and lost points.
- WHEN a guardian adds an adjustment or redemption with a note THE SYSTEM SHALL record it in the ledger and update the balance.
- WHEN a member tries to add a ledger entry THE SYSTEM SHALL respond 403.
- WHEN a member earns or loses points THE SYSTEM SHALL notify them with the reason.

### Administration

#### REQ-025: Manage users
- WHEN an administrator disables a user THE SYSTEM SHALL end the user's sessions and refuse their sign-in.
- WHEN an administrator would remove the last active administrator THE SYSTEM SHALL respond 409.

#### REQ-026: System settings
- WHEN an administrator changes the household time zone THE SYSTEM SHALL regenerate future pending occurrences.
- WHEN an administrator sends a test message THE SYSTEM SHALL report delivery success or the provider's error.

#### REQ-027: Audit log
- WHEN a sign-in, failed sign-in, invitation, role change, password change or settings change happens THE SYSTEM SHALL record actor, action, target, address and time.
- WHEN an administrator lists audit events THE SYSTEM SHALL return them newest first, filterable by action and actor.

#### REQ-028: Backups
- WHEN the nightly backup time arrives THE SYSTEM SHALL write `backup_<compact UTC>.db` and delete backups older than 30 days.
- WHEN an administrator requests a backup THE SYSTEM SHALL respond 202 and list it once written.

#### REQ-029: Delivery log and health
- WHEN an administrator lists notifications with `status=failed` THE SYSTEM SHALL return failed deliveries with the provider error.
- WHEN `GET /v1/health` is called THE SYSTEM SHALL respond 200 with database and worker status and no personal data.

### Clients and Deployment

#### REQ-030: Responsive, installable web app
- WHEN the app is opened at widths from 360 px to 1920 px THE SYSTEM SHALL show every screen without horizontal scrolling.
- WHEN a supported browser visits over HTTPS THE SYSTEM SHALL offer installation and show cached screens while offline, read-only.

#### REQ-031: Sideloaded Android app
- WHEN the APK is installed on a phone with a UnifiedPush distributor (ntfy) and the user signs in THE SYSTEM SHALL register for notifications and show reminders as Android notifications, with no Google services required.
- WHEN the phone is not on the home network or tailnet THE SYSTEM SHALL show a clear "not connected" screen.

#### REQ-032: Home server deployment
- WHEN the container boots THE SYSTEM SHALL start the web and worker services and apply pending migrations.
- WHEN a device on the home network, or on the tailnet, opens the app's address THE SYSTEM SHALL serve it over HTTPS with a certificate the device trusts.


## Design

### Architecture
```
 Browser / PWA / Android APK (Capacitor + UnifiedPush)
            │ HTTPS  https://192.168.x.x (Caddy internal CA; a domain later)  (LAN; tailnet devices reach the same address)
            ▼
 Caddy ──► gunicorn ──► Django + DRF  (/v1/* JSON API, serves built SPA)
   │                       │
   └──► ntfy server        SQLite (WAL) ◄── Huey worker (SqliteHuey): occurrence generation,
                                              reminders, Telegram long-polling, backups, retries
                                   ▼
        clients/: ntfy · Telegram Bot API · SMTP email · SMS (Twilio or Android gateway) · browser push (VAPID)
```
- One LXC container (Debian 12) with a fixed LAN address, running four systemd services: `caddy`, `haverhill-web` (gunicorn), `haverhill-worker` (Huey with periodic tasks) and `ntfy`.
- **Network:** the app listens on its 192.168.x.x address only. Away from home, a phone or laptop on the tailnet reaches that address through the home server's Tailscale subnet route. The app has no tailnet-specific code (decision 1).
- **HTTPS on the LAN:** passwords, secure cookies, the installable PWA and browser push all need HTTPS. Caddy provides it in one of two ways:
  - *Later, if a domain is bought:* a domain you own (e.g. `haverhill.example.ca`) with a DNS record pointing at 192.168.x.x and a free Let's Encrypt certificate obtained by DNS challenge. Every device trusts it with no setup.
  - *Now (no domain yet):* Caddy's internal certificate authority issues the certificate for the 192.168.x.x address (and an optional local name). Its root certificate is installed once on each device (Android: Settings → Security → Encryption & credentials → Install a certificate → CA certificate). The APK's network security config trusts user-installed CAs; the ntfy app's handling of a private CA is checked in phase 01.
  - Switching to a domain later changes only the Caddy config and `PUBLIC_BASE_URL`; devices then no longer need the root certificate.
- **Outbound internet** from the container is needed only for Telegram, Twilio, the SMTP relay and browser push services. Nothing inbound: the Telegram bot uses long polling, not a webhook.
- `ALLOWED_NETWORKS` (e.g. `192.168.1.0/24,100.64.0.0/10`) is enforced in middleware on the real client address.

### Notification channels
| Channel | Works on GrapheneOS without Google? | Cost | Notes |
|---|---|---|---|
| ntfy (self-hosted) | Yes: the ntfy app (F-Droid) keeps its own connection to the server | Free | Recommended phone channel. Also the UnifiedPush distributor for the Android APK. Works while the phone is on the LAN or tailnet |
| Telegram | Yes: Telegram (or Telegram FOSS) keeps its own connection when Google services are missing | Free | Household bot with Done and Snooze buttons. Works anywhere the phone has internet, even off the tailnet |
| Email | Yes, through any mail app | Free (existing mail account as SMTP relay) | Good for events and digests; slow for "drink water" nags |
| SMS | Yes, built into the phone | See *SMS* below | Most universal; costs a little per message |
| Browser push | **No** in Vanadium without sandboxed Google Play (Chromium push relies on Google's FCM) | Free | For desktop browsers and phones with Google services |

### SMS
- Sending a text from a server needs a gateway that hands the message to the mobile carriers. Twilio is the best-known gateway: you rent a phone number from it and pay per message; the app calls its API, and Twilio delivers the text from that number.
- **Twilio cost in Canada** (USD, from Twilio's price page, 2026-12): number about $1.15/month; each outbound text $0.0083 plus a carrier fee of $0.0064 to $0.0087, so roughly $0.016 per text. Example: 300 texts a month (sign-in codes plus a few reminders for a family of four) is about $6 USD a month including the number. It is not free; the free trial only sends to numbers you verify and adds a trial notice. Twilio may also require a short use-case registration for the number.
- **Free alternative:** an `android_gateway` provider that uses a spare Android phone with an unlimited-text plan, running an open-source SMS gateway app on the LAN. The app posts each message to that phone, which sends it as a normal text. Cost is the phone plan; the trade-off is one more device to keep charged and online.
- **No SMS:** setting the provider to `none` hides SMS entirely; second-factor codes go by email.
- The provider is a setting (REQ-035), so you can start without SMS and add it later.

### Stack (proposed; dependencies need approval per dev-standards)
| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.12, Django 5.x, Django REST Framework, drf-spectacular (OpenAPI) | Mature auth, sessions, migrations, admin tooling; dev-standards has Django rules |
| Validation | DRF serializers with unknown fields rejected | Boundary validation rule |
| Jobs | Huey with `SqliteHuey` | No Redis needed; periodic tasks; same SQLite host |
| Recurrence | `python-dateutil` rrule + `zoneinfo` | RFC 5545 RRULE support |
| Passwords | Django Argon2 hasher; breached-password check against a bundled list (no outbound call) | Offline, strong |
| Notifications | `httpx` clients for ntfy, Telegram Bot API and Android SMS gateway; Twilio REST client; Django SMTP backend; `pywebpush` | One client module each in `clients/` |
| Frontend | React 18 + Vite + TypeScript (strict), TanStack Query, Zod, React Router, `vite-plugin-pwa`, Recharts | dev-standards React rules |
| Android | Capacitor wrapping the built SPA, with a UnifiedPush connector (ntfy as distributor) | Reuses the web UI; works on GrapheneOS without Google services |
| Edge | Caddy (TLS, reverse proxy), ntfy server | Automatic certificates; self-hosted push |
| Tooling | `uv` + `uv.lock`, ruff, mypy `--strict`, pytest, Vitest, Playwright, gitleaks | dev-standards lint and test scripts |

### Repository layout
```
haverhill-manager/
  backend/           Django project: config/, accounts/, members/, scheduling/, notifications/, reports/, admin_console/
    */services/      business logic        */clients/  email.py, sms.py, webpush.py
  frontend/          Vite app: src/pages, src/components, src/hooks, src/api, src/utils/datetime.ts
  android/           Capacitor project (generated, wraps frontend/dist)
  deploy/            lxc/ setup script, systemd/*.service, tailscale-serve notes
  docs/              REQUIREMENTS.md, specs/, plans/, api/openapi.yaml (generated)
  scripts/test/      dev-standards test and lint scripts
  tests/             acceptance/, integration/, unit/, retired/
  .env.example  .dev-standards.yml  CHANGELOG.md
```

### Time zones (project override, agreed by Anjana 2026-12-12)
- All backend timestamps are stored, processed, logged and exchanged in UTC (`2026-12-05T18:49:12.345Z`), as dev-standards require.
- **Override:** the UI shows times in each user's preferred time zone (`users.timezone`, an IANA name), falling back to the household time zone. This override will be written into the project's `CLAUDE.md`/`AGENTS.md`. All formatting stays in `src/utils/datetime.ts`.
- The household default is `America/Edmonton`. Alberta moved to permanent UTC-06:00 ("Alberta Time") on 2026-11-01, the same offset as Saskatchewan (`America/Regina`). The container's tzdata and Python's `tzdata` package must be release 2026c or later so that `America/Edmonton` stops changing clocks.
- Recurrence is expanded in the household time zone so "7:00 every day" stays at 7:00 local time even in zones that still change clocks; occurrences are stored in UTC. Report buckets use the household time zone.

### Item model
| | Task | Calendar event | Reminder |
|---|---|---|---|
| What it is | Something a member must do (chore, homework, practice) | Something on the calendar (appointment, lesson, birthday) | An alert about anything |
| Created with | A linked calendar event and at least one linked reminder | Optional linked reminders | Standalone, or linked to a task or event |
| Completed? | Yes: done, skipped or missed | No: scheduled or cancelled | Acknowledged or expired |
| Counts toward rewards | Yes, including kids' own tasks (a guardian can turn one off) | No | No |
| Schedule | One-off or recurring | One-off or recurring | One-off or recurring; when linked, an offset before its parent |

- All three are rows in `items` with a `type`. Linked items point to their task or event through `parent_item_id`; a task's linked event mirrors its schedule and cannot be retimed on its own (409); a linked reminder has `offset_minutes` instead of its own start.
- Recurrence presets map to RRULEs: every N minutes `FREQ=MINUTELY;INTERVAL=N` (N ≥ 5), at minute M of every hour `FREQ=HOURLY;BYMINUTE=M`, every N hours `FREQ=HOURLY;INTERVAL=N`, times on days `FREQ=DAILY;BYHOUR=…;BYMINUTE=…` or `FREQ=WEEKLY;BYDAY=…`, monthly `FREQ=MONTHLY;BYMONTHDAY=15` or `FREQ=MONTHLY;BYDAY=2TU`. An optional active window (e.g. 08:00 to 20:00) limits minutely and hourly rules.

### Data model (SQLite; all IDs are UUIDv7 strings, all timestamps UTC)
| Table | Key columns |
|---|---|
| `users` | id, email (unique, nullable), phone_e164 (unique, nullable), password_hash, role (`admin`·`guardian`·`member`), status (`active`·`disabled`), mfa_channel (`email`·`sms`), timezone (IANA, nullable), member_id (nullable, unique), last_login_at, created_at, updated_at |
| `invitations` | id, channel, destination, role, member_id, token_hash, invited_by, expires_at, accepted_at, revoked_at, created_at |
| `mfa_challenges` | id, user_id (or invitation_id), purpose (`login`·`invite`·`reset`·`contact_change`), channel, code_hash, attempts, expires_at, consumed_at |
| `trusted_devices` | id, user_id, token_hash, label, last_used_at, expires_at |
| `members` | id, display_name, colour, avatar_emoji, birth_date (date, nullable), archived_at, created_at |
| `member_watchers` | member_id, user_id |
| `items` | id, type (`task`·`event`·`reminder`), parent_item_id (nullable; linked event or reminder), counts_for_rewards (tasks only; default true), offset_minutes (linked reminders), channels (reminders; JSON list of `ntfy`·`telegram`·`email`·`sms`·`push`, or null = user default), repeat_every_minutes, repeat_max (reminders), active_window_start, active_window_end (local `HH:MM`, nullable), title, notes, location, all_day, start_at, start_date, duration_minutes, rrule, rrule_until, assignment_mode (`each`·`any`·`rotate`), grace_minutes, urgent, instrument, target_minutes, created_by, archived_at, version, created_at, updated_at |
| `item_assignees` | item_id, member_id, position |
| `occurrences` | id, item_id, member_id (null for `any`), scheduled_at, due_date (all-day), status (tasks `pending`·`done`·`skipped`·`missed`; events `scheduled`·`cancelled`; reminders `pending`·`acknowledged`·`expired`), parent_occurrence_id (linked items), is_exception, completed_at, completed_by, skip_reason, note, practice_minutes, updated_at |
| `practice_sessions` | id, member_id, occurrence_id (nullable), instrument, started_at, duration_minutes, notes, created_by |
| `points_ledger` | id, member_id, kind (`daily_reward`·`weekly_reward`·`missed_penalty`·`adjustment`·`redemption`), points (signed integer), period_start (date, nullable), period_end (date, nullable), occurrence_ids (JSON), note, created_by (null for automatic), created_at; unique (member_id, kind, period_start) for automatic kinds |
| `notifications` | id, occurrence_id, user_id, channel, send_at, attempt, status (`queued`·`sent`·`failed`·`held`), provider_ref, error, sent_at |
| `ntfy_subscriptions` | id, user_id, topic (random, 32 chars), platform (`ntfy_app`·`unifiedpush`), endpoint (UnifiedPush URL, nullable), created_at |
| `telegram_links` | id, user_id (unique), chat_id, username, link_code_hash, link_expires_at, linked_at |
| `push_subscriptions` | id, user_id, endpoint, p256dh, auth, platform, user_agent, created_at |
| `notification_preferences` | user_id, channels_by_type (JSON), quiet_start (local `HH:MM`), quiet_end |
| `settings` | key, value (JSON): household_name, household_timezone (default `America/Edmonton`), sms_provider (`twilio`·`android_gateway`·`none`), daily_reward_points (10), weekly_reward_points (20), missed_penalty_points (5), trusted_device_days (default 30, max 30) (0 = off), default_channels, backup_time |
| `audit_events` | id, actor_user_id, action, target_type, target_id, ip, metadata (JSON), created_at |
| `backups` | id, file_name, size_bytes, status, created_at |

Indexes: `occurrences(scheduled_at)`, `occurrences(member_id, scheduled_at)`, `occurrences(item_id, status)`, `notifications(status, send_at)`, `audit_events(created_at)`.

### API conventions
- Base path `/v1`; kebab-case plural paths; `snake_case` JSON; IDs as strings; timestamps ISO 8601 UTC with ms; dates `YYYY-MM-DD`; every documented field present (`null` when empty).
- Auth: Django session cookie (`Secure`, `HttpOnly`, `SameSite=Lax`) plus CSRF token header `X-CSRFToken` on unsafe methods. The Android app uses the same cookie inside its WebView.
- Time zones: payloads are UTC; the client converts for display using `timezone` (or `household_timezone`) from `GET /v1/me`.
- Lists: `?cursor=&page_size=` (default 50, max 200) → `{ "data": [...], "next_cursor": "...", "has_more": true }`.
- Concurrency: `ETag` on items and occurrences; `PATCH` requires `If-Match` (412 on mismatch).
- Idempotency: `POST` that sends messages (invitations, resends, test messages, completions) accepts `Idempotency-Key`.
- Every response carries `X-Request-ID`.
- Errors: RFC 9457 `application/problem+json`, `type` under `https://haverhill.local/problems/…`:
```json
{
  "type": "https://haverhill.local/problems/validation-error",
  "title": "Validation failed",
  "status": 422,
  "detail": "One or more fields are invalid.",
  "instance": "/v1/items",
  "request_id": "01JF3Q8Z5T9M2K7W4H6N0RXB1C",
  "errors": [{ "field": "rrule", "message": "Unsupported frequency SECONDLY." }]
}
```

### Endpoints
Auth column: **P** public (explicit opt-out), **U** any signed-in user, **G** guardian or admin, **A** admin. Object-level checks apply on top.

| Method & path | Auth | Purpose | Success |
|---|---|---|---|
| `POST /v1/auth/sessions` | P | Password step of sign-in | 202 challenge (or 200 if trusted device) |
| `POST /v1/auth/mfa-verifications` | P | Submit code for any challenge | 200 user / 204 |
| `POST /v1/auth/mfa-challenges/{challenge_id}/resends` | P | Re-send code | 202 |
| `GET /v1/auth/sessions/current` | U | Who am I, session expiry | 200 |
| `DELETE /v1/auth/sessions/current` | U | Sign out | 204 |
| `POST /v1/auth/password-resets` | P | Start reset | 202 |
| `POST /v1/auth/password-resets/{reset_id}/confirmations` | P | Code + new password | 204 |
| `GET /v1/invitation-tokens/{token}` | P | Preview invitation | 200 / 410 |
| `POST /v1/invitation-tokens/{token}/acceptances` | P | Set password, send code | 202 challenge |
| `POST /v1/invitations` · `GET /v1/invitations` | A | Invite, list | 201 / 200 |
| `DELETE /v1/invitations/{invitation_id}` | A | Revoke | 204 |
| `POST /v1/invitations/{invitation_id}/resends` | A | New link, old one invalid | 202 |
| `GET /v1/me` · `PATCH /v1/me` | U | Profile, contact change (code-verified) | 200 / 200 or 202 |
| `PUT /v1/me/password` | U | Change password | 204 |
| `GET /v1/me/trusted-devices` · `DELETE /v1/me/trusted-devices/{device_id}` | U | Trusted devices | 200 / 204 |
| `GET /v1/me/notification-preferences` · `PUT …` | U | Channels, quiet hours | 200 |
| `GET /v1/push-config` | U | VAPID public key | 200 |
| `POST /v1/me/push-subscriptions` · `DELETE …/{subscription_id}` | U | Register / remove browser push | 201 / 204 |
| `GET` · `POST /v1/me/ntfy-subscriptions` · `DELETE …/{subscription_id}` | U | ntfy topic or UnifiedPush endpoint | 200 / 201 / 204 |
| `POST /v1/me/telegram-links` · `DELETE /v1/me/telegram-links/current` | U | Start / remove Telegram link | 201 / 204 |
| `GET /v1/members` · `POST /v1/members` | U / G | List / create | 200 / 201 |
| `GET` · `PATCH` · `DELETE /v1/members/{member_id}` | U / G / G | Read, edit, archive | 200 / 200 / 204 |
| `GET /v1/items` · `POST /v1/items` | U / U* | List / create (*members: any type, assigned only to themselves; quick add uses the same endpoint) | 200 / 201 |
| `GET` · `PATCH` · `DELETE /v1/items/{item_id}` | U / U* / U* | Read, edit (If-Match), archive (*members: only items they created) | 200 / 200 / 204 |
| `GET /v1/occurrences` | U | Agenda for a range | 200 |
| `GET` · `PATCH /v1/occurrences/{occurrence_id}` | U | Read; reschedule one / add note | 200 |
| `POST /v1/occurrences/{occurrence_id}/completions` | U | Mark a task done (+ practice minutes) | 201 |
| `DELETE /v1/occurrences/{occurrence_id}/completions/current` | U | Undo within 24 h | 204 |
| `POST /v1/occurrences/{occurrence_id}/skips` | U | Skip a task with reason | 201 |
| `POST /v1/occurrences/{occurrence_id}/cancellations` | U* | Cancel one event occurrence (and its reminders) | 201 |
| `POST /v1/occurrences/{occurrence_id}/acknowledgements` | U | Acknowledge a reminder (stops repeats) | 201 |
| `GET /v1/practice-sessions` · `POST /v1/practice-sessions` | U | Practice log | 200 / 201 |
| `GET /v1/points/balances` | U | Balance and this week's points per visible member | 200 |
| `GET /v1/points/ledger-entries` · `POST /v1/points/ledger-entries` | U / G | Points history / adjustment or redemption | 200 / 201 |
| `GET /v1/reward-settings` · `PATCH /v1/reward-settings` | U / G | Point values | 200 |
| `GET /v1/reports/summary` | U | Dashboard tiles | 200 |
| `GET /v1/reports/completion` | U | Completion trends | 200 |
| `GET /v1/reports/practice` | U | Practice trends | 200 |
| `GET /v1/reports/streaks` | U | Streaks per member/item | 200 |
| `GET /v1/reports/exports` | U | CSV of any report | 200 `text/csv` |
| `GET /v1/admin/users` · `PATCH /v1/admin/users/{user_id}` | A | List, role/status | 200 |
| `POST /v1/admin/users/{user_id}/session-revocations` | A | End all sessions | 204 |
| `GET /v1/admin/settings` · `PATCH /v1/admin/settings` | A | Settings (incl. SMS provider) | 200 |
| `POST /v1/admin/test-messages` | A | Test any channel | 200 |
| `GET /v1/admin/audit-events` | A | Audit log | 200 |
| `GET /v1/admin/notifications` | A | Delivery log | 200 |
| `GET /v1/admin/backups` · `POST /v1/admin/backups` | A | List / start backup | 200 / 202 |
| `GET /v1/admin/backups/{backup_id}/file` | A | Download | 200 `application/octet-stream` |
| `GET /v1/health` | P | Liveness, DB and worker status | 200 / 503 |

### Request and response payloads

#### Sign-in
`POST /v1/auth/sessions`
```json
{ "identifier": "anjana@example.com", "password": "correct horse battery staple" }
```
`202 Accepted`
```json
{
  "challenge_id": "0193b8e2-6f1a-7c3d-9a4e-2b7f0c1d5e6a",
  "channel": "sms",
  "destination_hint": "+1 ••• ••• ••42",
  "expires_at": "2026-12-12T19:20:00.000Z",
  "resend_available_at": "2026-12-12T19:11:00.000Z"
}
```
`POST /v1/auth/mfa-verifications`
```json
{ "challenge_id": "0193b8e2-6f1a-7c3d-9a4e-2b7f0c1d5e6a", "code": "482913", "trust_device": false }
```
`200 OK` (sets session cookie; also returned by `GET /v1/me`)
```json
{
  "user": {
    "id": "0193b8e0-1111-7aaa-8bbb-000000000001",
    "display_name": "Anjana",
    "email": "anjana@example.com",
    "phone_e164": "+16135550142",
    "role": "admin",
    "mfa_channel": "sms",
    "timezone": "America/Edmonton",
    "household_timezone": "America/Edmonton",
    "telegram_linked": false,
    "member_id": "0193b8e0-2222-7aaa-8bbb-000000000001",
    "watched_member_ids": ["0193b8e0-2222-7aaa-8bbb-000000000002"],
    "created_at": "2026-12-12T19:00:00.000Z",
    "last_login_at": "2026-12-12T19:10:42.120Z"
  },
  "session_expires_at": "2027-01-11T19:10:42.120Z"
}
```
For `invite`, `reset` and `contact_change` challenges, a correct code returns `204` (or `200` with the user when it also signs in, as for invitations).

#### Invitations
`POST /v1/invitations`
```json
{ "channel": "email", "destination": "grandma@example.com", "role": "guardian", "member_id": null, "display_name": "Grandma" }
```
`201 Created`, `Location: /v1/invitations/{id}`
```json
{
  "id": "0193b8e3-…",
  "channel": "email",
  "destination_hint": "gr•••@example.com",
  "role": "guardian",
  "member_id": null,
  "display_name": "Grandma",
  "status": "pending",
  "invited_by": "0193b8e0-1111-7aaa-8bbb-000000000001",
  "expires_at": "2026-12-15T19:12:00.000Z",
  "created_at": "2026-12-12T19:12:00.000Z"
}
```
`GET /v1/invitation-tokens/{token}` → `{ "household_name": "Haverhill", "role": "guardian", "display_name": "Grandma", "destination_hint": "gr•••@example.com", "expires_at": "…" }`

`POST /v1/invitation-tokens/{token}/acceptances`
```json
{ "display_name": "Grandma", "password": "a long passphrase here", "mfa_channel": "email" }
```
→ `202` challenge body as for sign-in.

#### Members
`POST /v1/members`
```json
{ "display_name": "Maya", "colour": "#7C3AED", "avatar_emoji": "🎻", "birth_date": "2016-04-09", "watcher_user_ids": ["0193b8e0-1111-7aaa-8bbb-000000000001"] }
```
`201 Created`
```json
{
  "id": "0193b8e0-2222-7aaa-8bbb-000000000002",
  "display_name": "Maya",
  "colour": "#7C3AED",
  "avatar_emoji": "🎻",
  "birth_date": "2016-04-09",
  "linked_user_id": null,
  "watcher_user_ids": ["0193b8e0-1111-7aaa-8bbb-000000000001"],
  "archived_at": null,
  "created_at": "2026-12-12T19:13:00.000Z"
}
```

#### Items
`POST /v1/items`: a task (creates its linked calendar event and reminders)
```json
{
  "type": "task",
  "title": "Bring dishes to the sink",
  "notes": null,
  "location": null,
  "all_day": false,
  "start_at": "2026-12-13T01:30:00.000Z",
  "start_date": null,
  "duration_minutes": 10,
  "rrule": "FREQ=DAILY",
  "rrule_until": null,
  "active_window_start": null,
  "active_window_end": null,
  "assignment_mode": "rotate",
  "assignee_member_ids": ["0193b8e0-2222-7aaa-8bbb-000000000002", "0193b8e0-2222-7aaa-8bbb-000000000003"],
  "grace_minutes": 60,
  "urgent": false,
  "counts_for_rewards": true,
  "instrument": null,
  "target_minutes": null,
  "show_on_calendar": true,
  "reminders": [
    { "offset_minutes": 0, "channels": ["ntfy"], "repeat_every_minutes": 15, "repeat_max": 3 }
  ]
}
```
(`start_at` 01:30 UTC is 19:30 the evening before in `America/Edmonton`.) `reminders` defaults to one reminder at the start; a member may send `counts_for_rewards` only as `true`. A practice task adds `"instrument": "violin", "target_minutes": 30`.

`201 Created`, `Location: /v1/items/{id}`, `ETag: "1"`: the request fields plus
```json
{
  "id": "0193b8e4-…",
  "parent_item_id": null,
  "linked_event_id": "0193b8e4-…-e",
  "reminders": [
    { "id": "0193b8e5-…", "offset_minutes": 0, "channels": ["ntfy"], "repeat_every_minutes": 15, "repeat_max": 3 }
  ],
  "timezone": "America/Edmonton",
  "next_occurrence_at": "2026-12-13T01:30:00.000Z",
  "created_by": "0193b8e0-1111-7aaa-8bbb-000000000001",
  "archived_at": null,
  "version": 1,
  "created_at": "2026-12-12T19:14:00.000Z",
  "updated_at": "2026-12-12T19:14:00.000Z"
}
```

A calendar event with two reminders (1 day and 1 hour before):
```json
{
  "type": "event",
  "title": "Violin lesson",
  "location": "Music school",
  "start_at": "2026-12-16T23:00:00.000Z",
  "duration_minutes": 45,
  "rrule": "FREQ=WEEKLY;BYDAY=TU",
  "assignee_member_ids": ["0193b8e0-2222-7aaa-8bbb-000000000002"],
  "reminders": [
    { "offset_minutes": 1440, "channels": ["telegram"], "repeat_every_minutes": null, "repeat_max": null },
    { "offset_minutes": 60, "channels": ["ntfy"], "repeat_every_minutes": null, "repeat_max": null }
  ]
}
```

A standalone reminder (one-off), and a recurring one with an active window:
```json
{ "type": "reminder", "title": "Call Sam to get the science notes", "start_at": "2026-12-17T00:00:00.000Z", "rrule": null, "assignee_member_ids": ["0193b8e0-2222-7aaa-8bbb-000000000003"], "channels": null, "repeat_every_minutes": 30, "repeat_max": 2 }
```
```json
{ "type": "reminder", "title": "Drink a glass of water", "start_at": "2026-12-13T14:00:00.000Z", "rrule": "FREQ=HOURLY;INTERVAL=2", "active_window_start": "08:00", "active_window_end": "20:00", "assignee_member_ids": ["0193b8e0-2222-7aaa-8bbb-000000000002"], "channels": ["ntfy"], "repeat_every_minutes": null, "repeat_max": null }
```
Fields left out take their defaults; every documented field is present in responses.

`PATCH /v1/items/{item_id}` with `If-Match: "1"` takes any subset of the create fields; sending `reminders` replaces the linked reminders; `scope` (`"future"` default) controls regeneration of future occurrences. On a task, schedule changes flow to its linked event and reminders.

`GET /v1/items?type=task&member_id=…&parent_item_id=…&archived=false&cursor=…`

#### Occurrences
`GET /v1/occurrences?from=2026-12-13T06:00:00.000Z&to=2026-12-14T06:00:00.000Z&member_id=…&type=task,reminder&status=pending,missed`
```json
{
  "data": [
    {
      "id": "0193b8e6-…",
      "item": { "id": "0193b8e4-…", "type": "task", "title": "Bring dishes to the sink", "parent_item_id": null, "urgent": false, "counts_for_rewards": true, "instrument": null, "target_minutes": null },
      "member": { "id": "0193b8e0-2222-7aaa-8bbb-000000000002", "display_name": "Maya", "colour": "#7C3AED" },
      "scheduled_at": "2026-12-13T01:30:00.000Z",
      "due_date": null,
      "status": "pending",
      "is_exception": false,
      "completed_at": null,
      "completed_by": null,
      "skip_reason": null,
      "note": null,
      "practice_minutes": null,
      "can_complete": true,
      "can_acknowledge": false
    }
  ],
  "next_cursor": "eyJzIjoiMjAyNi0xMi0xM1QxNTowMDowMC4wMDBaIn0",
  "has_more": true
}
```
`POST /v1/occurrences/{occurrence_id}/completions`
```json
{ "completed_at": null, "note": "Did scales and the minuet", "practice_minutes": 35 }
```
`completed_at` null means now; a past value (back-dating up to 7 days) is allowed. `201 Created` returns the updated occurrence.

`POST /v1/occurrences/{occurrence_id}/skips` → `{ "reason": "Away at grandma's" }` (tasks only)

`POST /v1/occurrences/{occurrence_id}/acknowledgements` → `{}` → `201` with the reminder occurrence, status `acknowledged` (reminders only)

`POST /v1/occurrences/{occurrence_id}/cancellations` → `{ "reason": "Teacher away" }` → `201`; the event occurrence becomes `cancelled` and its reminders stop (events only; members only for events they created)

`PATCH /v1/occurrences/{occurrence_id}` (If-Match) → `{ "scheduled_at": "2026-12-13T15:30:00.000Z", "note": null }`

#### Practice sessions
`POST /v1/practice-sessions`
```json
{ "member_id": "0193b8e0-2222-7aaa-8bbb-000000000002", "instrument": "violin", "started_at": "2026-12-12T22:00:00.000Z", "duration_minutes": 20, "notes": "Extra practice before the recital" }
```

#### Notification preferences and push
`PUT /v1/me/notification-preferences`
```json
{
  "channels_by_type": { "task": ["ntfy"], "event": ["telegram", "email"], "reminder": ["ntfy"] },
  "quiet_start": "21:30",
  "quiet_end": "07:00"
}
```
`POST /v1/me/ntfy-subscriptions` with `{ "platform": "ntfy_app", "endpoint": null }` → `201`
```json
{ "id": "0193b8e7-…", "platform": "ntfy_app", "topic": "hvh-3f9c1a7e5b2d4c6e8a0b1c2d3e4f5a6b", "subscribe_url": "https://192.168.1.20/ntfy/hvh-3f9c…", "endpoint": null, "created_at": "2026-12-12T19:20:00.000Z" }
```
The APK sends `{ "platform": "unifiedpush", "endpoint": "https://192.168.1.20/ntfy/up…" }` after registering with the ntfy distributor.

`POST /v1/me/telegram-links` → `201`
```json
{ "link_url": "https://t.me/HaverhillFamilyBot?start=k7Q2…", "expires_at": "2026-12-12T19:35:00.000Z", "linked": false }
```
The user taps the link and presses Start in Telegram; the worker links the chat, and `GET /v1/me` then shows `"telegram_linked": true`.

`POST /v1/me/push-subscriptions` (browser push)
```json
{ "platform": "web", "endpoint": "https://fcm.googleapis.com/fcm/send/…", "keys": { "p256dh": "BOr…", "auth": "k9…" } }
```

#### Quick add (kids)
The `QuickAdd` screen asks for kind (task, event or reminder), title, time and a repeat preset, then calls `POST /v1/items`; kids can open the item in the full `ItemEditor` to change anything. A quick task:
```json
{
  "type": "task",
  "title": "Study for the science test",
  "start_at": "2026-12-14T00:00:00.000Z",
  "duration_minutes": 30,
  "rrule": "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH",
  "rrule_until": "2026-12-18",
  "assignee_member_ids": ["0193b8e0-2222-7aaa-8bbb-000000000003"]
}
```
It gets a linked calendar event, a reminder at its start on the kid's default channel, and `counts_for_rewards: true`. Presets: once, every N minutes, every N hours, every day, school days (`FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR`), every week, every month.

#### Points
`GET /v1/points/balances`
```json
{
  "data": [
    { "member_id": "0193b8e0-2222-7aaa-8bbb-000000000002", "display_name": "Maya", "balance": 145, "week_start": "2026-12-07", "earned_this_week": 40, "lost_this_week": -5 }
  ]
}
```
`GET /v1/points/ledger-entries?member_id=…&from=2026-12-01&to=2026-12-31` → paginated
```json
{
  "data": [
    { "id": "0193b8f0-…", "member_id": "0193b8e0-2222-7aaa-8bbb-000000000002", "kind": "missed_penalty", "points": -5, "period_start": "2026-11-30", "period_end": "2026-12-06", "occurrence_ids": ["0193b8e6-…"], "note": "Missed: Unload dishwasher (Sat)", "created_by": null, "created_at": "2026-12-07T06:20:00.000Z" },
    { "id": "0193b8f1-…", "member_id": "0193b8e0-2222-7aaa-8bbb-000000000002", "kind": "daily_reward", "points": 10, "period_start": "2026-12-06", "period_end": "2026-12-06", "occurrence_ids": [], "note": null, "created_by": null, "created_at": "2026-12-07T06:15:00.000Z" }
  ],
  "next_cursor": null,
  "has_more": false
}
```
`POST /v1/points/ledger-entries` (guardian)
```json
{ "member_id": "0193b8e0-2222-7aaa-8bbb-000000000002", "kind": "redemption", "points": -100, "note": "Movie night pick" }
```
`kind` is `adjustment` (any sign) or `redemption` (negative); automatic kinds are refused with 422.

`PATCH /v1/reward-settings` → `{ "daily_reward_points": 10, "weekly_reward_points": 20, "missed_penalty_points": 5 }`

#### Reports
`GET /v1/reports/completion?from=2026-11-01&to=2026-11-30&interval=week&group_by=member`
```json
{
  "from": "2026-11-01",
  "to": "2026-11-30",
  "interval": "week",
  "group_by": "member",
  "item_type": "task",
  "timezone": "America/Edmonton",
  "series": [
    {
      "group": { "member_id": "0193b8e0-2222-7aaa-8bbb-000000000002", "label": "Maya" },
      "buckets": [
        { "start": "2026-10-26", "due": 14, "done": 12, "done_on_time": 10, "skipped": 1, "missed": 1, "completion_rate": 0.857, "on_time_rate": 0.714 }
      ]
    }
  ]
}
```
Buckets are household-local calendar periods (weeks start Monday), so their keys are dates.

`GET /v1/reports/practice?from=…&to=…&interval=day&member_id=…&instrument=violin` → series with `{ "start", "minutes", "target_minutes", "sessions" }`.

`GET /v1/reports/streaks?member_id=…` → `{ "data": [{ "member_id", "item_id", "item_title", "current_streak", "best_streak", "last_completed_at" }] }`

`GET /v1/reports/summary?date=2026-12-12` → `{ "date", "members": [{ "member_id", "display_name", "due_today", "done_today", "missed_today", "practice_minutes_today", "best_current_streak" }] }`

`GET /v1/reports/exports?report=completion&from=…&to=…&interval=week&group_by=member` → `text/csv`, `Content-Disposition: attachment; filename="completion_20261212191500000.csv"`.

#### Admin
`PATCH /v1/admin/users/{user_id}` → `{ "role": "guardian", "status": "disabled", "reset_mfa": false }`

`GET /v1/admin/settings`
```json
{
  "household_name": "Haverhill",
  "household_timezone": "America/Edmonton",
  "trusted_device_days": 30,
  "sms_provider": "none",
  "default_channels": ["ntfy"],
  "backup_time": "03:00",
  "email": { "configured": true, "from_address": "family@example.com" },
  "sms": { "configured": false, "provider": "none", "from_number_hint": null },
  "telegram": { "configured": true, "bot_username": "HaverhillFamilyBot" },
  "ntfy": { "configured": true },
  "push": { "configured": true },
  "allowed_networks": ["192.168.1.0/24", "100.64.0.0/10"]
}
```
Secrets (SMTP password, Twilio token, SMS gateway token, Telegram bot token, ntfy admin token, VAPID private key) come only from `.env` and are never returned; `allowed_networks` is read-only here (set in `.env`).

`POST /v1/admin/test-messages` → `{ "channel": "sms", "destination": "+16135550142" }` (channel one of `ntfy`, `telegram`, `email`, `sms`, `push`; for ntfy, Telegram and push the destination is a user ID) → `{ "delivered": true, "provider_ref": "SM…", "error": null }`

`GET /v1/admin/audit-events?action=auth.sign_in_failed&actor_user_id=…` → `{ "data": [{ "id", "actor_user_id", "action", "target_type", "target_id", "ip", "metadata", "created_at" }], "next_cursor", "has_more" }`

`GET /v1/health` → `{ "status": "ok", "database": "ok", "worker": "ok", "version": "0.1.0", "checked_at": "2026-12-12T19:15:00.000Z" }` (503 with `"status": "degraded"` when a check fails).

### Background jobs (Huey)
| Job | Schedule | Does |
|---|---|---|
| `extend_occurrences` | daily 00:15 household time, and on item change | Keeps 60 days of occurrences materialized |
| `queue_reminders` | every minute | Creates `notifications` rows for reminder occurrences due in the next 2 minutes (standalone, or linked at their offset), honouring quiet hours |
| `send_notification` | on demand | Sends one delivery via the channel's client; retries 3× with backoff |
| `mark_missed` | every 5 minutes | Pending task occurrences past `scheduled_at + grace_minutes` → `missed`; unacknowledged reminders past their last repeat → `expired` |
| `backup_database` | daily at `backup_time` and on request | SQLite online backup to `backups/`; prune > 30 days |
| `telegram_poll` | continuous (long polling) | Receives Start (linking) and Done/Snooze button presses |
| `evaluate_daily_rewards` | daily 00:15 household time | Daily reward for each member who finished every counting occurrence due the previous day, on that day |
| `evaluate_weekly_rewards` | Mondays 00:20 household time | Weekly reward if every counting occurrence of the past week is done; missed penalty per occurrence still missed or pending |
| `worker_heartbeat` | every minute | Writes heartbeat read by `/v1/health` |

### Screens
- **Everyone:** `SignIn`, `AcceptInvitation`, `PasswordReset`, `Today` (default; one-tap complete), `Calendar` (week/month), `PracticeLog`, `Points` (balance and history), `Dashboard`, `Reports` (own and watched data), `MyAccount`, `NotificationSettings`.
- **Kids and other members:** a big "+ Add" button on `Today` opens `QuickAdd` (task, event or reminder; title, time, repeat preset; done). Their own items open in the full `ItemEditor`, where they can configure everything (recurrence, linked reminders and channels, notes, duration). They can edit or delete only items they created.
- **Parent console** (guardians and admins, one place to manage the family):
  - `ConsoleSchedules`: every member's items, including the tasks and reminders kids created themselves, using the full `ItemEditor` (kind, recurrence builder, assignment mode, linked reminders, counts-for-rewards).
  - `ConsoleMembers`: profiles, watchers, linked accounts.
  - `ConsoleRewards`: balances, ledger, adjustments, redemptions, point values.
  - `ConsoleReports`: all members' trends and exports.
  - `ConsoleSystem` (admins only): `AdminUsers`, `AdminInvitations`, `AdminSettings`, `AdminAudit`, `AdminDeliveries`, `AdminBackups`.

### Environment (`.env.example`, names only)
`DJANGO_SECRET_KEY`, `ALLOWED_HOSTS`, `ALLOWED_NETWORKS`, `DATABASE_PATH`, `BACKUP_DIR`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_FROM`, `SMS_PROVIDER`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`, `SMS_GATEWAY_URL`, `SMS_GATEWAY_TOKEN`, `TELEGRAM_BOT_TOKEN`, `NTFY_BASE_URL`, `NTFY_ADMIN_TOKEN`, `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`, `PUBLIC_BASE_URL`.

## Risks, Open Questions, Alternatives Considered
Decisions (Anjana, 2026-12-12):
1. **Network:** the server is reached at its internal 192.168.x.x address. Using the app away from home means configuring the device for the tailnet; the app itself is tailnet-agnostic.
2. **Notifications:** offer ntfy, Telegram, email and SMS, plus browser push where it works. Phones run GrapheneOS without Google services, so ntfy and Telegram are the main phone channels.
3. **Time zones:** UTC in the backend; each user picks a display time zone, defaulting to Alberta time (`America/Edmonton`, UTC-06:00 year-round).
4. **SMS:** start with no SMS (`sms_provider: none`); sign-in codes and invitations go by email, reminders by ntfy, Telegram or email. Twilio or an Android gateway can be switched on later.
5. **HTTPS:** no domain yet, so use Caddy's internal CA now, with the root certificate installed on each device; move to a domain with Let's Encrypt if one is bought.
6. **Sign-in:** a code at every sign-in, with a "trust this device" toggle that skips the code for up to 30 days; everyone signs in fully at least every 30 days.
7. **Kids and parents:** kids and other non-admin users sign in themselves and add and configure their own tasks and reminders (very easily, through quick add); parents use the parent console to create and change schedules, tasks and reminders for everyone, including the ones kids made.
8. **Rewards** are in the first release: a larger daily reward for finishing every task due that day, a smaller weekly reward for finishing every task due that week, and a penalty per task still missed at the end of the week.
9. **Item model:** tasks (create a linked calendar event and reminder, count toward rewards, including kids' own tasks for both rewards and missed penalties), calendar events (optional reminders), and standalone reminders; all one-off or recurring by minute, hour, day, week or month.

Open points on rewards (defaults assumed, easy to change in settings):
- Point values: +10 per perfect day, +20 per complete week, -5 per missed task at week's end.
- Only tasks count, including tasks kids create for themselves; their missed tasks are penalized too. Events and reminders never count. A guardian can switch a task's "counts for rewards" off; members cannot.
- A skip by a parent is excused; a skip by a kid counts as not done.
- Redemption is a parent recording "spent 100 points on movie night"; there is no reward shop in this release.

Risks:
- SQLite write contention between web and worker: mitigated with WAL, short transactions and a single worker process.
- Telegram, Twilio and email need outbound internet; if the internet is down, ntfy still works on the LAN.
- Missed reminders if the worker stops: heartbeat in `/v1/health` and in the admin console.
- Email deliverability from a home IP: use an authenticated SMTP relay (e.g. the family email provider) rather than direct sending.

Alternatives considered: FastAPI (lighter, but sessions, migrations and admin tooling would be hand-built); Flask (same); Celery + Redis (extra service for little gain at family scale); a native Kotlin Android app (more work, two UIs).

## Test Plan
<!-- Every acceptance criterion maps to at least one black-box test, written (pending) in this spec's PR. -->
Acceptance tests use pytest + `httpx` against `ACCEPTANCE_BASE_URL` for the API, and Playwright for screens. Email, SMS, Telegram and push are captured by test doubles on staging (Mailpit for SMTP, fake SMS and Telegram Bot API endpoints, a push sink); staging runs its own ntfy server. Never real providers.

| Requirement | Acceptance tests (pending until built) | Unit tests (tests/unit/…, added during build) |
|---|---|---|
| REQ-001 | `tests/acceptance/accounts/test_bootstrap_admin.py::test_req001_c1_operator_runs_create_admin_email_mobile`<br>`tests/acceptance/accounts/test_bootstrap_admin.py::test_req001_c2_create_admin_runs_administrator_already_exists`<br>`tests/acceptance/accounts/test_bootstrap_admin.py::test_req001_c3_anyone_requests_account_creation_endpoint_without` | |
| REQ-002 | `tests/acceptance/accounts/test_invitations.py::test_req002_c1_administrator_creates_invitation_email_address`<br>`tests/acceptance/accounts/test_invitations.py::test_req002_c2_administrator_creates_invitation_mobile_number`<br>`tests/acceptance/accounts/test_invitations.py::test_req002_c3_administrator_revokes_re_sends_invitation`<br>`tests/acceptance/accounts/test_invitations.py::test_req002_c4_non_administrator_creates_invitation` | |
| REQ-003 | `tests/acceptance/accounts/test_accept_invitation.py::test_req003_c1_invitee_opens_valid_invitation_link`<br>`tests/acceptance/accounts/test_accept_invitation.py::test_req003_c2_invitee_submits_password_least_12_characters`<br>`tests/acceptance/accounts/test_accept_invitation.py::test_req003_c3_invitee_enters_correct_code`<br>`tests/acceptance/accounts/test_accept_invitation.py::test_req003_c4_expired_revoked_used_invitation_link_opened` | |
| REQ-004 | `tests/acceptance/accounts/test_sign_in.py::test_req004_c1_submits_correct_identifier_password`<br>`tests/acceptance/accounts/test_sign_in.py::test_req004_c2_submits_correct_code_before_expires`<br>`tests/acceptance/accounts/test_sign_in.py::test_req004_c3_wrong_identifier_password_submitted`<br>`tests/acceptance/accounts/test_sign_in.py::test_req004_c4_code_wrong_5_times`<br>`tests/acceptance/accounts/test_sign_in.py::test_req004_c5_turns_trust_device_sign`<br>`tests/acceptance/accounts/test_sign_in.py::test_req004_c6_30_days_passed_since_last_entered` | |
| REQ-005 | `tests/acceptance/accounts/test_sessions.py::test_req005_c1_session_idle_14_days_30_days`<br>`tests/acceptance/accounts/test_sessions.py::test_req005_c2_signs_out`<br>`tests/acceptance/accounts/test_sessions.py::test_req005_c3_request_without_valid_session_reaches_protected` | |
| REQ-006 | `tests/acceptance/accounts/test_password_reset.py::test_req006_c1_reset_requested_identifier`<br>`tests/acceptance/accounts/test_password_reset.py::test_req006_c2_correct_code_valid_new_password_submitted` | |
| REQ-007 | `tests/acceptance/accounts/test_authorization.py::test_req007_c1_requests_object_outside_role_s_access`<br>`tests/acceptance/accounts/test_authorization.py::test_req007_c2_member_requests_occurrences`<br>`tests/acceptance/accounts/test_authorization.py::test_req007_c3_non_admin_requests_v1_admin_endpoint` | |
| REQ-008 | `tests/acceptance/accounts/test_network_allowlist.py::test_req008_c1_request_arrives_address_outside_allowed_networks`<br>`tests/acceptance/accounts/test_network_allowlist.py::test_req008_c2_server_starts_without_allowed_networks_set` | |
| REQ-009 | `tests/acceptance/accounts/test_auth_throttle.py::test_req009_c1_identifier_address_exceeds_10_failed_sign`<br>`tests/acceptance/accounts/test_auth_throttle.py::test_req009_c2_more_5_codes_requested_one_hour` | |
| REQ-010 | `tests/acceptance/accounts/test_my_account.py::test_req010_c1_changes_email_mobile_number`<br>`tests/acceptance/accounts/test_my_account.py::test_req010_c2_changes_password`<br>`tests/acceptance/accounts/test_my_account.py::test_req010_c3_sets_preferred_time_zone_iana_name`<br>`tests/acceptance/accounts/test_my_account.py::test_req010_c4_not_chosen_time_zone` | |
| REQ-011 | `tests/acceptance/members/test_members.py::test_req011_c1_guardian_creates_member_display_name_colour`<br>`tests/acceptance/members/test_members.py::test_req011_c2_member_history_deleted`<br>`tests/acceptance/members/test_members.py::test_req011_c3_member_no_linked_account` | |
| REQ-012 | `tests/acceptance/scheduling/test_items.py::test_req012_c1_creates_item`<br>`tests/acceptance/scheduling/test_items.py::test_req012_c2_member_creates_item_kind_assigned_only`<br>`tests/acceptance/scheduling/test_items.py::test_req012_c3_member_edits_deletes_item`<br>`tests/acceptance/scheduling/test_items.py::test_req012_c4_item_updated_stale_if_match_etag`<br>`tests/acceptance/scheduling/test_items.py::test_req012_c5_item_deleted` | |
| REQ-013 | `tests/acceptance/scheduling/test_recurrence.py::test_req013_c1_item_saved_without_recurrence`<br>`tests/acceptance/scheduling/test_recurrence.py::test_req013_c2_item_recurrence_frequency_minutely_hourly_daily`<br>`tests/acceptance/scheduling/test_recurrence.py::test_req013_c3_minutely_recurrence_interval_under_5_minutes`<br>`tests/acceptance/scheduling/test_recurrence.py::test_req013_c4_recurring_item_s_rule_start_changes`<br>`tests/acceptance/scheduling/test_recurrence.py::test_req013_c5_household_time_zone_observes_daylight_saving` | |
| REQ-014 | `tests/acceptance/scheduling/test_assignment_modes.py::test_req014_c1_task_uses_rotate`<br>`tests/acceptance/scheduling/test_assignment_modes.py::test_req014_c2_task_uses_one_assignee_completes` | |
| REQ-015 | `tests/acceptance/scheduling/test_agenda.py::test_req015_c1_requests_occurrences_range`<br>`tests/acceptance/scheduling/test_agenda.py::test_req015_c2_task_occurrence_still_pending_after_due` | |
| REQ-016 | `tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c1_allowed_completes_task_occurrence`<br>`tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c2_skips_task_occurrence_reason`<br>`tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c3_completion_undone_within_24_hours`<br>`tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c4_single_occurrence_rescheduled`<br>`tests/acceptance/scheduling/test_complete_occurrence.py::test_req016_c5_someone_tries_complete_event_reminder_occurrence` | |
| REQ-017 | `tests/acceptance/scheduling/test_practice.py::test_req017_c1_practice_task_occurrence_completed_practice_minutes`<br>`tests/acceptance/scheduling/test_practice.py::test_req017_c2_logs_unscheduled_practice_session` | |
| REQ-018 | `tests/acceptance/notifications/test_reminders.py::test_req018_c1_reminder_s_send_time_arrives_still`<br>`tests/acceptance/notifications/test_reminders.py::test_req018_c2_reminder_repeat_every_minutes`<br>`tests/acceptance/notifications/test_reminders.py::test_req018_c3_delivery_fails` | |
| REQ-019 | `tests/acceptance/notifications/test_preferences.py::test_req019_c1_reminder_falls_within_recipient_s_quiet`<br>`tests/acceptance/notifications/test_preferences.py::test_req019_c2_turns_channel_off` | |
| REQ-020 | `tests/acceptance/notifications/test_push_subscriptions.py::test_req020_c1_client_registers_push_subscription`<br>`tests/acceptance/notifications/test_push_subscriptions.py::test_req020_c2_push_service_reports_subscription_gone_404` | |
| REQ-021 | `tests/acceptance/reports/test_completion_report.py::test_req021_c1_requests_completion_report_range_interval`<br>`tests/acceptance/reports/test_completion_report.py::test_req021_c2_member_requests_report` | |
| REQ-022 | `tests/acceptance/reports/test_practice_report.py::test_req022_c1_practice_report_requested` | |
| REQ-023 | `tests/acceptance/reports/test_summary.py::test_req023_c1_summary_requested` | |
| REQ-024 | `tests/acceptance/reports/test_csv_export.py::test_req024_c1_report_requested_format_csv` | |
| REQ-025 | `tests/acceptance/admin/test_manage_users.py::test_req025_c1_administrator_disables`<br>`tests/acceptance/admin/test_manage_users.py::test_req025_c2_administrator_would_remove_last_active_administrator` | |
| REQ-026 | `tests/acceptance/admin/test_settings.py::test_req026_c1_administrator_changes_household_time_zone`<br>`tests/acceptance/admin/test_settings.py::test_req026_c2_administrator_sends_test_message` | |
| REQ-027 | `tests/acceptance/admin/test_audit_log.py::test_req027_c1_sign_failed_sign_invitation_role_change`<br>`tests/acceptance/admin/test_audit_log.py::test_req027_c2_administrator_lists_audit_events` | |
| REQ-028 | `tests/acceptance/admin/test_backups.py::test_req028_c1_nightly_backup_time_arrives`<br>`tests/acceptance/admin/test_backups.py::test_req028_c2_administrator_requests_backup` | |
| REQ-029 | `tests/acceptance/admin/test_health.py::test_req029_c1_administrator_lists_notifications_status_failed`<br>`tests/acceptance/admin/test_health.py::test_req029_c2_get_v1_health_called` | |
| REQ-030 | `tests/acceptance/clients/test_web_app.py::test_req030_c1_app_opened_widths_360_px_1920`<br>`tests/acceptance/clients/test_web_app.py::test_req030_c2_supported_browser_visits_over_https` | |
| REQ-031 | `tests/acceptance/clients/test_android_app.py::test_req031_c1_apk_installed_phone_unifiedpush_distributor_ntfy`<br>`tests/acceptance/clients/test_android_app.py::test_req031_c2_phone_not_home_network_tailnet` | |
| REQ-032 | `tests/integration/deploy/test_lxc_services.py::test_req032_c1_container_boots`<br>`tests/integration/deploy/test_lxc_services.py::test_req032_c2_device_home_network_tailnet_opens_app` | |
| REQ-033 | `tests/acceptance/notifications/test_ntfy.py::test_req033_c1_enables_ntfy`<br>`tests/acceptance/notifications/test_ntfy.py::test_req033_c2_reminder_due_ntfy_enabled` | |
| REQ-034 | `tests/acceptance/notifications/test_telegram.py::test_req034_c1_starts_linking`<br>`tests/acceptance/notifications/test_telegram.py::test_req034_c2_reminder_due_linked_telegram_enabled`<br>`tests/acceptance/notifications/test_telegram.py::test_req034_c3_presses_done` | |
| REQ-035 | `tests/acceptance/notifications/test_sms_provider.py::test_req035_c1_sms_provider_none`<br>`tests/acceptance/notifications/test_sms_provider.py::test_req035_c2_provider_changed` | |
| REQ-036 | `tests/acceptance/scheduling/test_quick_add.py::test_req036_c1_member_opens_quick_add`<br>`tests/acceptance/scheduling/test_quick_add.py::test_req036_c2_member_saves_quick_task`<br>`tests/acceptance/scheduling/test_quick_add.py::test_req036_c3_member_opens_one_own_items`<br>`tests/acceptance/scheduling/test_quick_add.py::test_req036_c4_guardian_changes_deletes_item_kid_created` | |
| REQ-037 | `tests/acceptance/scheduling/test_parent_console.py::test_req037_c1_guardian_opens_console`<br>`tests/acceptance/scheduling/test_parent_console.py::test_req037_c2_admin_opens_console`<br>`tests/acceptance/scheduling/test_parent_console.py::test_req037_c3_member_opens_console_address` | |
| REQ-038 | `tests/acceptance/rewards/test_reward_points.py::test_req038_c1_household_local_day_ends_every_counting`<br>`tests/acceptance/rewards/test_reward_points.py::test_req038_c2_household_local_week_monday_sunday_ends`<br>`tests/acceptance/rewards/test_reward_points.py::test_req038_c3_week_ends`<br>`tests/acceptance/rewards/test_reward_points.py::test_req038_c4_member_had_no_counting_task_occurrences`<br>`tests/acceptance/rewards/test_reward_points.py::test_req038_c5_guardian_skips_task_occurrence`<br>`tests/acceptance/rewards/test_reward_points.py::test_req038_c6_period_been_evaluated` | |
| REQ-039 | `tests/acceptance/rewards/test_points_ledger.py::test_req039_c1_requests_balances`<br>`tests/acceptance/rewards/test_points_ledger.py::test_req039_c2_guardian_adds_adjustment_redemption_note`<br>`tests/acceptance/rewards/test_points_ledger.py::test_req039_c3_member_tries_add_ledger_entry`<br>`tests/acceptance/rewards/test_points_ledger.py::test_req039_c4_member_earns_loses_points` | |
| REQ-040 | `tests/acceptance/scheduling/test_tasks.py::test_req040_c1_task_created`<br>`tests/acceptance/scheduling/test_tasks.py::test_req040_c2_task_s_schedule_changes`<br>`tests/acceptance/scheduling/test_tasks.py::test_req040_c3_task_occurrence_completed_skipped`<br>`tests/acceptance/scheduling/test_tasks.py::test_req040_c4_including_member_own_task_creates_task`<br>`tests/acceptance/scheduling/test_tasks.py::test_req040_c5_edits_linked_event_s_time_directly` | |
| REQ-041 | `tests/acceptance/scheduling/test_events.py::test_req041_c1_event_created_reminders`<br>`tests/acceptance/scheduling/test_events.py::test_req041_c2_event_occurrence_cancelled`<br>`tests/acceptance/scheduling/test_events.py::test_req041_c3_events_reported` | |
| REQ-042 | `tests/acceptance/scheduling/test_reminders_standalone.py::test_req042_c1_standalone_reminder_s_time_arrives`<br>`tests/acceptance/scheduling/test_reminders_standalone.py::test_req042_c2_member_acknowledges`<br>`tests/acceptance/scheduling/test_reminders_standalone.py::test_req042_c3_reminder_occurrence_never_acknowledged` | |

## Regression Impact
None: first spec; no existing requirements or tests.

Tier 2 review: no existing requirements to compare.

Post-implementation check: to be filled in after each phase.

## Rollout / Migration
- New installation; no data migration.
- `deploy/lxc/setup.sh` creates the container user, installs Python, the app, Caddy and ntfy, writes systemd units, and sets up Caddy's internal CA, exporting its root certificate for installation on family devices.
- On the home server, Tailscale advertises the home subnet route so tailnet devices can reach 192.168.x.x when away.
- First run: `uv run manage.py migrate`, then `uv run manage.py create-admin --email …`.
- Released phase by phase per the implementation plan; each phase deploys to a staging LXC before the home production container.
