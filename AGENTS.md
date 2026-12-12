# Agent instructions: haverhill-manager

Family task scheduler and reminders (tasks, calendar events, reminders, rewards) for the home server. See `README.md` and `docs/`.

## Standards
- Follows dev-standards (https://github.com/queenanjana/dev-standards), **local workflow** (`.dev-standards.yml`): phases are developed on the user's computer in worktrees at `../haverhill-manager-pNN`; the pre-push hook runs lint and unit tests.
- Read every file in `docs/` before deciding to start or continue work. Requirements: `docs/REQUIREMENTS.md`; specs: `docs/specs/`; plans: `docs/plans/`.

## Project overrides of dev-standards
- **Time display:** the backend stores, processes, logs and exchanges every timestamp in UTC (ISO 8601 with ms, `Z`). The UI shows times in each user's chosen IANA time zone (`users.timezone`), falling back to the household zone (default `America/Edmonton`, UTC-06:00 year-round). All UI formatting goes through `frontend/src/utils/datetime.ts`. This overrides the core rule that UI display is UTC; nothing else about dates changes.
