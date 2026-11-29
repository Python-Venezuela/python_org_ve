# syntax=docker/dockerfile:1

# Python 3.14 sobre Debian 13 (trixie), la suite estable de ahora.
# El CSS y el JS ya están en pyve_web/static/pyve_web/bundle. La imagen
# los copia con el resto del código. No hay una etapa de Node.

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

FROM python:3.14-slim-trixie AS runtime

RUN apt-get update --yes --quiet \
    && apt-get install --yes --quiet --no-install-recommends \
        libpq5 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 python_org_ve \
    && useradd --uid 1000 --gid python_org_ve --create-home --home-dir /home/python_org_ve python_org_ve

WORKDIR /app

COPY --from=python-deps --chown=python_org_ve:python_org_ve /app /app

# Una sola imagen para los dos despliegues. El módulo de Django no se
# hornea aquí: fly.dev.toml pone pyve_web.settings.dev y fly.prod.toml
# pone pyve_web.settings.prod. Si la variable no está, wsgi.py usa dev.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    HOME=/home/python_org_ve \
    CICD_PORT=8000

EXPOSE 8000

# Sin ENTRYPOINT. El CMD es Granian y queda como proceso principal.
# migrate y collectstatic no corren aquí: GitHub Actions llama a run_release.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD ["run_healthcheck"]

USER python_org_ve

CMD ["run_granian_wsgi_server_docker"]
