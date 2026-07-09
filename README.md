# pymyway

Decision-guided scaffolding for Python backends and CLI tools.

`pymyway` asks a few questions, recommends a framework with a visible reason, and generates a runnable, production-grade project — `uv`-managed, `ruff`-linted, `pytest`-tested, with optional Docker and GitHub Actions CI.

> The "create-t3-app for Python" — the recommendation is traceable, not a black box.

## Install

```bash
uvx pymyway
# or
pipx run pymyway
```

## Usage

```bash
uv run pymyway
```

That starts the interactive flow:

1. **What type of service?** — CLI tool | Web service / API
2. **Project name?**
3. **Branch into the matching pipeline:**
   - **CLI** → complexity / audience / dev style / distribution → argparse | Click | Typer
   - **Web** → shape / scale / async / admin → FastAPI | Django | Flask
4. **Tooling toggles** — Dockerfile + GitHub Actions CI

### Non-interactive / CI mode

Drive everything from flags (no prompts):

```bash
# CLI -> Typer, with CI on, Docker off
uvx pymyway --ci --service cli --project-name my-tool \
  --complexity subcommands --audience public --dev-style type_hints --distribution has_python

# Web -> FastAPI, production, Postgres, Docker + CI
uvx pymyway --ci --service web --project-name my-api \
  --shape pure_api --scale production --async-need yes --admin-need no \
  --docker yes --ci-toggle yes
```

Flag reference: `pymyway --help`.

## What gets scaffolded

Every generated project:

- `pyproject.toml` (PEP 621, `uv`-managed)
- `ruff` lint + format config
- `pytest` with a working example test
- `.gitignore`, `README.md` with setup instructions
- Optional `Dockerfile` (multi-stage, uv-based)
- Optional `.github/workflows/ci.yml` (uv + ruff + pytest)

### CLI scaffolds

| Framework | Why it gets recommended |
|---|---|
| `argparse` | Single-command, just-me, zero-dep script |
| `Click` | Nested commands / public distribution; polished help pages |
| `Typer` | Type-hint-driven, modern DX, minimal boilerplate |

Optional: `rich` for output, `PyInstaller` for standalone binary distribution.

### Web scaffolds

| Framework | Why it gets recommended |
|---|---|
| `FastAPI` | Async-first, auto OpenAPI docs, high-concurrency APIs |
| `Django` | Full-stack + admin panel; batteries-included ORM/auth/migrations |
| `Flask` | Minimal, flexible, low ceremony — hobby/small pure-API |

Each web scaffold auto-derives a sensible supporting stack (DB, ORM, migrations, auth), and adds a `docker-compose.yml` when Postgres is selected.

## Tech stack (the tool itself)

- **uv** — packaging, env, distribution
- **Typer** — CLI (dogfooding)
- **Questionary** — interactive prompts
- **Rich** — terminal output
- **Jinja2** — templating (templates ship in `src/pymyway/templates/`)
- **Ruff** + **pytest** — lint and tests

## Development

```bash
uv sync
uv run pytest
uv run ruff check
```

## License

MIT