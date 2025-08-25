release: python manage.py collectstatic --settings=socketshock_server_project.settings.prod
release: python manage.py migrate --settings=socketshock_server_project.settings.prod
web: gunicorn socketshock_server_project.wsgi