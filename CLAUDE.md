# TN Police Hackathon 2026 – Track 3: Agentic AI Interactive Honeypot

Spec: docs/SPEC.md (sections a–n, C, D, E, F). Grep the section you need; never read the whole file.
Plan: docs/PLAN.md (phases + acceptance criteria). Progress: docs/PROGRESS.md.

## Stack (fixed)
- Backend: FastAPI, Python 3.11, uv for deps, SQLAlchemy 2 + Alembic, PostgreSQL 16 (docker-compose).
- Agents: Strands Agents SDK with BedrockModel. LLM = Amazon Nova Pro via Bedrock, using the local AWS profile.
  Model ID from env BEDROCK_MODEL_ID, region from AWS_REGION. Never hardcode either.
- Frontend: React + Vite + TypeScript + Tailwind. Plain fetch, no heavy state libs.
- Browser agent: Playwright (Chromium). Reports: WeasyPrint (PDF), openpyxl (XLSX).
- Dev runs locally. Bedrock is the only cloud call until Phase 8.

## Architecture rules (non-negotiable)
1. Every platform is a Connector implementing one interface: connect, receive, send, history, status, report_error (spec n). Agent code never imports platform SDKs.
2. Original messages are immutable and stored separately from AI summaries and annotations (spec l, D8).
3. Every extracted indicator stores source message_id + evidence_type: observed | unverified_claim | ai_inference (spec f).
4. Correlation separates exact matches from weak similarity and never asserts "same person" (spec g).
5. audit_log is append-only (Postgres trigger blocks UPDATE/DELETE). Log every AI action and investigator action (spec j8).
6. Scope guard: the AI acts only within the approved engagement scope. Anything outside it pauses the conversation and needs investigator approval (spec j).
7. Never ask for OTPs or passwords, never pay, never send malicious content, never bypass CAPTCHAs, logins or rate limits. Stop and report instead (spec D5, D6).
8. A connector shows "Connected" only after a live check passes. Otherwise Restricted / Pending Approval / Error with the reason (D10).
9. Secrets only from env or .env (gitignored). Never log tokens or message bodies outside the DB.

## Working style (token budget matters)
- Terse output. No explanations unless asked. Never print whole files back.
- Read only the files you need. Prefer grep and targeted reads over exploring the tree.
- Small, focused diffs. Tests only for core logic (extraction, correlation, scope guard, hashing).
- Run tests and lint yourself; fix failures before reporting.
- Commit after each phase: `git commit -m "phase N: <title>"`.
