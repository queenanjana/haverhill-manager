# haverhill-manager

Family task scheduler and reminders: events, chores, habit reminders and music practice, with reports and an admin console. Runs on the home server (LXC, SQLite) and is reachable at home or over the tailnet.

Status: in development (SPEC-001, phase by phase). Phase 01: the administrator signs in over HTTPS with a password
and an emailed code.

- Deployment, certificates and tailnet access: [deploy/README.md](deploy/README.md)
- Local development: `uv sync`, `npm install`, then `npm run build`; run the API with
  `ALLOWED_NETWORKS=127.0.0.0/8 DJANGO_SECRET_KEY=dev COOKIE_SECURE=0 uv run backend/manage.py runserver` and the
  web app with `npm --workspace frontend run dev`.
- Tests: `scripts/test/lint.sh`, `scripts/test/unit.sh`; staging with `scripts/test/staging-up.sh`, then
  `scripts/test/integration.sh` and `scripts/test/acceptance.sh`.

- Requirements: [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md)
- Spec (design, endpoints, payloads): [docs/specs/SPEC-001-family-task-scheduler.md](docs/specs/SPEC-001-family-task-scheduler.md)
- Implementation plan: [docs/plans/SPEC-001-plan.md](docs/plans/SPEC-001-plan.md)

Follows [dev-standards](https://github.com/queenanjana/dev-standards) (local workflow: phases developed on the Mac in git worktrees).
