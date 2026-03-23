.env:	.env.example
	cp .env.example .env

all: .env
	sudo docker compose up --build

fclean:
	sudo docker stop $(sudo docker ps -q); sudo docker system prune -a --volumes -f

re: fclean all

.PHONY: all fclean re
