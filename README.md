# AgentEval

AgentEval is a portfolio project for evaluating the reliability and performance
of tool-calling e-commerce AI agents.

The project will use Gemini for agent reasoning and tool calling, SQLite for
synthetic commerce data, DeepEval for evaluation, Streamlit for visualization,
and Pytest for automated tests.

## Phase 1: project foundation

Phase 1 establishes:

- A `src/`-layout Python package.
- Dependency and tooling configuration in `pyproject.toml`.
- Environment-based application settings.
- A safe `.env.example` template.
- Basic test, lint, and type-check configuration.

Database schema, e-commerce tools, Gemini integration, evaluation metrics, and
the Streamlit dashboard are intentionally deferred to later phases.

## Phase 2: SQLite schema and synthetic data

Phase 2 adds:

- A normalized SQLite schema for products, orders, and order items.
- Deterministic synthetic catalogue and order fixtures.
- Foreign-key enforcement and database constraints.
- Database snapshots for comparing state before and after an operation.

Create the local seeded database with:

```powershell
uv run python -m agenteval.data.seed
```

The default database location is `data/agenteval.db`. It is ignored by Git.

## Phase 3: e-commerce tools

Phase 3 adds four deterministic, database-backed tools:

- `get_order_status`
- `check_product_availability`
- `get_product_details`
- `cancel_order`

Each tool returns a structured result with either `success: true` or a stable
error code. The registry provides the dispatch boundary that the Gemini agent
will use in Phase 4. Tools can be tested without an API key or network access.

## Setup with `uv`

Install `uv`, then create the virtual environment and install development
dependencies:

```powershell
uv sync --extra dev
Copy-Item .env.example .env
```

DeepEval is kept in a separate optional group because it is introduced in the
evaluation phase and may register its own pytest integrations:

```powershell
uv sync --extra dev --extra evaluation
```

Add a Gemini API key to `.env` before running model-backed phases. Never commit
`.env` or an API key.

## Verification

```powershell
uv run pytest
uv run ruff check .
uv run mypy src
```

## Planned phases

1. Project foundation and configuration
2. SQLite schema and synthetic data
3. E-commerce tools
4. Gemini agent runner
5. Execution tracing and observability
6. Deterministic evaluation metrics
7. DeepEval integration
8. Streamlit dashboard
9. Reliability and regression improvements

