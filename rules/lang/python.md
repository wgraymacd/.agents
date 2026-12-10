---
paths:
  - "**/*.py"
  - "**/*.pyi"
  - "**/pyproject.toml"
  - "**/requirements*.txt"
---
# Python (read only when touching Python)
- Use the project's virtualenv/uv/poetry; never `pip install` into system Python.
- Format with the project's configured tool (ruff/black); type-hint public functions.
- Run tests with `pytest -q` from the project root.

