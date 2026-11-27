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

# Install system packages required by Wagtail, Django, and the Tailwind CLI download.
RUN apt-get update --yes --quiet && apt-get install --yes --quiet --no-install-recommends \
    build-essential \
    ca-certificates \
    curl \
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

# Compile the public stylesheet with the Tailwind standalone CLI.
# Node is not installed in this image. The CLI is removed after the build;
# collectstatic publishes the CSS file that this step writes.
ARG TAILWIND_VERSION=4.3.5
RUN arch="$(dpkg --print-architecture)" \
 && case "$arch" in \
      amd64) tw_arch="x64" ;; \
      arm64) tw_arch="arm64" ;; \
      *) echo "unsupported architecture: $arch" && exit 1 ;; \
    esac \
 && curl -fsSL -o /tmp/tailwindcss \
      "https://github.com/tailwindlabs/tailwindcss/releases/download/v${TAILWIND_VERSION}/tailwindcss-linux-${tw_arch}" \
 && chmod +x /tmp/tailwindcss \
 && /tmp/tailwindcss --input /app/tailwind/input.css --output /app/pyve_web/static/pyve_web/css/pyve_web.css --minify \
 && chown python_org_ve:python_org_ve /app/pyve_web/static/pyve_web/css/pyve_web.css \
 && rm /tmp/tailwindcss

# Use user "python_org_ve" to run the application.
USER python_org_ve

# Start the application server when the container runs.
CMD ["run_wsgi_server_docker"]
