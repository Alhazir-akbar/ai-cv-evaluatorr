.PHONY: help install setup init-db run-api run-worker run-all test clean docker-up docker-down docker-logs migrate backup

# Variables
PYTHON := venv/bin/python
PIP := venv/bin/pip
CELERY := venv/bin/celery
PYTEST := venv/bin/pytest
UVICORN := venv/bin/uvicorn

# Docker
DOCKER_COMPOSE := docker compose

# Colors for output
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

##@ General

help: ## Display this help message
	@echo "$(GREEN)CV Screening System - Makefile Commands$(NC)"
	@echo ""
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage:\n  make $(YELLOW)<target>$(NC)\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  $(YELLOW)%-20s$(NC) %s\n", $$1, $$2 } /^##@/ { printf "\n$(GREEN)%s$(NC)\n", substr($$0, 5) } ' $(MAKEFILE_LIST)

##@ Setup & Installation

install: ## Install Python dependencies
	@echo "$(GREEN)Installing dependencies...$(NC)"
	python3 -m venv venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "$(GREEN) Dependencies installed!$(NC)"

install-offline: ## Install from wheelhouse (offline/fast installation)
	@echo "$(GREEN)Installing from wheelhouse (offline mode)...$(NC)"
	@if [ ! -d "wheelhouse" ] || [ -z "$$(ls -A wheelhouse 2>/dev/null)" ]; then \
		echo "$(RED)❌ Wheelhouse not found or empty!$(NC)"; \
		echo "$(YELLOW)Run 'make download-wheels' first$(NC)"; \
		exit 1; \
	fi
	python3 -m venv venv
	$(PIP) install --upgrade pip
	$(PIP) install --no-index --find-links=wheelhouse -r requirements.txt
	@echo "$(GREEN) Dependencies installed from wheelhouse!$(NC)"

download-wheels: ## Download all dependencies to wheelhouse
	@echo "$(GREEN)Downloading dependencies to wheelhouse...$(NC)"
	@mkdir -p wheelhouse
	$(PIP) download -r requirements.txt -d wheelhouse/
	@echo "$(GREEN) All wheels downloaded to wheelhouse/$(NC)"
	@echo "$(YELLOW)Wheelhouse size:$(NC)"
	@du -sh wheelhouse/

update-wheels: ## Update wheelhouse with latest dependencies
	@echo "$(YELLOW)Updating wheelhouse...$(NC)"
	@rm -rf wheelhouse/*
	@make download-wheels

setup: install docker-up init-db ## Complete initial setup (install + docker + db)
	@echo "$(GREEN) Initial setup complete!$(NC)"
	@echo "$(YELLOW)Next steps:$(NC)"
	@echo "  1. Configure .env file with your API keys"
	@echo "  2. Run: make run-all"

init-project: ## Initialize project from scratch
	@echo "$(GREEN)🚀 Initializing CV Screening Project...$(NC)"
	@echo ""
	@echo "Step 1: Creating virtual environment..."
	python3 -m venv venv
	@echo "$(GREEN) Virtual environment created$(NC)"
	@echo ""
	@echo "Step 2: Installing dependencies..."
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "$(GREEN) Dependencies installed$(NC)"
	@echo ""
	@echo "Step 3: Creating .env file..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "$(GREEN) .env file created (please configure API keys)$(NC)"; \
	else \
		echo "$(YELLOW)  .env already exists, skipping...$(NC)"; \
	fi
	@echo ""
	@echo "Step 4: Creating data directories..."
	mkdir -p data/uploads data/logs data/chromadb data/reference_docs
	@echo "$(GREEN) Data directories created$(NC)"
	@echo ""
	@echo "Step 5: Starting Docker services..."
	$(DOCKER_COMPOSE) up -d postgres redis
	@echo "$(GREEN) Docker services started$(NC)"
	@echo ""
	@echo "Step 6: Waiting for database..."
	@sleep 5
	@echo "$(GREEN) Database ready$(NC)"
	@echo ""
	@echo "Step 7: Initializing database..."
	$(PYTHON) scripts/init_db.py
	@echo "$(GREEN) Database initialized$(NC)"
	@echo ""
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"
	@echo "$(GREEN) Project initialization complete!$(NC)"
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"
	@echo ""
	@echo "$(YELLOW)  IMPORTANT: Configure your .env file with:$(NC)"
	@echo "   - REPLICATE_API_TOKEN"
	@echo "   - OPENROUTER_API_KEY"
	@echo ""
	@echo "$(YELLOW)To start the system:$(NC)"
	@echo "   make run-all"

##@ Database

init-db: ## Initialize database schema
	@echo "$(GREEN)Initializing database...$(NC)"
	$(PYTHON) scripts/init_db.py
	@echo "$(GREEN) Database initialized!$(NC)"

reset-db: ## Reset database (drop all tables and recreate)
	@echo "$(YELLOW)  Resetting database (all data will be lost!)$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		$(DOCKER_COMPOSE) exec postgres psql -U cv_screening_user -d cv_screening -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"; \
		$(PYTHON) scripts/init_db.py; \
		echo "$(GREEN) Database reset complete!$(NC)"; \
	else \
		echo "$(RED)Cancelled.$(NC)"; \
	fi

backup-db: ## Backup database to file
	@echo "$(GREEN)Backing up database...$(NC)"
	@mkdir -p backups
	$(DOCKER_COMPOSE) exec postgres pg_dump -U cv_screening_user cv_screening > backups/backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN) Database backed up to backups/$(NC)"

restore-db: ## Restore database from latest backup
	@echo "$(YELLOW)Restoring database from latest backup...$(NC)"
	@LATEST=$$(ls -t backups/*.sql | head -1); \
	if [ -z "$$LATEST" ]; then \
		echo "$(RED)No backup files found!$(NC)"; \
		exit 1; \
	fi; \
	echo "Restoring from: $$LATEST"; \
	$(DOCKER_COMPOSE) exec -T postgres psql -U cv_screening_user cv_screening < $$LATEST
	@echo "$(GREEN) Database restored!$(NC)"

##@ Docker Services

docker-up: ## Start Docker services (PostgreSQL + Redis)
	@echo "$(GREEN)Starting Docker services...$(NC)"
	$(DOCKER_COMPOSE) up -d postgres redis
	@echo "$(GREEN) Docker services started!$(NC)"

docker-down: ## Stop Docker services
	@echo "$(YELLOW)Stopping Docker services...$(NC)"
	$(DOCKER_COMPOSE) down
	@echo "$(GREEN) Docker services stopped!$(NC)"

docker-restart: ## Restart Docker services
	@echo "$(YELLOW)Restarting Docker services...$(NC)"
	$(DOCKER_COMPOSE) restart postgres redis
	@echo "$(GREEN) Docker services restarted!$(NC)"

docker-logs: ## View Docker logs
	$(DOCKER_COMPOSE) logs -f

docker-status: ## Check Docker services status
	@echo "$(GREEN)Docker Services Status:$(NC)"
	$(DOCKER_COMPOSE) ps

docker-clean: ## Clean Docker volumes and containers
	@echo "$(RED)  Cleaning Docker (all data will be lost!)$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		$(DOCKER_COMPOSE) down -v; \
		echo "$(GREEN) Docker cleaned!$(NC)"; \
	else \
		echo "$(RED)Cancelled.$(NC)"; \
	fi

##@ Running Services

run-api: ## Run API server only
	@echo "$(GREEN)Starting API server...$(NC)"
	@echo "$(YELLOW)API will be available at: http://localhost:8000$(NC)"
	@echo "$(YELLOW)API docs at: http://localhost:8000/docs$(NC)"
	$(UVICORN) app.main:app --reload --host 0.0.0.0 --port 8000

run-worker: ## Run Celery worker only
	@echo "$(GREEN)Starting Celery worker...$(NC)"
	$(CELERY) -A app.workers.celery_app worker --loglevel=info --concurrency=2

run-all: ## Run API + Celery worker (in background)
	@echo "$(GREEN)Starting all services...$(NC)"
	@echo ""
	@echo "$(YELLOW)Starting API server in background...$(NC)"
	@nohup $(UVICORN) app.main:app --reload --host 0.0.0.0 --port 8000 > data/logs/api.log 2>&1 &
	@echo "API PID: $$!" > .api.pid
	@sleep 2
	@echo "$(GREEN) API started (PID: $$(cat .api.pid))$(NC)"
	@echo ""
	@echo "$(YELLOW)Starting Celery worker in background...$(NC)"
	@nohup $(CELERY) -A app.workers.celery_app worker --loglevel=info --concurrency=2 > data/logs/celery.log 2>&1 &
	@echo $$! > .celery.pid
	@sleep 2
	@echo "$(GREEN) Celery started (PID: $$(cat .celery.pid))$(NC)"
	@echo ""
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"
	@echo "$(GREEN) All services started!$(NC)"
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"
	@echo ""
	@echo "$(YELLOW)Services:$(NC)"
	@echo "  • API Server:     http://localhost:8000"
	@echo "  • API Docs:       http://localhost:8000/docs"
	@echo "  • Health Check:   http://localhost:8000/health"
	@echo ""
	@echo "$(YELLOW)Logs:$(NC)"
	@echo "  • API:    data/logs/api.log"
	@echo "  • Celery: data/logs/celery.log"
	@echo ""
	@echo "$(YELLOW)To stop:$(NC) make stop"

stop: ## Stop all running services
	@echo "$(YELLOW)Stopping services...$(NC)"
	@if [ -f .api.pid ]; then \
		kill $$(cat .api.pid) 2>/dev/null || true; \
		rm .api.pid; \
		echo "$(GREEN) API stopped$(NC)"; \
	fi
	@if [ -f .celery.pid ]; then \
		kill $$(cat .celery.pid) 2>/dev/null || true; \
		pkill -f "celery.*worker" 2>/dev/null || true; \
		rm .celery.pid; \
		echo "$(GREEN) Celery stopped$(NC)"; \
	fi
	@echo "$(GREEN) All services stopped!$(NC)"

restart: stop run-all ## Restart all services

status: ## Check status of all services
	@echo "$(GREEN)System Status:$(NC)"
	@echo ""
	@echo "$(YELLOW)Docker Services:$(NC)"
	@$(DOCKER_COMPOSE) ps
	@echo ""
	@echo "$(YELLOW)API Server:$(NC)"
	@if [ -f .api.pid ] && kill -0 $$(cat .api.pid) 2>/dev/null; then \
		echo "   Running (PID: $$(cat .api.pid))"; \
		curl -s http://localhost:8000/health | head -1 || echo "    API not responding"; \
	else \
		echo "  ❌ Not running"; \
	fi
	@echo ""
	@echo "$(YELLOW)Celery Worker:$(NC)"
	@if [ -f .celery.pid ] && kill -0 $$(cat .celery.pid) 2>/dev/null; then \
		echo "   Running (PID: $$(cat .celery.pid))"; \
	else \
		echo "  ❌ Not running"; \
	fi
	@echo ""
	@echo "$(YELLOW)Database Connection:$(NC)"
	@$(DOCKER_COMPOSE) exec postgres pg_isready -U cv_screening_user && echo "   PostgreSQL ready" || echo "  ❌ PostgreSQL not ready"
	@echo ""
	@echo "$(YELLOW)Redis Connection:$(NC)"
	@$(DOCKER_COMPOSE) exec redis redis-cli ping > /dev/null && echo "   Redis ready" || echo "  ❌ Redis not ready"

logs-api: ## Tail API logs
	tail -f data/logs/api.log

logs-celery: ## Tail Celery logs
	tail -f data/logs/celery.log

logs-all: ## Tail all logs
	tail -f data/logs/*.log

##@ Testing

test: ## Run all tests
	@echo "$(GREEN)Running tests...$(NC)"
	$(PYTEST) tests/ -v

test-upload: ## Run upload tests
	@echo "$(GREEN)Running upload tests...$(NC)"
	$(PYTEST) tests/test_upload.py -v

test-e2e: ## Run end-to-end test
	@echo "$(GREEN)Running end-to-end test...$(NC)"
	$(PYTHON) scripts/test_e2e.py

test-eval: ## Run evaluation test
	@echo "$(GREEN)Running evaluation test...$(NC)"
	$(PYTHON) scripts/simple_eval_test.py

test-duplicate: ## Test duplicate key fix
	@echo "$(GREEN)Testing duplicate key fix...$(NC)"
	$(PYTHON) scripts/test_duplicate_fix.py

test-real-cv: ## Test with real CV file
	@echo "$(GREEN)Testing with real CV...$(NC)"
	$(PYTHON) scripts/test_real_cv.py

test-api-keys: ## Test API keys configuration
	@echo "$(GREEN)Testing API keys...$(NC)"
	$(PYTHON) scripts/test_api_keys.py

test-all: test test-e2e test-eval ## Run all tests (unit + e2e + eval)

##@ Development

dev: docker-up ## Start development environment
	@echo "$(GREEN)Starting development environment...$(NC)"
	@echo ""
	@echo "Terminal 1: API Server"
	@echo "  make run-api"
	@echo ""
	@echo "Terminal 2: Celery Worker"
	@echo "  make run-worker"
	@echo ""
	@echo "Or run both in background:"
	@echo "  make run-all"

shell: ## Open Python shell with app context
	$(PYTHON) -i -c "from app.main import app; from app.db.database import SessionLocal; db = SessionLocal()"

db-shell: ## Open PostgreSQL shell
	$(DOCKER_COMPOSE) exec postgres psql -U cv_screening_user cv_screening

redis-shell: ## Open Redis CLI
	$(DOCKER_COMPOSE) exec redis redis-cli

lint: ## Run code linting
	@echo "$(GREEN)Running linter...$(NC)"
	$(PYTHON) -m flake8 app/ --max-line-length=120 --ignore=E402,F401

format: ## Format code with black
	@echo "$(GREEN)Formatting code...$(NC)"
	$(PYTHON) -m black app/ tests/ scripts/

##@ Maintenance

clean: ## Clean temporary files and cache
	@echo "$(GREEN)Cleaning temporary files...$(NC)"
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name ".DS_Store" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -f .api.pid .celery.pid
	@echo "$(GREEN) Cleaned!$(NC)"

clean-data: ## Clean uploaded files and logs (keep database)
	@echo "$(RED)  This will delete all uploaded files and logs!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		rm -rf data/uploads/* data/logs/* data/chromadb/*; \
		echo "$(GREEN) Data cleaned!$(NC)"; \
	else \
		echo "$(RED)Cancelled.$(NC)"; \
	fi

clean-all: clean clean-data docker-clean ## Clean everything (files + data + docker)

update: ## Update dependencies
	@echo "$(GREEN)Updating dependencies...$(NC)"
	$(PIP) install --upgrade pip
	$(PIP) install --upgrade -r requirements.txt
	@echo "$(GREEN) Dependencies updated!$(NC)"

##@ Information

info: ## Show project information
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"
	@echo "$(GREEN)     CV Screening System - Project Info$(NC)"
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"
	@echo ""
	@echo "$(YELLOW)Project:$(NC)       CV Screening Automation"
	@echo "$(YELLOW)Version:$(NC)       1.0.0"
	@echo "$(YELLOW)Python:$(NC)        $$(python3 --version)"
	@echo "$(YELLOW)Virtualenv:$(NC)    venv/"
	@echo ""
	@echo "$(YELLOW)Directories:$(NC)"
	@echo "  • Source:        app/"
	@echo "  • Tests:         tests/"
	@echo "  • Scripts:       scripts/"
	@echo "  • Data:          data/"
	@echo "  • Documentation: docs/"
	@echo ""
	@echo "$(YELLOW)Services:$(NC)"
	@echo "  • API:           http://localhost:8000"
	@echo "  • Docs:          http://localhost:8000/docs"
	@echo "  • PostgreSQL:    localhost:5432"
	@echo "  • Redis:         localhost:6379"
	@echo ""
	@echo "$(YELLOW)Key Files:$(NC)"
	@echo "  • .env           - Environment configuration"
	@echo "  • Makefile       - This file"
	@echo "  • docker-compose.yml - Docker services"
	@echo "  • requirements.txt - Python dependencies"

check: ## Check system requirements
	@echo "$(GREEN)Checking system requirements...$(NC)"
	@echo ""
	@command -v python3 >/dev/null 2>&1 && echo " Python3 installed" || echo "❌ Python3 not found"
	@command -v docker >/dev/null 2>&1 && echo " Docker installed" || echo "❌ Docker not found"
	@command -v docker compose >/dev/null 2>&1 && echo " Docker Compose installed" || echo "❌ Docker Compose not found"
	@[ -f .env ] && echo " .env file exists" || echo "  .env file not found"
	@[ -d venv ] && echo " Virtual environment exists" || echo "  Virtual environment not found"
	@echo ""
	@if [ -f .env ] && [ -d venv ]; then \
		echo "$(GREEN) System ready!$(NC)"; \
	else \
		echo "$(YELLOW)  Run 'make init-project' to set up$(NC)"; \
	fi

##@ Quick Commands

quick-start: init-project run-all ## Complete setup and start (one command!)
	@echo ""
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"
	@echo "$(GREEN)🎉 System is ready!$(NC)"
	@echo "$(GREEN)═══════════════════════════════════════════════$(NC)"

demo: ## Run complete demo (setup + test)
	@echo "$(GREEN)Running complete demo...$(NC)"
	@make -s init-project
	@make -s run-all
	@sleep 5
	@make -s test-e2e
