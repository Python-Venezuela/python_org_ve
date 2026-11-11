# Use a Python version compatible with pyproject.toml and uv.lock.
FROM python:3.15-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Add user that will be used in the container.
RUN useradd python_org_ve

# Port used by this container to serve HTTP.
EXPOSE 8054

# Set environment variables.
# 1. Force Python stdout and stderr streams to be unbuffered.
ENV PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

# Install system packages required by Wagtail and Django.
RUN apt-get update --yes --quiet && apt-get install --yes --quiet --no-install-recommends \
    build-essential \
    libpq-dev \
    libmariadb-dev \
    libjpeg62-turbo-dev \
    zlib1g-dev \
    libwebp-dev \
 && rm -rf /var/lib/apt/lists/*

# Use /app folder as a directory where the source code is stored.
WORKDIR /app

# Set this directory to be owned by the "python_org_ve" user. This Wagtail project
# uses SQLite, the folder needs to be owned by the user that
# will be writing to the database file.
RUN chown python_org_ve:python_org_ve /app

# Copy the source code of the project into the container.
COPY --chown=python_org_ve:python_org_ve . .

# Install the project and its default web dependencies from the lockfile.
RUN uv sync --locked --no-dev

# Use user "python_org_ve" to run the application.
USER python_org_ve

# Runtime command that executes when "docker run" is called, it does the
# following:
#   1. Collect static files using the runtime settings.
#   2. Migrate the database.
#   3. Start the application server.
# WARNING:
#   Migrating database at the same time as starting the server IS NOT THE BEST
#   PRACTICE. The database should be migrated manually or using the release
#   phase facilities of your hosting platform. This is used only so the
#   Wagtail instance can be started with a simple "docker run" command.
CMD ["sh", "-c", "set -e; python manage.py collectstatic --noinput; python manage.py migrate --noinput; exec run_wsgi_server_docker"]
