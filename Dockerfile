# Build the public CSS and JS. Node does not stay in the runtime image.
FROM node:22-slim AS styles

WORKDIR /app

COPY pyve_styles/package.json pyve_styles/yarn.lock pyve_styles/.yarnrc.yml pyve_styles/
COPY pyve_styles/.yarn/releases/yarn-4.19.0.cjs pyve_styles/.yarn/releases/yarn-4.19.0.cjs
RUN node pyve_styles/.yarn/releases/yarn-4.19.0.cjs --cwd pyve_styles install --immutable

COPY pyve_styles/ pyve_styles/
COPY pyve_web/templates pyve_web/templates
COPY pyve_web/pyve_site pyve_web/pyve_site
COPY pyve_web/pyve_subscribers pyve_web/pyve_subscribers
COPY pyve_web/pyve_users pyve_web/pyve_users
RUN node pyve_styles/.yarn/releases/yarn-4.19.0.cjs --cwd pyve_styles build

# Use a Python version compatible with pyproject.toml and uv.lock.
FROM python:3.15-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Add the application user and its home for Gunicorn's control socket.
RUN useradd --create-home python_org_ve

# Port used by this container to serve HTTP.
EXPOSE 8000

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

# The compiled stylesheet and script are produced in the styles stage. collectstatic reads them from disk.
COPY --from=styles --chown=python_org_ve:python_org_ve /app/pyve_web/static/pyve_web/bundle /app/pyve_web/static/pyve_web/bundle

# Use user "python_org_ve" to run the application.
USER python_org_ve

# Start the application server when the container runs.
CMD ["run_wsgi_server_docker"]
