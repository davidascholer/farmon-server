#!/bin/bash
# For new projects, make sure all of the following files end in .dev or .prod:
# ./manage.py
# ./pytest.ini
# ./project_folder/wsgi.py
# ./project_folder/celery.py
# ./project_folder/asgi.py

read -p "set project to (dev) or (prod): " mode

project_folder="socketshock_server_project"

if [  "$mode" = "dev" ]; then
    sed -i '' "s/$project_folder.settings.prod/$project_folder.settings.dev/g" ./$project_folder/wsgi.py
    sed -i '' "s/$project_folder.settings.prod/$project_folder.settings.dev/g" ./$project_folder/celery.py
    sed -i '' "s/$project_folder.settings.prod/$project_folder.settings.dev/g" ./$project_folder/asgi.py
    sed -i '' "s/$project_folder.settings.prod/$project_folder.settings.dev/g" ./pytest.ini
    sed -i '' "s/$project_folder.settings.prod/$project_folder.settings.dev/g" ./manage.py

elif [ "$mode" = "prod"  ]; then 
    sed -i '' "s/$project_folder.settings.dev/$project_folder.settings.prod/g" ./$project_folder/wsgi.py
    sed -i '' "s/$project_folder.settings.dev/$project_folder.settings.prod/g" ./$project_folder/celery.py
    sed -i '' "s/$project_folder.settings.dev/$project_folder.settings.prod/g" ./$project_folder/asgi.py
    sed -i '' "s/$project_folder.settings.dev/$project_folder.settings.prod/g" ./pytest.ini
    sed -i '' "s/$project_folder.settings.dev/$project_folder.settings.prod/g" ./manage.py

else
    echo "either 'dev' or 'prod'"
fi
