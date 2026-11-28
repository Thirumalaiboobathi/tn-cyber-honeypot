# Prompts to paste into Claude Code

## Setup (once)
```
mkdir tn-honeypot && cd tn-honeypot && git init && mkdir docs
# put CLAUDE.md in the root; SPEC.md and PLAN.md in docs/
```

## Start prompt (paste once)
```
Read CLAUDE.md and docs/PLAN.md. You are building this project autonomously.

Work loop:
1. Find the first phase in docs/PLAN.md that docs/PROGRESS.md does not mark done (no PROGRESS.md = Phase 1).
2. Grep docs/SPEC.md only for that phase's listed sections.
3. Build it fully, run tests, fix failures, check every acceptance item you can check yourself.
4. Update docs/PROGRESS.md, commit "phase N: <title>".
5. Continue to the next phase without asking me.

Make reasonable decisions yourself and note them in PROGRESS.md under "Decisions".
Stop and ask me only when:
- you need a secret or account I must create (Telegram bot token, WhatsApp test number/token, AWS deploy approval), or
- an acceptance item needs a human on the other side of a chat (then build everything else, write the manual test steps in PROGRESS.md, and move on).
Never fake a live integration to pass acceptance.

Before starting, verify Bedrock access with a one-line Converse call using BEDROCK_MODEL_ID.
Keep output terse: per phase, report only a ≤8-line summary.
```

## Continue prompt (after /clear or a new session)
```
Read CLAUDE.md, docs/PLAN.md, docs/PROGRESS.md. Continue the work loop from the first unfinished phase. Same rules as before.
```

## Token tips
- Run `/clear` after each phase and use the continue prompt. Long sessions resend the whole history every turn.
- /model sonnet for phases 1, 4, 5, 6, 7, 8. /model opus for phases 2–3 (agent logic) only if Sonnet struggles.
- When something breaks, paste only the error line + file name.
