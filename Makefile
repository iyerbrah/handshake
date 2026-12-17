# One command for each job. Run from the repository root.
#   make setup   install both pieces (once)
#   make dev     run the service (:8000) and the desk (:5173) together; Ctrl+C stops both
#   make test    everything: contract checks, unit tests, eval, HTTP boundary test, browser test
#   make gen     regenerate both sides from contract/openapi.yaml after a contract change
#
# Written for the GNU Make 3.81 that ships with macOS: every recipe line is its own shell.

PYTHON ?= python3.12
VENV := service/.venv/bin

.PHONY: setup dev fixtures gen test test-service eval test-desk e2e

setup:
	test -d service/.venv || $(PYTHON) -m venv service/.venv
	$(VENV)/pip install --quiet -e 'service[dev]'
	cd desk && npm ci
	cd desk && npx playwright install chromium

# The service keeps its database in service/data/ (git-ignored). The desk reaches
# it through Vite's /api proxy, so no CORS setup is needed.
dev:
	@trap 'kill 0' INT TERM EXIT; \
	(cd service && .venv/bin/uvicorn app.main:app --port 8000) & \
	(cd desk && npm run dev -- --port 5173 --strictPort) & \
	wait

# The desk alone, on built-in copies of the sample results. No service needed.
fixtures:
	cd desk && npm run dev:fixtures

# Both generated files come from the contract. The tests below fail if either is stale.
gen:
	cd service && .venv/bin/datamodel-codegen
	cd desk && npm run gen:types

test: test-service eval test-desk e2e
	@echo "All checks passed."

# Includes the generated-models staleness test and the test against a real uvicorn.
test-service:
	cd service && .venv/bin/pytest -q

# Scores both samples against the hand-read ground truth in service/eval/expected.json.
# The filter hides one third-party deprecation notice that is not about this code.
eval:
	cd service && .venv/bin/python -W 'ignore:Using `httpx` with' eval/run_eval.py

# Generated-types staleness check, then unit tests, then a type check of everything.
test-desk:
	cd desk && npm test
	cd desk && npm run typecheck

# Starts its own service (:8001, new empty database) and desk (:5174).
e2e:
	cd desk && npm run test:e2e
