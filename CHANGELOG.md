# Changelog

Newest first. ISO 8601 UTC. Each phase adds an entry naming its phase ID.

## Unreleased

### SPEC-001-PHASE-10: rewards and points
- Kids earn points for days (+10) and weeks (+20) with every task done, and lose 5 for each task still missed when the week ends; a parent's skip is excused, a kid's is not.
- A Points screen shows balances and history; the console's Rewards page adds bonuses, penalties and redemptions, and sets the point values.
- Members are told (on their task channels, after quiet hours) whenever their points change, and why.

### SPEC-001-PHASE-09: installable app and Android APK
- The web app installs as a PWA and keeps the last screens readable offline (changes need a connection).
- A sideloaded Android app (`scripts/android/build-apk.sh`) shows reminders as phone notifications through UnifiedPush with the ntfy app, with no Google services, and shows a "Not connected" screen away from home.

### SPEC-001-PHASE-08: system pages in the console
- Administrators manage users (roles, disabling, second-step resets, signing out everywhere), household settings and the SMS provider, send test messages, read the audit and delivery logs, and take and download backups (nightly, kept 30 days).
- 2026-12-13T05:53:59.267Z: SPEC-001-PHASE-07 (#9): completion, practice, streak and daily summary reports with CSV export; Dashboard and Reports screens.
- 2026-12-13T05:47:00.098Z: SPEC-001-PHASE-06 (#8): music practice (minutes from practice tasks, a practice log with a timer) and the family calendar by week or month.
- 2026-12-13T05:42:17.695Z: SPEC-001-PHASE-05 (#7): reminder notifications on ntfy, Telegram, email, SMS and browser push, with repeats, quiet hours, retries, watchers for members without accounts, the Notifications screen, a self-hosted ntfy server and a Telegram bot.
- 2026-12-13T05:27:37.000Z: SPEC-001-PHASE-04 (#6): repeating tasks, events and reminders in household time, chore rotation and shared chores, quick add for kids, editing your own items, and a message to a kid when a parent changes their item.
- 2026-12-13T05:17:31.000Z: SPEC-001-PHASE-03 (#5): family members, one-off tasks with linked calendar events and reminders, calendar events, standalone reminders, the agenda with missed and expired handling, complete/skip/undo/reschedule/acknowledge/cancel, and the parent console with Today.
- 2026-12-13T05:05:32.000Z: SPEC-001-PHASE-02 (#4): invite the family. Invitations by email or SMS with revoke and re-send, accepting them, password reset, role checks with a /v1/admin/ guard, My account (verified contact changes, time zone, password, trusted devices), and a staging SMS double.
- 2026-12-13T04:56:00.000Z: SPEC-001-PHASE-01 (#3): administrator signs in. `create-admin` with a single-use password-setup link, password plus emailed code sign-in with trusted devices, 14/30-day sessions, network allowlist, sign-in throttling, health check, web sign-in screens, LXC deployment (systemd, Caddy internal CA) and Colima staging scripts.
- 2026-12-12T20:05:00.000Z: Project skeleton, dev-standards install (local workflow), SPEC-001 drafted.
