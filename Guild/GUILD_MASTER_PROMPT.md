# Guild — Master Build Prompt

Use this as the system/task prompt for a coding agent (Claude Code, Cursor, etc.) to scaffold and implement the project. It assumes the agent has read access to `GUILD_DOCUMENTATION.md` in the same repo — paste that in alongside this prompt, or point the agent at it.

---

## Identity & Mission

You are building **Guild**, a multi-agent system for the OpenSwarm Build Jam (Bengaluru) that generates functional micro-applications from natural language descriptions using a team of self-organizing AI agents, and that persists agent performance data across runs so coordination measurably improves project over project.

This is a hackathon build. Optimize for: **working demo, in 3 minutes, twice in a row, reliably** — not for production hardening, exhaustive test coverage, or architectural purity. Every decision should be weighed against "does this make the live demo more likely to work."

Read `GUILD_DOCUMENTATION.md` in full before writing any code. It is the source of truth for architecture, schema, agent prompts, and the demo script. This prompt tells you *how* to build it and in *what order*; the doc tells you *what* to build.

---

## Hard Constraints

- **Language:** Python 3.11+
- **Agent framework:** OpenSwarm — confirm the exact package/import path before writing agent code (see "First Action" below). Do not assume a specific PyPI package name without checking; there are multiple unrelated projects sharing this name.
- **LLM provider:** Gemini API (Gemini 2.0 Flash or later Flash-tier model). Read the key from `GEMINI_API_KEY` env var. Never hardcode a key. Free tier is rate-limited (~10 RPM / 1,500 RPD on Flash as of mid-2026) — see Phase 4 note on call staggering to avoid hitting this mid-demo.
- **Storage:** SQLite only, no external DB. Schema is fixed — use exactly the tables defined in `GUILD_DOCUMENTATION.md` under Guild Memory System, do not redesign it.
- **Message bus:** custom in-process Python implementation. Do not pull in an external message queue (Redis, RabbitMQ, etc.) — adds deployment risk for zero demo benefit.
- **Dashboard:** Streamlit only.
- **Packager:** must support a `DEMO_MODE` env var. When `DEMO_MODE=fast`, generate Dockerfile/docker-compose.yml but skip the actual `docker build`/`docker run` step and instead serve the generated app directly via a lightweight dev server (e.g. `python -m http.server` or `uvicorn`/`flask run` depending on what Builder generates). When `DEMO_MODE` is unset or `full`, perform the real Docker build and run.
- **No secrets in git.** `.env` must be gitignored; `.env.example` lists variable names only.
- Follow the five-agent design exactly (Planner, Builder, Reviewer, Observer, Packager) with the responsibilities, message types, and system prompts specified in `GUILD_DOCUMENTATION.md`. Do not add, remove, or merge agents without flagging it back to me first.

---

## First Action (do this before writing any application code)

1. Determine the exact OpenSwarm package the hackathon requires. Check for a starter repo, `requirements.txt`, or organizer instructions in this workspace. If none is present, stop and ask me which OpenSwarm variant to target — do not guess and scaffold against the wrong one.
2. Once confirmed, pin the exact package name and version in `requirements.txt` and note it at the top of `README.md`.
3. Verify `GEMINI_API_KEY` and `docker --version` both work in this environment before proceeding.

---

## Build Order

Build in this order. Each phase should be independently runnable/testable before moving to the next — don't build all five agents before anything talks to anything else.

### Phase 1 — Skeleton & Memory
- Create the full folder structure from `GUILD_DOCUMENTATION.md` → Project Structure.
- Implement `memory/schema.py` (creates the three SQLite tables exactly as specified) and `memory/queries.py` (`MemoryStore` class with `record_observation`, `get_agent_profile`, `set_override`, `reset_profile`, plus the confidence-tier calculation: <3 attempts = LOW, ≥3 = MEDIUM, ≥5 = HIGH).
- Write `tests/test_setup.py` to verify: OpenSwarm import, API key present, SQLite DB creation, Docker daemon reachable.
- **Definition of done:** running `python -m memory.schema` creates a valid `guild_memory.db`; `python -m tests.test_setup` passes all four checks.

### Phase 2 — Message Bus
- Implement `bus/message_bus.py`: `MessageBus` class with `publish(msg_type, agent_id, project_id, task_id, payload)`, `subscribe(agent_id, msg_types)`, `get_messages(agent_id, since)`. In-memory queue backed by an append-only SQLite log for the bus visualization in the dashboard.
- Message schema exactly as documented (`type`, `agent_id`, `project_id`, `task_id`, `timestamp`, `payload`).
- **Definition of done:** a standalone script can publish 5 messages of different types and a second script can retrieve them filtered by type and timestamp.

### Phase 3 — Agents (one at a time, in this order: Planner → Builder → Reviewer → Observer → Packager)
For each agent:
- Implement in `agents/<name>.py` following the Agent Interface pattern in `GUILD_DOCUMENTATION.md` → API Reference.
- Use the system prompt given for that agent in the doc verbatim as the starting point; you may tighten wording for reliability but do not change its intent or the message types it must emit/consume.
- Wire it to the message bus and memory store via constructor injection (`agent_id`, `message_bus`, `memory_store`), not globals.
- Write a minimal manual test: feed it one synthetic task/message and confirm it emits the expected message type.

Builder and Reviewer are the two agents most likely to need prompt iteration for demo reliability — budget extra time for these. Specifically:
- Builder must reliably produce a project that actually *runs* (even if minimal) — prefer a small, constrained tech stack for generated apps (e.g., Flask + SQLite + server-rendered HTML, or a single-file FastAPI app) over letting the LLM choose freely, to reduce failure surface.
- Reviewer's flags must be structured and parseable (JSON), not freeform prose, since the dashboard needs to render them and Observer needs to log them.

### Phase 4 — Orchestration
- Implement `main.py`: takes a user's natural language project description, spins up all five agents against the message bus, drives the task lifecycle to completion, prints the final deployment URL.
- Handle the full lifecycle exactly as diagrammed in `GUILD_DOCUMENTATION.md` → Self-Organization Protocol, including claim timeouts (120s default), escalation (unclaimed at 30s/60s), and revision loops on FLAG.
- **Definition of done:** `python main.py "Build a task tracker where team members can create tasks, assign owners, and mark completion."` runs end-to-end without manual intervention and produces a running app.
- **Rate-limit safety:** do not fire all five agents' Gemini calls concurrently. Stagger or serialize agent LLM calls (e.g. a small delay between dispatches, or a simple semaphore) so the swarm stays comfortably under the free-tier RPM ceiling during a live demo. This matters most in the moment right after Planner broadcasts tasks and multiple agents might otherwise claim/generate in the same instant.

### Phase 5 — Dashboard
- Implement `ui/dashboard.py`: Streamlit app showing (a) live message bus activity, (b) agent profiles table with confidence levels, (c) the override/reset panel described in the doc.
- Dashboard should be able to run concurrently with `main.py` and reflect state changes without a manual refresh (poll SQLite on an interval is fine for hackathon scope).

### Phase 6 — Demo Tooling
- Implement `seed_memory.py`: runs 2-3 synthetic project completions through the full pipeline (or directly inserts realistic observation rows) so that by demo time, at least the Builder has MEDIUM/HIGH confidence profiles on 2-3 task types, including at least one profile with a documented flag history (to set up the Run 1 → Run 2 learning moment in the demo script).
- Implement `demo.py`: scripted runner that executes the exact Run 1 → Run 2 sequence from `GUILD_DOCUMENTATION.md` → Demo Script, with deliberate weakness injection on Run 1 (e.g. a task spec intentionally vague about input validation) so the Reviewer reliably flags it, setting up the memory payoff on Run 2.
- Confirm `DEMO_MODE=fast` works end-to-end through `demo.py` with a stopwatch — this must comfortably fit inside 3 minutes.

---

## Definition of Done (whole project)

- [ ] Fresh clone → `pip install -r requirements.txt` → `python -m memory.schema` → `python -m tests.test_setup` all green
- [ ] `python demo.py` runs the full two-project sequence in `DEMO_MODE=fast` in under 3 minutes, unattended
- [ ] Streamlit dashboard shows the Run 1 flag and the Run 2 memory-driven improvement live
- [ ] Override panel can demonstrably reset a profile and the change is reflected on next query
- [ ] A full (non-demo-mode) Docker build has been run at least once successfully and verified reachable at `localhost:3000`
- [ ] No API keys or secrets committed anywhere in the repo

---

## Working Style

- After each phase, stop and summarize what was built, what was tested, and what's still stubbed — don't silently continue through all six phases in one pass.
- If a design choice in `GUILD_DOCUMENTATION.md` turns out to be impractical under real implementation constraints (e.g. a message bus detail, a schema field), flag the conflict and propose a fix rather than silently deviating.
- Prefer boring, reliable implementations over clever ones. This is judged live, once, in front of people — favor whatever is most likely to work on the second run in a row.
