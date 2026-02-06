.PHONY: api agent web test lint compose-up compose-node-up compose-check perf-seed perf-bench release-check release-bump release-notes release-prepare

api:
	cd apps/control-api && uvicorn app.main:app --reload --port 8000

agent:
	cd apps/node-agent && uvicorn agent.main:app --reload --port 8100

web:
	npm run dev:web

test:
	cd apps/control-api && pytest
	cd apps/node-agent && pytest
	npm run test:web

lint:
	cd apps/control-api && ruff check app tests
	cd apps/node-agent && ruff check agent tests
	npm run lint:web

compose-up:
	docker compose -f deploy/compose/control-plane.yml up --build

compose-node-up:
	docker compose -f deploy/compose/node.yml up --build

compose-check:
	bash ./scripts/check-compose.sh

perf-seed:
	cd apps/control-api && python3 scripts/seed_users.py --count 10000 --reset-prefix

perf-bench:
	cd apps/control-api && python3 scripts/benchmark_users_list.py --requests 200 --warmup 20 --threshold-ms 300

release-check:
	python3 scripts/release_manager.py check

release-bump:
	python3 scripts/release_manager.py bump --version $(VERSION)

release-notes:
	python3 scripts/release_manager.py notes --version $(VERSION)

release-prepare:
	python3 scripts/release_manager.py prepare --version $(VERSION)
