source ../testtt-venv/bin/activate
python manage.py makemigrations --settings=socketshock_server_project.settings.dev
python manage.py migrate --settings=socketshock_server_project.settings.dev
python manage.py runserver --settings=socketshock_server_project.settings.dev
