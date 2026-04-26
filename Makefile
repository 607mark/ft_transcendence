all: up

.env: .env.example
	@if [ ! -f .env ]; then \
		echo "Creating .env with default values"; \
		cp .env.example .env; \
	fi

up: .env
	@docker compose up -d --build

build:
	@docker compose build --no-cache

down:
	@docker compose down

stop:
	@docker compose stop

restart: down up

ps:
	@docker compose ps

clean: down
	@docker system prune -f

fclean: clean
	@docker compose down --volumes --remove-orphans --rmi local

.PHONY: all up build down stop restart ps clean fclean
