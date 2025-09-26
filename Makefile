start:
	sudo docker-compose up -d

stop:
	sudo docker-compose down

build:
	sudo docker-compose build --no-cache

exec:
	sudo docker-compose exec $(s) bash

logs:
	sudo docker-compose logs -f

restart: stop start

clean:
	sudo docker-compose down -v
	sudo docker system prune -f

status:
	sudo docker-compose ps

# === Django утилиты ===
makemigrations:
	sudo docker-compose exec web python manage.py makemigrations


migrate:
	sudo docker-compose exec web python manage.py migrate

createsuperuser:
	sudo docker-compose exec web python manage.py createsuperuser

test:
	sudo docker-compose exec web python manage.py test
