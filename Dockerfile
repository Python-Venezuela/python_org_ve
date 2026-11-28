# syntax=docker/dockerfile:1

# Python 3.14 sobre Debian 13 (trixie), la suite estable de ahora.
# El CSS se arma en la etapa styles, antes de runtime. Node no queda
# en la imagen que sirve el sitio.

FROM python:3.14-slim-trixie AS python-deps

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/app/.venv

RUN apt-get update --yes --quiet \
    && apt-get install --yes --quiet --no-install-recommends \
        build-essential \
        gettext \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Primero las dependencias, para que un cambio de código no las reinstale.
# `--group web` deja Django y Granian. `--no-dev` se salta el grupo de desarrollo.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-dev --no-install-project --group web

COPY . /app

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --group web

# Los catálogos ya están en el repo. Compilarlos aquí no pide secretos.
RUN msgfmt pyve_web/locale/es/LC_MESSAGES/django.po -o pyve_web/locale/es/LC_MESSAGES/django.mo \
    && msgfmt pyve_web/locale/en/LC_MESSAGES/django.po -o pyve_web/locale/en/LC_MESSAGES/django.mo

# Compila el CSS y el JS públicos. Node no se queda en la imagen final.
FROM node:22-slim AS styles

WORKDIR /app

COPY pyve_styles/package.json pyve_styles/yarn.lock pyve_styles/.yarnrc.yml pyve_styles/
RUN corepack enable && corepack yarn --cwd pyve_styles install --immutable

COPY pyve_styles/ pyve_styles/
COPY pyve_web/templates pyve_web/templates
COPY pyve_web/pyve_site pyve_web/pyve_site
COPY pyve_web/pyve_subscribers pyve_web/pyve_subscribers
COPY pyve_web/pyve_users pyve_web/pyve_users
RUN corepack yarn --cwd pyve_styles build

FROM python:3.14-slim-trixie AS runtime

RUN apt-get update --yes --quiet \
    && apt-get install --yes --quiet --no-install-recommends \
        libpq5 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 python_org_ve \
    && useradd --uid 1000 --gid python_org_ve --create-home --home-dir /home/python_org_ve python_org_ve

WORKDIR /app

COPY --from=python-deps --chown=python_org_ve:python_org_ve /app /app

# El CSS y el JS compilados salen de la etapa styles. collectstatic los lee del disco.
COPY --from=styles --chown=python_org_ve:python_org_ve /app/pyve_web/static/pyve_web/bundle /app/pyve_web/static/pyve_web/bundle

# Una sola imagen para los dos despliegues. El módulo de Django no se
# hornea aquí: Fly pone pyve_web.settings.dev y el Linode pone
# pyve_web.settings.prod. Si la variable no está, wsgi.py usa dev.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    HOME=/home/python_org_ve \
    PORT=8000

EXPOSE 8000

# Sin ENTRYPOINT. El release_command de Fly reemplaza el CMD y tiene que
# seguir siendo un `run_release` pelado, no argumentos de un wrapper.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD ["run_healthcheck"]

USER python_org_ve

CMD ["run_granian_wsgi_server_docker"]
