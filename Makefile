# FreshIQ - developer entry points
# Run `make help` for the list.

.PHONY: help setup profile clean-data features database sql analytics pipeline test lint format typecheck clean all
.DEFAULT_GOAL := help

PYTHON      := python3
export PYTHONPATH := src

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

setup:  ## Install runtime and development dependencies
	$(PYTHON) -m pip install -r requirements-dev.txt

profile:  ## Phase 1 - profile the raw source data
	$(PYTHON) scripts/01_profile_raw_data.py

clean-data:  ## Phase 2 - clean and enrich the raw source data
	$(PYTHON) scripts/02_clean_data.py

features:  ## Phase 3 - engineer business features
	$(PYTHON) scripts/03_engineer_features.py

database:  ## Phase 4 - build the analytical star schema
	$(PYTHON) scripts/04_build_database.py

sql:  ## Phase 5 - execute and verify every SQL query
	$(PYTHON) scripts/05_run_sql_queries.py

analytics:  ## Phase 6 - KPIs, figures and the Excel workbook
	$(PYTHON) scripts/06_run_analytics.py

pipeline: profile clean-data features database sql analytics  ## Run every pipeline stage in order

test:  ## Run the test suite
	$(PYTHON) -m pytest tests/

lint:  ## Static analysis
	$(PYTHON) -m ruff check src/ scripts/ tests/

format:  ## Auto-format
	$(PYTHON) -m black src/ scripts/ tests/

typecheck:  ## Type checking
	$(PYTHON) -m mypy src/

clean:  ## Remove caches and generated logs
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache .ruff_cache
	rm -f logs/*.log

all: lint test pipeline  ## Lint, test, then run the full pipeline
