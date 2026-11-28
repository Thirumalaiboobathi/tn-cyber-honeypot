# Progress

## Phase 1 – Foundation: DONE (Telegram live check pending human)
Run: `make dev` (docker postgres :5433, migrations, API :8000, web :5173). Tests: `make test`.
Login: seeded users from .env (SEED_*). Set TELEGRAM_BOT_TOKEN in .env to go live.

Checked: auth+roles, case/engagement/approve flow, audit rows, audit_log UPDATE/DELETE/TRUNCATE blocked (test),
messages immutable (test), /llm/ping returns Nova Pro output, frontend builds.

### Manual test (needs human + bot token)
1. Create bot via @BotFather, put token in .env as TELEGRAM_BOT_TOKEN, restart API. Connectors page -> Connected (@botname).
2. Create case, engagement with target = tester's Telegram @username (or numeric id), Approve.
3. Tester messages the bot -> message appears in Conversations (3s refresh).

## Decisions
- Postgres host port 5433 (5432 often taken). Tests run against the dev DB.
- Inbound Telegram messages are accepted only if sender username/id matches an approved/active/paused engagement target; others are dropped (audit: inbound_unmatched, no body).
- Message rows: DB trigger allows only delivery_status updates.
- Bedrock: profile `default`, ap-south-1, `apac.amazon.nova-pro-v1:0`.
- Connector rows are created by the poller at startup, one per platform.
- Audit never stores message bodies (length only).
