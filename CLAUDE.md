# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

saga-python is a Python project built on the [Restate SDK](https://docs.restate.dev/develop/python/services) for implementing saga patterns with durable workflows.

## Environment

Python environment is managed with conda. Activate before running anything:

```
conda activate dev
```

## Commands

```
pip install -e ".[dev]"        # install project + dev deps
hypercorn app.main:api --bind 0.0.0.0:9080   # run the server
pytest                         # run tests
ruff check .                   # lint
```

Restate deployment registration (after server is running):
```
restate deployments register http://localhost:9080/restate/v1
```

## Architecture

- `app/main.py` — FastAPI app with Restate mounted at `/restate/v1`
- `app/services/` — Restate service handlers

## Restate SDK Reference

- Docs: https://docs.restate.dev/develop/python/services
- SDK package: `restate_sdk[serde]`
- Requires Python 3.11+
