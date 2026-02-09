COMPOSE_FILE := docker-compose.yml
DEBUG_COMPOSE_FILE := docker-compose-debug.yml
VOLUMES := db_data app_data

SHARED_NETWORK := shared-net
.DEFAULT_GOAL := up
SHARED_NETWORK_EXTERNAL ?= false
SHARED_NETWORK_NAME ?= $(SHARED_NETWORK)


.PHONY: up up-debug up-debug-shared \
        down down-debug down-debug-shared \
        clean clean-debug restart restart-debug init-volumes \
        compose-up compose-down \
        ensure-shared-network

up: COMPOSE_FILE := docker-compose.yml
up: init-volumes compose-up

up-debug: COMPOSE_FILE := docker-compose-debug.yml
up-debug: init-volumes compose-up

up-debug-shared: COMPOSE_FILE := $(DEBUG_COMPOSE_FILE)
up-debug-shared: SHARED_NETWORK_EXTERNAL := true
up-debug-shared: SHARED_NETWORK_NAME := $(SHARED_NETWORK)
up-debug-shared: ensure-shared-network init-volumes compose-up

down: COMPOSE_FILE := docker-compose.yml
down: compose-down

down-debug: COMPOSE_FILE := docker-compose-debug.yml
down-debug: compose-down

down-debug-shared: COMPOSE_FILE := $(DEBUG_COMPOSE_FILE)
down-debug-shared: SHARED_NETWORK_EXTERNAL := true
down-debug-shared: SHARED_NETWORK_NAME := $(SHARED_NETWORK)
down-debug-shared: compose-down

compose-up:
	@echo "Starting Docker Compose with $(COMPOSE_FILE)..."
	@echo "Shared network external: $(SHARED_NETWORK_EXTERNAL), name: $(SHARED_NETWORK_NAME)"
	SHARED_NETWORK_EXTERNAL=$(SHARED_NETWORK_EXTERNAL) SHARED_NETWORK_NAME=$(SHARED_NETWORK_NAME) \
	docker-compose -f $(COMPOSE_FILE) up -d

compose-down:
	@echo "Stopping Docker Compose with $(COMPOSE_FILE)..."
	SHARED_NETWORK_EXTERNAL=$(SHARED_NETWORK_EXTERNAL) SHARED_NETWORK_NAME=$(SHARED_NETWORK_NAME) \
	docker-compose -f $(COMPOSE_FILE) down

init-volumes:
	@echo "Creating and initializing volumes..."
	@for volume in $(VOLUMES); do \
		docker volume create $$volume; \
		docker run --rm -v $$volume:/data alpine sh -c "mkdir -p /data && echo Initialized volume $$volume"; \
	done

ensure-shared-network:
	@echo "Checking shared network '$(SHARED_NETWORK)'..."
	@if docker network inspect $(SHARED_NETWORK) >/dev/null 2>&1; then \
		echo "Shared network '$(SHARED_NETWORK)' already exists."; \
	else \
		echo "Shared network '$(SHARED_NETWORK)' not found. Creating..."; \
		docker network create $(SHARED_NETWORK); \
	fi

clean-volumes:
	@echo "Removing volumes..."
	@for volume in $(VOLUMES); do \
		docker volume rm $$volume || true; \
	done

clean: down clean-volumes
	@echo "All services and volumes have been cleaned (prod)."

clean-debug: down-debug clean-volumes
	@echo "All services and volumes have been cleaned (debug)."

restart: down up
	@echo "Services have been restarted (prod)."

restart-debug: down-debug up-debug
	@echo "Services have been restarted (debug)."