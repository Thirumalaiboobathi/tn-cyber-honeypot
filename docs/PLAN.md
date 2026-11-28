# Build plan – Agentic AI Honeypot

Work phases in order. A phase is done only when every acceptance item passes.
After each phase: update docs/PROGRESS.md (≤10 lines: done, how to run, open issues), commit, then stop.

---

## Phase 1 – Foundation
Spec: (c) (i) (j) (l) (n)
- Monorepo: /backend, /frontend, docker-compose.yml (postgres), Makefile (`make dev`, `make test`, `make migrate`), .env.example.
- Tables: users, cases, engagements (case_id, connector_id, target_identifier, objective, scope_json, status: draft|approved|active|paused|completed|failed), connectors (platform, account_label, status, status_reason, last_checked_at), conversations (engagement_id, platform, external_chat_id, status), messages (immutable: conversation_id, direction in|out, author: suspect|ai|investigator, platform_message_id, text, attachments_json, sent_at, received_at, delivery_status), audit_log (append-only trigger).
- Auth: JWT, roles investigator/admin, enforced per route. Seed admin + investigator from env.
- Connector base class (spec n) + registry. TelegramConnector using long polling (getUpdates) in a background task. Live status check via getMe.
- backend/app/llm.py: Strands BedrockModel factory from env, plus GET /llm/ping.
- Frontend: login, case list/create (fields from spec c), engagement form (target, objective, scope checkboxes), connectors page with status, conversation view (read-only).
- Audit: login, case create, engagement approve, message in/out.
Acceptance: `make dev` starts everything; Telegram message to the bot appears in the conversation view; /llm/ping returns Nova Pro output; an UPDATE on audit_log fails.

## Phase 2 – Conversation agent + investigator controls
Spec: (d) (j), demo E2 + E5
- Conversation Management Agent (Strands): input = conversation history + engagement objective + scope + indicators already found. Output = JSON {reply, next_goal, needs_investigator: bool, reason}.
- Persona config per engagement (name, age, backstory, language: English/Tamil/Tanglish).
- No fixed question list. The agent picks follow-ups based on what is still missing for the objective and on new or contradictory info.
- Scope guard (code, not just prompt): block and pause if the suspect asks for documents, video calls, OTPs or payments, or if a reply would contact new accounts. Log the reason.
- Before the first message on an engagement, require status=approved. Outbound first message only if the platform allows it.
- Controls (API + UI): pause, resume, takeover (investigator types the reply and AI stays silent), stop, edit scope (fresh approval needed).
- Rate limit: human-like reply delay (configurable), max messages per hour.
Acceptance: with a teammate as suspect on Telegram, the AI holds a 10+ turn conversation, reacts to an unexpected new detail with a relevant follow-up, auto-pauses on "send Aadhaar photo", and takeover works.

## Phase 3 – Extraction, correlation, modus operandi
Spec: (f) (g) (h), demo E3 + E4
- Information Extraction Agent: runs on every incoming message. Regex first (phone, email, UPI `[\w.-]+@[a-z]+`, URLs/domains, crypto wallets BTC/ETH/TRON, IFSC, account numbers, Telegram @handles, wa.me links), then Nova Pro for names, aliases, claimed location, orgs, schemes. Store in indicators (type, value, normalized_value, evidence_type, source_message_id, confidence, verification: pending|accepted|rejected).
- Normalize values (E.164 phones, lowercase UPI, registered domain via tldextract).
- Intelligence Correlation Agent: exact matches on normalized_value across conversations, platforms and cases → correlations (kind: exact|weak, basis, status pending|approved|rejected). Weak = similar narrative (embedding via Bedrock Titan Embed or Nova; cosine threshold in config) or shared domain. Never auto-merge accounts.
- Contradiction detection: same account gives conflicting claims → flag with both source messages.
- Modus operandi classifier: categories from spec (h), with supporting message ids.
- UI: indicator panel (correct/accept/reject), correlations panel (approve/reject).
Acceptance: the same UPI ID sent in two separate test conversations shows up as an exact correlation; every indicator opens its source message.

## Phase 4 – WhatsApp connector (second live platform)
Spec: (a), demo E1
- WhatsAppCloudConnector: Meta WhatsApp Cloud API test number. Webhook endpoint with verify token + signature check (X-Hub-Signature-256). Send via Graph API.
- Dev: document a cloudflared tunnel for the webhook URL.
- Live status check: query phone number ID. Record restrictions (24h customer-service window, test-recipient limit) as status_reason.
Acceptance: full conversation on WhatsApp handled by the same agents with no agent code changes; cross-platform correlation Telegram ↔ WhatsApp works.

## Phase 5 – E-commerce browser agent
Spec: (b), demo E1
- /testshops: two small self-hosted fake shops with different layouts and stacks (e.g. shop A: product grid + floating chat widget; shop B: seller page + enquiry form + different nav). A scripted "seller" bot answers chats/forms with payment details. Clearly labelled as test sites.
- WebsiteConnector: Playwright in a separate worker. The agent gets the accessibility tree or a simplified DOM, then Nova Pro picks the next action (click, type, read) toward the goal "find seller contact / chat and engage". No site-specific selectors in code.
- Stop and report on CAPTCHA, login wall, payment page, or file download.
- Record every page: URL, timestamp, screenshot (SHA-256), action taken.
Acceptance: the same agent code completes an engagement on both test shops and extracts the payment identifier; changing shop A's layout still works.

## Phase 6 – Profiling, evidence, reports
Spec: (k) (l) (m) C, demo E6
- Profiling and Reporting Agent: suspect account profile with every field in (k), each field linked to evidence. Labelled "investigative intelligence, not identification".
- Evidence export: conversation records (originals separate from AI summaries), indicators, actions, screenshots → zip with manifest.json + SHA-256 per file + export timestamp. Log the export.
- Reports: PDF investigation report (all items in m) and CSV/XLSX of the consolidated record table in section C.
- Dashboard (i): counts, active/paused/completed conversations, pending approvals, alerts.
Acceptance: one click produces the PDF, XLSX and evidence zip; hashes in the manifest verify.

## Phase 7 – Remaining connectors + hardening
Spec: (a) (n) D10, F3 F9
- Connector implementations for Messenger, Instagram (Meta Graph, dev mode) and X (API v2 DMs) behind the same interface. Status shows exactly what is missing (app review, paid tier, credentials). Never marked Connected without a live check.
- docs/INTEGRATIONS.md: per platform: APIs, permissions, status, outstanding access.
- Bedrock Guardrails: PII masking config, toggle per case ("restrict external AI processing").
- Secrets via env; encrypt connector tokens at rest (Fernet key from env).
- Seed script: demo case with sample data for judges.
Acceptance: connectors page shows honest status for all 6 platform types; guardrail toggle changes what is sent to Bedrock (verified via the audit log).

## Phase 8 – AWS deployment + submission
Spec: F
- Dockerfiles, deploy to ap-south-1: ECS Fargate (api, worker, browser worker), RDS Postgres, S3 with Object Lock for evidence, Secrets Manager, ALB + HTTPS. CDK or Terraform, whichever is quicker.
- docs/INSTALL.md, docs/LIMITATIONS.md, sample conversation records + example report in /samples.
Acceptance: a fresh deploy from the README works; every item in spec section F exists in the repo.
