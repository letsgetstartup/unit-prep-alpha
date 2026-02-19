# Contributing

Thanks for your interest in contributing to Unit Prep Alpha.

## Development setup

Prerequisites:
- Python 3.13+ (recommended) or Python 3.12+
- `make`

Setup:

```bash
make setup
make dev
```

Run checks:

```bash
make lint
make format
make typecheck
make test
```

## Project structure

Backend lives in `backend/` and the frontend is served from `backend/app/static/`.

## Code style

- Run `make format` before opening a PR.
- Keep changes focused and well-scoped.
- Avoid introducing new dependencies unless necessary.

## Pull requests

- Describe **why** the change is needed and how it was tested.
- Include screenshots for UI changes (mobile-first).
- Add tests for new backend endpoints or domain logic.

## Safety and disclaimers

This app is training-oriented, safety-first, and must not include:
- classified or confidential content
- instructions that encourage high-risk water training (breath-hold/apnea/underwater challenges)
- claims of guaranteeing selection outcomes

