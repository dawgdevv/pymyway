# testcli

A CLI tool.

**Framework:** typer
**Why:** Type-hint-driven with minimal boilerplate — best editor support and fastest to extend as the tool grows.

## Setup

```bash
uv sync
uv run testcli hello World
```

## Test

```bash
uv run pytest
```



## Tooling


### Docker

A `Dockerfile` is included. Build and run:

```bash
docker build -t testcli .
docker run testcli hello World
```


### CI

A GitHub Actions workflow is at `.github/workflows/ci.yml`. It runs `uv sync`,
`ruff check`, and `pytest` on every push and pull request.


## AI packages

The following AI libraries are wired in under `src/testcli/ai_pkg/`:


- ****
  - __

- ****
  - __


Set the relevant API keys in your environment (e.g. `OPENAI_API_KEY`,
`ANTHROPIC_API_KEY`). Tests are monkeypatched so they run offline.
