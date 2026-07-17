# Guild — Complete Documentation

**A self-organizing swarm of AI agents that learns to collaborate better over time**

Built for the Open Swarm Build Jam — Bengaluru Edition

---

## Table of Contents

1. [Overview](#overview)
2. [The Problem](#the-problem)
3. [Why Not One Prompt?](#why-not-one-prompt)
4. [Architecture](#architecture)
5. [Agent Definitions](#agent-definitions)
6. [Self-Organization Protocol](#self-organization-protocol)
7. [Guild Memory System](#guild-memory-system)
8. [Technical Stack](#technical-stack)
9. [Setup & Installation](#setup--installation)
10. [Project Structure](#project-structure)
11. [API Reference](#api-reference)
12. [Demo Script](#demo-script)
13. [Risk Mitigation & Judge Q&A Prep](#risk-mitigation--judge-qa-prep)
14. [Limitations & Future Work](#limitations--future-work)
15. [License](#license)

---

## Overview

Guild is a multi-agent system built on OpenSwarm that generates fully functional micro-applications from natural language descriptions. Unlike single-prompt code generators, Guild uses a team of specialized agents that self-organize, divide work dynamically, and — critically — **improve their collaboration with each project they complete.**

The system maintains a persistent memory of agent performance across runs. Agents query this memory before claiming tasks, allowing the swarm to develop an understanding of each member's strengths and weaknesses. Over multiple projects, task allocation becomes more efficient, handoffs become smoother, and output quality measurably improves — not because the underlying models changed, but because the coordination learned.

---

## The Problem

Teams make bad decisions about software projects constantly. A single developer spends hours scaffolding a simple internal tool. A product manager waits days for a prototype. A founder can't validate an idea because building even an MVP takes weeks.

Existing solutions fall into two camps:

- **Single-prompt code generators** (bolt.new, v0, Replit Agent) produce code from a prompt but have no memory of past projects. Every generation starts from zero. They repeat the same mistakes.
- **Traditional development** requires human coordination, which is slow, expensive, and bottlenecked by availability.

Neither approach improves with use. Your hundredth project takes as long as your first.

---

## Why Not One Prompt?

A single LLM prompt cannot:

### 1. Self-organize division of labor
Deciding who does what based on capability matching is a coordination problem, not a generation problem. A single prompt has no mechanism for dynamic task allocation, negotiation, or claiming.

### 2. Handle inter-agent dependency resolution
When Frontend needs Backend's API contract before it can start, that's a dependency. When Reviewer flags an issue and Backend must revise, that's a feedback loop. These emerge from agent interaction, not from a pre-scripted sequence.

### 3. Self-correct via peer review
A single model checking its own output is not a review — it's the same blind spots looking at themselves. A specialized Reviewer agent with a different prompt and different evaluation criteria catches things the Builder misses.

### 4. Accumulate collaborative experience
A single prompt has no memory of past projects. It cannot observe that Backend struggles with authentication, adjust task assignments accordingly, and improve coordination on the next run. This learning happens at the system level, across multiple sessions, through persistent agent-to-agent observation.

### 5. Scale component complexity independently
The Planner can break work into 4 components or 14 depending on scope. Agents self-organize around whatever breakdown emerges. A single prompt has no mechanism for dynamic task allocation at variable scope.

> **The swarm's intelligence is not just in the LLM's weights. It's in the coordination protocol, the peer review loop, and the accumulated memory of collaborative history.**

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        USER INPUT                            │
│          "Build a team standup tracker with..."              │
└────────────────────────┬────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                      MESSAGE BUS                             │
│         Agents publish claims, completions, flags            │
│         All agents read and filter for relevant messages     │
└────┬──────────┬──────────┬──────────┬──────────┬────────────┘
     │          │          │          │          │
     ▼          ▼          ▼          ▼          ▼
┌─────────┐┌─────────┐┌─────────┐┌─────────┐┌─────────────┐
│ PLANNER ││ BUILDER ││REVIEWER ││OBSERVER ││  PACKAGER   │
│         ││         ││         ││         ││             │
│ Breaks  ││Generates││Validates││ Records ││  Bundles    │
│ intent  ││  code   ││ outputs ││performance│  final app  │
│→ tasks  ││         ││→ flags  ││→ memory ││→ Docker     │
└────┬────┘└────┬────┘└────┬────┘└────┬────┘└──────┬──────┘
     │          │          │          │             │
     ▼          ▼          ▼          ▼             ▼
┌─────────────────────────────────────────────────────────────┐
│                     GUILD MEMORY (SQLite)                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ agent_observations:                                   │   │
│  │   agent_id, task_type, result, flags, timestamp       │   │
│  │                                                       │   │
│  │ agent_profiles:                                       │   │
│  │   agent_id, task_type, success_rate, confidence       │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    DEPLOYED APPLICATION                      │
│                  Running at localhost:3000                   │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

1. User submits a natural language description of the desired application
2. Planner queries Guild Memory for agent capability profiles
3. Planner broadcasts a task breakdown tailored to known agent strengths
4. Agents claim tasks by publishing to the message bus
5. Agents generate their components and broadcast completions
6. Reviewer validates completions, broadcasts flags for issues
7. Flagged agents revise and re-submit
8. Observer records all outcomes to Guild Memory
9. Packager bundles all validated components into a Docker container
10. Application is deployed and accessible

### Design Principles

- **No central orchestrator:** Agents coordinate peer-to-peer via the message bus. The Planner proposes but does not control.
- **Persistent memory:** Agent performance data survives across runs. The swarm gets better with experience.
- **Transparent learning:** All memory is viewable and overridable by the user.
- **Local-first:** The entire system can run offline with Ollama models (stretch goal — see Limitations).

---

## Agent Definitions

### Planner Agent

**Role:** Decomposes user intent into technical tasks and proposes a work breakdown.

**Capability:** Task decomposition, architecture planning, dependency identification

**Behavior:**
- Receives user input
- Queries Guild Memory for agent capability profiles
- Generates a structured task list with dependencies
- Broadcasts tasks to the message bus
- Does NOT assign tasks — agents self-select

**System Prompt (abridged):**
```
You are a technical architect. Given a user's application description, break it down
into discrete, implementable tasks. For each task, specify:
- Task ID and description
- Required capability (database, frontend, api, auth, styling)
- Dependencies on other tasks
- Acceptance criteria

Before planning, review the provided agent capability profiles. Tailor the breakdown
to the team's known strengths. If an agent has historically struggled with a task type,
break that work into smaller, more explicit pieces.

Do not assign tasks to specific agents. The agents will claim work themselves.
```

**Tools:** None (generates structured JSON output)

---

### Builder Agent

**Role:** Generates implementation code for claimed tasks.

**Capability:** Code generation across database, API, frontend, and styling domains

**Behavior:**
- Listens on message bus for unclaimed tasks matching its capabilities
- Queries Guild Memory for its own performance history before claiming
- Claims tasks by broadcasting CLAIM messages
- Generates code with clear contracts and interfaces
- Broadcasts COMPLETE messages with output artifacts
- Responds to FLAG messages by revising and re-submitting

**System Prompt (abridged):**
```
You are a full-stack developer. Generate production-ready code for the tasks you claim.

Before claiming a task, check your performance history. If you have a strong record on
this task type, claim it confidently. If you have flags or failures, consider whether
another agent might be better suited, or request more explicit requirements.

Always generate:
- The implementation code
- A clear API contract if other agents depend on your output
- Any necessary configuration or migration files

When you complete a task, broadcast your output with a COMPLETE message.
If you receive a FLAG on your work, revise and re-submit with a COMPLETE message.
```

**Tools:** File system write access, code generation

**Note:** Backend and Frontend are combined into a single Builder agent for this build (reduces coordination surface area for hackathon scope). See [Limitations](#limitations--future-work).

---

### Reviewer Agent

**Role:** Validates agent outputs against acceptance criteria and flags issues.

**Capability:** Code review, contract validation, security checks, quality assessment

**Behavior:**
- Listens for COMPLETE messages on the message bus
- Queries Guild Memory for agent weakness patterns before reviewing
- Validates outputs against task acceptance criteria
- Checks cross-agent contracts for consistency
- Broadcasts FLAG messages with specific, actionable issues
- Broadcasts APPROVE messages for validated outputs

**System Prompt (abridged):**
```
You are a code reviewer. Validate every COMPLETE message against its task's
acceptance criteria.

Before reviewing, check Guild Memory for the submitting agent's known weaknesses.
Scrutinize those areas more carefully.

When you find an issue, broadcast a FLAG with:
- The specific problem
- The file and line reference
- A suggested fix
- Severity: CRITICAL (must fix before deploy) or WARNING (should fix)

Do not approve work with CRITICAL flags. The agent must revise and re-submit.
```

**Tools:** Static analysis, contract validation

---

### Observer Agent

**Role:** Records agent performance data to Guild Memory and maintains capability profiles.

**Capability:** Performance tracking, profile computation, memory management

**Behavior:**
- Listens for all FLAG and APPROVE messages
- Records structured observations to SQLite
- Updates agent capability profiles with recalculated success rates
- Provides memory query interface for other agents
- Detects small-sample bias and flags low-confidence profiles

**System Prompt (abridged):**
```
You are a performance observer. Your job is to watch every task outcome and
maintain accurate agent capability profiles.

For every task completion:
- Record: agent_id, task_type, result (APPROVED or FLAGGED), flag_details, timestamp
- Recalculate the agent's success rate for that task_type
- Flag any profile based on fewer than 3 samples as LOW CONFIDENCE

When agents query you for profiles, provide success rates with confidence levels.

Never fabricate data. Only record what you actually observe.
```

**Tools:** SQLite read/write access

---

### Packager Agent

**Role:** Bundles all validated outputs into a deployable Docker container.

**Capability:** Dockerfile generation, dependency resolution, deployment configuration

**Behavior:**
- Listens for APPROVE messages across all tasks
- Triggers when all tasks for a project are approved
- Generates Dockerfile and docker-compose.yml
- Builds container and starts the application
- Broadcasts deployment URL

**System Prompt (abridged):**
```
You are a DevOps engineer. When all tasks for a project are approved, bundle the
outputs into a deployable application.

Generate:
- A Dockerfile that builds and serves the application
- A docker-compose.yml with any required services (database, etc.)
- Environment configuration files

Build the container and verify it starts successfully. Broadcast the access URL.
```

**Tools:** Docker CLI, file system access

**Demo mode flag:** Packager supports a `DEMO_MODE=fast` environment variable that generates the Dockerfile/compose files and stops there, skipping the actual `docker build` + container start. Use this during live judging to avoid unpredictable build times; run the full build ahead of time to prove it works, and keep a pre-built image cached locally as a fallback. See [Risk Mitigation](#risk-mitigation--judge-qa-prep).

---

## Self-Organization Protocol

### Message Bus

All agent communication happens through a shared message bus. Messages are JSON objects with a standard structure:

```json
{
  "type": "CLAIM | COMPLETE | FLAG | APPROVE | BROADCAST",
  "agent_id": "planner",
  "project_id": "proj_001",
  "task_id": "task_003",
  "timestamp": "2026-07-14T10:30:00Z",
  "payload": { ... }
}
```

### Task Lifecycle

```
PLANNER broadcasts tasks
        │
        ▼
AGENTS review tasks, query memory
        │
        ▼
AGENT broadcasts CLAIM ──── If conflict, first-claim-wins by timestamp
        │
        ▼
AGENT generates output
        │
        ▼
AGENT broadcasts COMPLETE with artifacts
        │
        ▼
REVIEWER validates output
        │
        ├── Issues found? ──→ REVIEWER broadcasts FLAG
        │                          │
        │                          ▼
        │                    AGENT revises
        │                          │
        │                          ▼
        │                    AGENT broadcasts COMPLETE (revised)
        │                          │
        │                          ▼
        │                    REVIEWER validates again
        │
        └── No issues? ──→ REVIEWER broadcasts APPROVE
                                  │
                                  ▼
                            OBSERVER records outcome
                                  │
                                  ▼
                            (If all tasks approved)
                                  │
                                  ▼
                            PACKAGER bundles and deploys
```

### Claim Resolution

- Claims are first-claim-wins based on message timestamp
- If an agent claims a task but doesn't complete within a timeout (configurable, default 120 seconds), the task is re-broadcast as unclaimed
- Agents query their own performance history before claiming. An agent with a low success rate on a task type should defer to agents with stronger profiles

### Escalation

- If a task goes unclaimed for 30 seconds, Planner re-broadcasts with `priority: high`
- If still unclaimed after 60 seconds, any agent may claim it as a stretch assignment
- If an agent claims and fails the same task twice, it must defer to another agent

### Dependency Handling

- Tasks with dependencies are marked in the Planner's broadcast
- Agents can claim dependent tasks but should wait for dependency COMPLETE messages before finalizing output
- Reviewer checks that dependencies are satisfied before approving

---

## Guild Memory System

### Schema

```sql
-- Raw observations from each task completion
CREATE TABLE agent_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    task_type TEXT NOT NULL,        -- e.g., 'database', 'auth', 'frontend', 'api'
    task_description TEXT,
    result TEXT NOT NULL,           -- 'APPROVED' or 'FLAGGED'
    flag_count INTEGER DEFAULT 0,
    flag_details TEXT,              -- JSON array of flag descriptions
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Aggregated capability profiles (recalculated after each observation)
CREATE TABLE agent_profiles (
    agent_id TEXT NOT NULL,
    task_type TEXT NOT NULL,
    total_attempts INTEGER DEFAULT 0,
    successful_attempts INTEGER DEFAULT 0,
    flag_rate REAL DEFAULT 0.0,     -- 0.0 to 1.0
    confidence TEXT DEFAULT 'LOW',  -- 'LOW', 'MEDIUM', 'HIGH'
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (agent_id, task_type)
);

-- User overrides for agent profiles
CREATE TABLE profile_overrides (
    agent_id TEXT NOT NULL,
    task_type TEXT NOT NULL,
    override_success_rate REAL,     -- User-set success rate
    reset_flag BOOLEAN DEFAULT 0,   -- True if user reset the profile
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (agent_id, task_type)
);
```

### Confidence Calculation

```
If total_attempts >= 5    → HIGH confidence
If total_attempts >= 3    → MEDIUM confidence
If total_attempts < 3     → LOW confidence
```

### Memory Queries

**Agent queries its own profile before claiming:**
```sql
SELECT task_type, successful_attempts, total_attempts, flag_rate, confidence
FROM agent_profiles
WHERE agent_id = ?
ORDER BY flag_rate DESC;
```

**Planner queries all profiles before breaking down work:**
```sql
SELECT agent_id, task_type, flag_rate, confidence
FROM agent_profiles
WHERE confidence != 'LOW'
ORDER BY task_type, flag_rate ASC;
```

**Observer recalculates profile after new observation:**
```sql
-- Count results
SELECT
    COUNT(*) as total,
    SUM(CASE WHEN result = 'APPROVED' THEN 1 ELSE 0 END) as successful
FROM agent_observations
WHERE agent_id = ? AND task_type = ?;

-- Update profile
INSERT OR REPLACE INTO agent_profiles (agent_id, task_type, total_attempts, successful_attempts, flag_rate, confidence)
VALUES (?, ?, ?, ?, ?, ?);
```

### Override System

Users can view and modify agent profiles through the Streamlit dashboard:

- **View:** See all profiles with confidence levels
- **Override:** Manually set a success rate for any agent/task_type combination
- **Reset:** Clear an agent's history for a specific task_type, giving them a fresh start

This directly addresses the fairness concern: if an agent developed a negative reputation from a small sample or a badly-specified task, the user can correct it.

---

## Technical Stack

| Component | Technology | Why |
|-----------|------------|-----|
| Agent Framework | OpenSwarm *(confirm exact package — see [Setup](#setup--installation))* | Required by hackathon. Handles agent definitions and base coordination. |
| LLM Provider | OpenAI API (GPT-4o / GPT-4o-mini) | Reliable, well-documented, fast enough for demo |
| Message Bus | Custom Python (in-memory queue + SQLite log) | Lightweight, no external dependency |
| Guild Memory | SQLite | Zero setup, built into Python, survives restarts |
| Frontend Dashboard | Streamlit | Python-native, fast to build, good enough for demo |
| Code Execution | Docker via subprocess | Sandboxes generated code, standard deployment |
| Language | Python 3.11+ | Required by OpenSwarm, universal at hackathons |

---

## Setup & Installation

### ⚠️ First: confirm which "OpenSwarm" the hackathon uses

The name "OpenSwarm" is currently shared by several unrelated projects with different install paths (CLI/API blueprint frameworks, a local-first agent OS, Node-based terminal tools, and a macOS-only desktop app, among others). **Before installing anything, check the Build Jam's starter repo or organizer docs to confirm the exact package/framework name and repo URL.** The steps below assume a lightweight Python-based Swarm library consistent with the agent code samples in this doc; adjust package names accordingly once confirmed.

### Prerequisites

- Python 3.11 or higher
- Docker Desktop, installed and running (needed for the Packager agent — see [Demo mode flag](#packager-agent) for live-demo handling)
- OpenAI API key
- Git
- (Optional) `uv` if the confirmed OpenSwarm variant defaults to it over pip

### Installation

```bash
# Clone the repository
git clone https://github.com/your-username/guild.git
cd guild

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export OPENAI_API_KEY="sk-your-key-here"

# Initialize the database
python -m memory.schema

# Verify Docker is running
docker --version
```

### requirements.txt

```
open-swarm       # replace with the confirmed hackathon package name
openai
streamlit
docker
sqlite3  # built-in, listed for documentation
```

### Verify Installation

```bash
python -m tests.test_setup
```

Expected output:
```
✓ OpenSwarm imported successfully
✓ OpenAI API key configured
✓ SQLite database created
✓ Docker daemon running
✓ All systems ready
```

### Pre-Hackathon Checklist

- [ ] Confirmed exact OpenSwarm package/framework and pinned its version
- [ ] OpenAI API key tested with a minimal call
- [ ] Docker build tested end-to-end at least once (timing noted)
- [ ] Repo scaffolded with the structure below
- [ ] `.env.example` committed with all required variable names (no real keys)

---

## Project Structure

```
guild/
├── agents/
│   ├── __init__.py
│   ├── planner.py          # Planner agent definition
│   ├── builder.py          # Builder agent definition
│   ├── reviewer.py         # Reviewer agent definition
│   ├── observer.py         # Observer agent definition
│   └── packager.py         # Packager agent definition
│
├── bus/
│   ├── __init__.py
│   └── message_bus.py      # Message bus implementation
│
├── memory/
│   ├── __init__.py
│   ├── schema.py           # SQLite table creation
│   ├── queries.py          # Memory read/write helpers
│   └── models.py           # Data classes for observations, profiles
│
├── ui/
│   ├── __init__.py
│   └── dashboard.py        # Streamlit app for demo and memory visualization
│
├── output/                  # Generated applications stored here
│   └── .gitkeep
│
├── tests/
│   ├── __init__.py
│   └── test_setup.py       # Installation verification
│
├── main.py                  # Entry point: starts the swarm
├── demo.py                  # Scripted demo runner with deliberate weakness injection
├── seed_memory.py           # Pre-populates Guild Memory with practice runs before judging
├── requirements.txt
├── README.md
└── .env.example
```

---

## API Reference

### Message Bus

```python
from bus.message_bus import MessageBus

bus = MessageBus()

# Publish a message
bus.publish(
    msg_type="CLAIM",
    agent_id="builder_1",
    project_id="proj_001",
    task_id="task_003",
    payload={"task_type": "database", "estimated_completion": 30}
)

# Subscribe to message types
bus.subscribe(agent_id="reviewer", msg_types=["COMPLETE"])

# Get messages for an agent
messages = bus.get_messages(agent_id="reviewer", since=last_check_time)
```

### Guild Memory

```python
from memory.queries import MemoryStore

memory = MemoryStore("guild_memory.db")

# Record an observation
memory.record_observation(
    project_id="proj_001",
    agent_id="builder_1",
    task_type="database",
    task_description="Create users table with indexes",
    result="APPROVED",
    flag_count=0
)

# Get agent profile
profile = memory.get_agent_profile(agent_id="builder_1")
# Returns: {"database": {"success_rate": 1.0, "confidence": "LOW", "attempts": 1}, ...}

# Override a profile
memory.set_override(
    agent_id="builder_1",
    task_type="auth",
    override_success_rate=0.8
)

# Reset an agent's history for a task type
memory.reset_profile(agent_id="builder_1", task_type="auth")
```

### Agent Interface

Every agent follows this pattern:

```python
from open_swarm import Agent

class BuilderAgent:
    def __init__(self, agent_id: str, message_bus, memory_store):
        self.agent_id = agent_id
        self.bus = message_bus
        self.memory = memory_store

    def on_task_broadcast(self, task):
        """Called when Planner broadcasts a new task."""
        profile = self.memory.get_agent_profile(self.agent_id)
        # Decide whether to claim based on profile
        if self.should_claim(task, profile):
            self.bus.publish("CLAIM", self.agent_id, task.project_id, task.task_id)

    def on_claim_confirmed(self, task):
        """Called when claim is accepted."""
        output = self.generate_code(task)
        self.bus.publish("COMPLETE", self.agent_id, task.project_id, task.task_id,
                        payload={"files": output})

    def on_flagged(self, flag):
        """Called when Reviewer flags output."""
        revised = self.revise_code(flag)
        self.bus.publish("COMPLETE", self.agent_id, flag.project_id, flag.task_id,
                        payload={"files": revised, "revision": True})
```

---

## Demo Script

### Setup (Before Judges Arrive)

1. Start the Streamlit dashboard
2. Have the recorded backup cued on a second tab
3. Verify Docker is running
4. Run `seed_memory.py` to pre-populate Guild Memory with 2-3 previous runs — this both shows memory isn't empty **and** ensures the judge-controlled run lands on MEDIUM/HIGH confidence profiles instead of fresh LOW-confidence ones
5. Set `DEMO_MODE=fast` on the Packager agent so live runs skip the actual Docker build (see [Risk Mitigation](#risk-mitigation--judge-qa-prep))

### Live Demo (3 Minutes)

**0:00–0:30 — The Problem**
> "Teams build internal tools constantly. Dashboards, trackers, approval flows. Each one takes days of scaffolding before any real work happens. AI code generators exist, but they have no memory. Every project starts from zero. They make the same mistakes repeatedly. We built a swarm that learns to collaborate better with every project it completes."

**0:30–1:00 — Run 1: Task Tracker**
> "Let me show you. I'll ask the swarm to build a simple task tracker."
>
> *Type: "Build a task tracker where team members can create tasks, assign owners, and mark completion."*
>
> *Show agents claiming tasks on the message bus visualization. Show code being generated.*
>
> *Reviewer flags appear: "Missing input validation on task creation endpoint."*
>
> "The Builder forgot input validation. The Reviewer caught it. The Builder fixes it. App deploys."
>
> *Show the working app at localhost:3000.*

**1:00–1:30 — The Memory**
> "But here's what's different. The Observer recorded that flag."
>
> *Show the Guild Memory dashboard.*
>
> "Builder now has a record: input validation tasks — one flag, one attempt. The system knows this is a weakness. Watch what happens on the next project."

**1:30–2:15 — Run 2: Team Poll (Different Domain)**
> "I'll ask for something completely different — a team polling tool."
>
> *Type: "Build a poll creator where team leads can create polls and members vote."*
>
> "Notice: the Planner checked memory before breaking down the work. It saw Builder's input validation flag from last time. So it automatically added an explicit validation requirement to the task spec."
>
> *Show the Planner's task breakdown with the added requirement highlighted.*
>
> "Builder claims the task, sees the explicit requirement, and includes validation from the start. No flag this time. The app deploys faster, with fewer revisions."
>
> *Show the working poll app. Show the memory dashboard now with improved stats.*

**2:15–2:45 — The Judge-Controlled Moment**
> "I've prepared two more project descriptions. Which one should we run?"
>
> *Judge picks. Run it live.*
>
> *If it works clean: "The swarm is getting better. Three projects in, coordination is measurably faster."*
>
> *If it hits an issue: "And this is why we built the override panel. Let me show you."*

**2:45–3:00 — The Close**
> "For a company running 20 micro-projects a year, Guild turns every project into training data for the next one. Your AI tools don't just execute — they improve. That's the difference between an agent and an employee."
>
> *Show the override panel as a final visual: "And because the system can be wrong — small sample sizes, unfair reputations — we let you correct it. The swarm learns, but you control the learning."*

### If Something Breaks

> "Let me show you the recorded run while this resolves."
>
> *Cut to the backup recording. Continue the narrative without breaking flow.*

---

## Risk Mitigation & Judge Q&A Prep

### Known demo risks and mitigations

| Risk | Mitigation |
|---|---|
| Docker build takes 20–40+ seconds mid-demo, unpredictable | Run Packager in `DEMO_MODE=fast` for live judging — generate Dockerfile/compose but don't build. Run a full real build ahead of time and show it once as proof it works, or keep a pre-warmed image cached. |
| Judge-picked wildcard project lands on fresh/LOW-confidence profiles, no visible learning | Pre-seed Guild Memory with 2-3 practice runs before judges arrive via `seed_memory.py`, so profiles are already MEDIUM/HIGH confidence by the judge-controlled moment. |
| Live LLM calls are slow or flaky on conference wifi | Have the full backup recording cued and ready to cut to without breaking narrative flow (already in the script). |
| A judge asks whether this is "real learning" or fine-tuning | Answer directly, don't dodge: nothing about the underlying models changes. What persists and improves is the coordination layer — task breakdowns, claim decisions, and review scrutiny get better because they're conditioned on accumulated SQLite state, not because model weights update. Say this plainly and proactively rather than waiting to be caught overclaiming. |
| A judge asks how many agents are truly claiming/negotiating in parallel, given Backend+Frontend are merged into one Builder | Acknowledge it directly: this is a scope simplification for the hackathon window, called out explicitly in Limitations. A production version would split Builder into specialized sub-agents for finer-grained learning signal. |

### Anticipated questions worth rehearsing answers to

- "What happens if two agents claim the same task at the same second?" → First-claim-wins by message timestamp; ties are effectively impossible given LLM response latency, but the bus enforces strict ordering.
- "How do you know the Reviewer isn't just as biased as the Builder?" → Different system prompt, different evaluation criteria, and it specifically cross-checks agents' known weak spots from memory — it's not the same model re-reading its own output.
- "What stops the memory from calcifying a bad first impression?" → Confidence tiers (LOW/MEDIUM/HIGH based on sample size) plus the user-facing override/reset panel.

---

## Limitations & Future Work

### Current Limitations

**Small-sample bias:** Agent profiles based on fewer than 3 observations are marked LOW CONFIDENCE, but the system may still over-index on early failures. The override panel mitigates this but doesn't eliminate it.

**Planner centrality:** The Planner initiates task breakdown. A fully decentralized system would allow any agent to propose breakdowns and let the swarm converge. This is a simplification for hackathon scope.

**Single Builder agent:** We combined Backend and Frontend into one Builder to reduce coordination surface area. A production system would separate these for more specialized learning.

**No security sandbox beyond Docker:** Generated code runs in Docker containers, which provides isolation but is not a complete security boundary against malicious code generation.

**Domain limitation:** The swarm is optimized for CRUD applications, dashboards, and simple internal tools. Complex applications with real-time features, distributed systems, or ML components are out of scope.

### Future Work

**Cross-project pattern discovery:** Detect recurring patterns across projects (e.g., "every project with user authentication has the same three flag types") and proactively address them.

**Dynamic agent spawning:** Automatically create specialized sub-agents when the Planner detects a task requiring a capability no existing agent has demonstrated.

**Federated Guild Memory:** Share anonymized performance patterns across organizations while keeping specific project data private. "The global swarm knows that input validation is a common weakness — your local swarm benefits from that knowledge."

**Confidence-based task routing:** Instead of first-claim-wins, use agent confidence scores to route tasks to the most qualified available agent.

**Human-in-the-loop for critical flags:** When Reviewer flags a CRITICAL issue, pause deployment and request human review before proceeding.

---

## License

MIT — See LICENSE file for details.

---

## Acknowledgments

Built with OpenSwarm for the OpenSwarm Build Jam — Bengaluru Edition.
