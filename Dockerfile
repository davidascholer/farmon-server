FROM python:3.11

# Prevents Django from writing .pyc files to disk
ENV PYTHONDONOTWRITEBYTECODE=1
# Ensures that the python output i.e. the stdout and stderr streams are sent straight to terminal
ENV PYTHONUNBUFFERED=1

# Env vars
ENV DJANGO_SECRET_KEY='django-insecure-)m#16du^t*5xx8ef@g1d(1wrrmhf#c43+iaq2ylq*y*#1xx*&#'
ENV DEBUG=True

COPY ./data.sql /docker-entrypoint-initdb.d/data.sql

WORKDIR /app

RUN pip install --upgrade pip 

# Install application dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application files into the image
COPY . .

# Expose port 8000 on the container
EXPOSE 8000

CMD ["sh", "./docker-entrypoint.sh"]
