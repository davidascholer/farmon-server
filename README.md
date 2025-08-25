# TLDR
- To run:
    - cd into the main project folder (with Dockerfile and docker-compose)
    - `docker compose up`
        - HTTP port: 8000
        - SMTP port: 8001
- To run locally w out Docker, see the `test.sh` file.

# Authentication
- The authentication of this project consist of 3 apps:
    1. `core`
        - A custom user model that adds other profile columns. This would ideally be in a separate table but is required for this production server's architecture.
    2. `smtp` (MFA)
        - Handles email actions including general requests and authentication that requires email services.

## MFA and SMTP
### About
- Creates a DB with 4 columns:
- `email`
    - The requests create the other 3 columns based on `email`
    - Writes over duplicate email addresses. Will recreate a new auth every time.
- `token`
    - Creates or replaces a `token` (unique 30-digit token) 
- `code`
    - Creates or replaces a `code` (random 6-digit code)
- `created_at`
    - Creates a `created_at` field of the current date/time.
    - Checks for 15 minutes. Then, a new request needs to be made.
- 4 post endpoint
    1. `/smtp/send_mfa_token`
    - Sends an email with a token
        - Should send email when a user:
            - Creates an account
            - Requests their deactivated account to be activated
    2. `/smtp/send_mfa_code`
    - Sends an email with a six digit code
        - Should receive a request when a user:
            - Wants to reset their password
            - Sets up multi-factor authentication
    3. `/smtp/activate_user`
    - Receives a `token` from the request.
    - Immediately looks up the email by the arg `token`
    - Set the user with the email to `is_active = True`
    4. `/smtp/reset_password`
    - Receives a `code`, `email`, and `password` from the request.
    - Looks up the user by email and checks that the token matches.
    - Set the password to the new password.

### Testing
- For testing, use: `docker run --rm -it -p 3000:80 -p 2525:25 rnwood/smtp4dev`

# Caching and Background Tasks (optional)
- We use Redis for the cache as well as the background tasks.
- We use Celery to run the Redis background tasks.

## Install and Configure
- Run Redis in Docker container: `docker run -d -p 6379:6379 redis`
- Run a Celery worker: `celery -A test_auth_app worker --loglevel=info`
- Install dependencies:
    - `pip install redis`
    - `pip install celery`
- Edit files:
    - Uncomment `app/celery.py` file
    - Uncomment celery refereneces`docker-compose.yml` file
    - Uncomment celery line from `app/__init__.py` file
    - Uncomment `#caching start` to `#caching end` in `settings.py` and edit, if needed.
    - Uncomment redis refereneces`docker-compose.yml` file

## Background Tasks
- TODO: Finish background task instructions

## Caching 
- Function based views
    - Use the django.views.decorators.cache.cache_page decorator
    - e.g.
    ```
    from django.views.decorators.cache import cache_page

    @cache_page(5 * 60) # 5 minutes
    def get(self, request):
        ...
    ```
- Class based views
    - Use the django.views.decorators.cache.cache_page decorator
    - Use the django.utils.decorators.method_decorator decorator around the cache_page decorator
    - e.g.
    ```
    from django.views.decorators.cache import cache_page
    from django.utils.decorators import method_decorator

    Class SomeView(APIView):
        @method_decorator(cache_page(5 * 60)) # 5 minutes
        def get(self, request):
            ...
    ```

# Docker

## About
- Run a docker container to run a single service.
- Run docker compose to run the complete environment.
- If using mysql, make sure to stop mysql on your computer before running it in Docker

## Run
- Build and run
    - Build the image
        - `docker build -t docker_image_name /dir/to/dockerfile` 
        - copy/paste `docker build -t test_auth_app_image .`
    - Run the container
        - `docker run --name docker_container_name -p {port}:{containers-port} docker_image_name`
        - add `-d` (detached) to run in background
        - copy/paste `docker run --name test_auth_app_container -p 8000:8001 test_auth_app_image`
- View
    - View the images
        - `docker image ls`
    - View containers
        - `docker ps -a`
- Stop and remove
    - Stop the container
        - `docker stop {CONTAINER ID}`
        - copy/paste `docker stop test_auth_app_container`
    - Remove an image
        - `docker image rm {IMAGE ID}`
    - Remove the container
        - `docker rm {CONTAINER ID}`
        - copy/paste `docker rm test_auth_app_container`

## Docker Compose
- Run:
    - `docker compose up --build`
        - Build ensures the latest code is in the `web` container
    - `docker compose up -d --build`
        - Use `-d` to run in background
    - `docker compose logs {service-name}`
        - To see logs from a particular service e.g. `tests`
- Run a command in a running container
    - `docker compose run {app-name} {command}`
    - E.g. to run bash inside the `web` app:
        - `docker compose run web bash`
    - E.g. to populate the db inside the `web` app:
        - `docker compose run web python manage.py seed_file`
- Shut everything down
    - `docker compose down`

## helpful scripts
- Find a running instance and kill it
    - Find the process id (PID)
        - `sudo lsof -i :{port}`
    - Kill the process`
        - `sudo kill {PID}`
- Enter shell of running container
    - `docker exec -it <mycontainer> sh`
    - i = interactive
    - t = allow pseudocode
- Delete everything
    - `docker system prune --force --volumes`

# Postgres
## Heroku
- This app connects to a Heroku postgres instance
- Heroku creates a non-super user via the following command:
'''
CREATE ROLE user_name;
ALTER ROLE user_name WITH LOGIN PASSWORD 'password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE database_name OWNER user_name;
REVOKE ALL ON DATABASE database_name FROM PUBLIC;
GRANT CONNECT ON DATABASE database_name TO user_name;
GRANT ALL ON DATABASE database_name TO user_name;
'''
- Connecting to Heroku requires SSL
- Useful commands:
    - `heroku pg:info`
        - use `-a app` to specify the app if not in the current git repo
    - `heroku pg:psql db`
        - omit `db` to use the default db
    - `heroku pg:pull DATABASE_URL mylocaldb --app example-app`
    - `heroku pg:push mylocaldb DATABASE_URL --app example-app`
    - `heroku pg:ps`