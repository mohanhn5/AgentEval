# AgentEval

AgentEval is a Python portfolio project for evaluating the reliability and
performance of a tool-calling e-commerce AI agent.

## Technology

- Gemini API and `google-genai` for reasoning and tool calling
- SQLite for synthetic e-commerce data
- DeepEval for LLM-based evaluation
- Streamlit for the future dashboard
- Pytest, Ruff, and mypy for verification

## Current implementation

The project is complete through Phase 7:

1. **Foundation** — `src/` package layout, configuration, `.env.example`, and
   development tooling.
2. **SQLite data** — products, orders, order items, seed data, and database
   snapshots.
3. **E-commerce tools** — `get_order_status`, `check_product_availability`,
   `get_product_details`, and `cancel_order`.
4. **Gemini agent** — function declarations, tool dispatch, model responses,
   and error handling.
5. **Observability** — execution events, latency, token usage, and traces.
6. **Deterministic evaluation** — task completion, tool selection, argument
   accuracy, final-answer facts, trajectory, and database-state metrics.
7. **DeepEval adapter** — converts AgentEval results into DeepEval test cases
   and provides tool-correctness and answer-relevancy metrics.

## Setup

```powershell
uv sync --extra dev --extra evaluation
Copy-Item .env.example .env
```

Add your Gemini API key to `.env`. Never commit `.env` or the API key.

Create the seeded database:

```powershell
uv run python -m agenteval.data.seed
```

The default database is `data/agenteval.db`.

## Manual verification through Phase 7

### 1. Check the database

```powershell
uv run python -c "import sqlite3; db=sqlite3.connect('data/agenteval.db'); print('products:', db.execute('select count(*) from products').fetchone()[0]); print('orders:', db.execute('select count(*) from orders').fetchone()[0]); db.close()"
```

You should see non-zero product and order counts.

### 2. Check the tools without Gemini

```powershell
uv run python -c "from agenteval.config import get_settings; from agenteval.data.database import get_connection; from agenteval.tools.registry import dispatch_tool; s=get_settings(); db=get_connection(s.database_path); print(dispatch_tool(db, 'get_order_status', {'order_id':'ORD-1002'})); db.close()"
```

You should see a successful result containing `ORD-1002` and its status.

### 3. Check the Gemini agent and trace

Ensure `GEMINI_API_KEY` is set in `.env`, then run:

```powershell
uv run python -c "from agenteval.agent.client import GeminiClient; from agenteval.agent.runner import GeminiAgent; from agenteval.config import get_settings; from agenteval.data.database import get_connection; s=get_settings(); db=get_connection(s.database_path); result=GeminiAgent(db, GeminiClient()).run('What is the status of order ORD-1002?'); print('answer:', result.final_answer); print('tools:', [c.name for c in result.tool_calls]); print('trace:', result.trace.to_dict() if result.trace else None); db.close()"
```

Expected output includes a final answer, `get_order_status`, and trace events
such as `model_response_received` and `tool_execution_finished`.

### 4. Check DeepEval conversion without calling a judge API

The unit tests verify the Phase 7 adapter. Run the complete local verification:

```powershell
uv run pytest
uv run ruff check .
uv run mypy src
```

The tests should pass, Ruff should report no violations, and mypy should report
no issues. The actual DeepEval LLM judge is not called by these unit tests.

## Project structure

```text
src/agenteval/
├── agent/          Gemini client, prompts, runner, and result schemas
├── data/           SQLite connection, schema, models, and seed data
├── evaluation/     Deterministic metrics and DeepEval adapter
├── observability/  Events, timing, and execution traces
└── tools/          E-commerce tool implementations and registry
tests/unit/         Unit tests for each implemented phase
```

## Phase 8: Streamlit dashboard

Run the interactive dashboard:

```powershell
uv run streamlit run src/agenteval/dashboard.py
```

Choose an evaluation case and click **Run evaluation**. The dashboard displays
the final answer, selected tools, deterministic metric scores, latency, token
usage, and the complete execution trace.

## Phase 9: reliability and regression improvements

Gemini can temporarily return `429`, `500`, or `503` errors when quota or
capacity is unavailable. The agent now retries those temporary failures with
bounded exponential backoff and records each retry in the execution trace.
Permanent errors such as `404 NOT_FOUND` are returned immediately.

Configure the behavior in `.env` if needed:

```text
AGENTEVAL_GEMINI_MAX_RETRIES=2
AGENTEVAL_GEMINI_RETRY_BASE_DELAY=1.0
```

Run the regression checks:

```powershell
uv run pytest
uv run ruff check .
uv run mypy src
```

Retries improve resilience to temporary model demand, but they cannot fix an
invalid model name, disabled API access, exhausted quota, or a persistent
service outage.
