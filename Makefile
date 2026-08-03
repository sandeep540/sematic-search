COMPOSE := docker compose

.PHONY: help up up-build down down-v start stop restart build rebuild ps config \
	logs logs-ui logs-mcp logs-db db-shell ui-shell mcp-shell db-reset

help:
	@echo "Retail PLM Semantic Search commands"
	@echo "  make up          Start the stack"
	@echo "  make up-build    Build images and start the stack"
	@echo "  make down        Stop and remove containers"
	@echo "  make down-v      Stop containers and remove database volumes"
	@echo "  make build       Build all images"
	@echo "  make rebuild     Rebuild all images without cache"
	@echo "  make ps          Show service status"
	@echo "  make logs        Follow all service logs"
	@echo "  make logs-ui     Follow UI logs"
	@echo "  make logs-mcp    Follow MCP logs"
	@echo "  make logs-db     Follow PostgreSQL logs"
	@echo "  make config      Validate rendered Compose configuration"
	@echo "  make db-shell    Open a PostgreSQL shell"
	@echo "  make ui-shell    Open a shell in the UI container"
	@echo "  make mcp-shell   Open a shell in the MCP container"
	@echo "  make db-reset    Recreate database volume and initialize schema/data"

up:
	$(COMPOSE) up -d

up-build:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

down-v:
	$(COMPOSE) down -v

start:
	$(COMPOSE) start

stop:
	$(COMPOSE) stop

restart:
	$(COMPOSE) restart

build:
	$(COMPOSE) build

rebuild:
	$(COMPOSE) build --no-cache

ps:
	$(COMPOSE) ps

config:
	$(COMPOSE) config

logs:
	$(COMPOSE) logs -f

logs-ui:
	$(COMPOSE) logs -f ui

logs-mcp:
	$(COMPOSE) logs -f mcp-engine

logs-db:
	$(COMPOSE) logs -f postgres

db-shell:
	$(COMPOSE) exec postgres psql -U "$${POSTGRES_USER:-postgres}" -d "$${POSTGRES_DB:-semantic_search}"

ui-shell:
	$(COMPOSE) exec ui sh

mcp-shell:
	$(COMPOSE) exec mcp-engine sh

db-reset:
	$(COMPOSE) down -v
	$(COMPOSE) up -d postgres
