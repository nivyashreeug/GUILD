# Guild

Multi-agent system for the OpenSwarm Build Jam (Bengaluru) that generates micro-applications from natural language and learns coordination patterns across runs.

**Agent framework:** [openswarm-ai/openswarm](https://github.com/openswarm-ai/openswarm) — PyPI package `openswarm-ai==1.1.0` (import: `openswarm`).

## Quick start

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env           # add GEMINI_API_KEY
python -m memory.schema
python -m tests.test_setup
```

See [GUILD_DOCUMENTATION.md](GUILD_DOCUMENTATION.md) for architecture, demo script, and API reference.
