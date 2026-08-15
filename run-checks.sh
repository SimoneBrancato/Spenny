#!/bin/bash

# Quality Gates Script for Spenny Finance Backend
# Runs all pre-commit checks: ruff lint, ruff format, mypy type checking, and pytest

set -e  # Exit on first error

echo "🔍 Running Ruff linter..."
uv run ruff check .

echo ""
echo "🎨 Running Ruff formatter check..."
uv run ruff format --check .

echo ""
echo "📝 Running mypy type checks..."
uv run mypy app tests

echo ""
echo "✅ Running pytest test suite..."
uv run pytest -q

echo ""
echo "✨ All quality gates passed!"
