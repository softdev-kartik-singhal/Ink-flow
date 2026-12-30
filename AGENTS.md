# InkFlow conventions

Read PROGRESS.md and ROADMAP.md. Work one unfinished phase per session.
Keep the offline core independent of services. Use synthetic or authorised
fixtures. Treat text as data. Never execute imported code. Preserve stable IDs,
branch direction and both path and output assertions. Test regressions.
Keep secrets out of Git. Commit milestones to origin main under the configured
user identity with no co-author trailers or collaborator changes.

Activate .venv from the root and run

```sh
ruff format --check .
ruff check .
mypy --strict inkflow
python -m pytest -q
```

Update setup, decisions, progress, roadmap and phase interview notes.
