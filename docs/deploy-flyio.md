# Staging en Fly.io

El sitio público sigue en el Linode `172.235.149.136`, detrás de Caddy y Granian. Fly.io es un staging aparte, para la rama `dev`. No usa Caddy. El hostname público de ese staging es `dev.python.org.ve`. `python-org-ve.fly.dev` queda como respaldo mientras el DNS no apunte a Fly.

La región primaria es `mia` (Miami). Es la región de Fly más cercana a Venezuela. `iad` (Ashburn) sirve si Miami no tiene capacidad: cambia `primary_region` en `fly.dev.toml` o en `fly.prod.toml` y vuelve a desplegar ese archivo.

La imagen no sube estáticos durante `docker build`. No hay credenciales de Spaces en el build. En cada deploy, Fly ejecuta `run_release` (migraciones y `collectstatic`) en una máquina temporal que sí tiene los secretos, y solo después arranca `run_granian_wsgi_server_docker`. Los dos leen `DJANGO_SETTINGS_MODULE` del entorno. El comando no cambia.

Hay una sola imagen y dos apps de Fly. `fly.dev.toml` es la de desarrollo (`python-org-ve`, `pyve_web.settings.dev`, secretos `DEV_*`). `fly.prod.toml` es la de producción (`python-org-ve-prod`, `pyve_web.settings.prod`, secretos `PROD_*`). No hay `fly.toml`: hay que pasar `--config`, así un deploy no elige la app por accidente. `DJANGO_DEBUG=false` en la app de desarrollo deja el almacenamiento en Spaces. Con debug encendido, `collectstatic` escribiría en el disco de la máquina y se perdería. El sitio público sigue en el Linode hasta que se decida el corte.

## Secreto de GitHub

El workflow `.github/workflows/fly-staging.yml` despliega al hacer push a `dev`, y también con `workflow_dispatch`. No tiene un disparador para `main` y el job termina si la ref no es `refs/heads/dev`. El workflow solo lee el repositorio: no crea commits ni cambia el autor.

Crea un token de deploy y guárdalo como secreto del repositorio. El nombre del secreto es `FLY_API_TOKEN`. No lo pongas en el repositorio.

```bash
fly auth login
fly tokens create deploy -a python-org-ve
gh secret set FLY_API_TOKEN --repo Python-Venezuela/python_org_ve
```

`fly tokens create deploy` imprime el token. Pégalo cuando `gh secret set` lo pida, o redirige la salida si el comando imprime solo el token.

## Primera vez en Fly

En esta máquina no había `FLY_API_TOKEN`, así que el staging no se desplegó. Estos son los comandos para obtener `https://python-org-ve.fly.dev` y, después del DNS, `https://dev.python.org.ve`.

```bash
fly auth login
fly apps create python-org-ve
```

Si prefieres el asistente y ya estás en un checkout que tiene `fly.dev.toml`:

```bash
fly launch --no-deploy --copy-config --config fly.dev.toml --name python-org-ve --region mia --yes
```

`--copy-config` conserva `fly.dev.toml`. Si la app `python-org-ve` ya existe por el intento anterior, no hace falta crearla otra vez.

### Base de datos

El staging usa `pyve_web.settings.dev`, así que la base se lee de `DEV_DATABASE_URL` (con SSL). Tiene que ser una base de staging, no la de producción del Linode.

Fly Postgres:

```bash
fly postgres create --name python-org-ve-db --region mia
fly postgres attach --app python-org-ve python-org-ve-db
```

`attach` inyecta `DATABASE_URL`. Este proyecto no lee esa variable. Copia la cadena a `DEV_DATABASE_URL`.

Postgres externo (DigitalOcean u otro): usa su cadena de conexión como `DEV_DATABASE_URL`. Tiene que aceptar SSL, porque el ajuste de desarrollo lo exige.

### Secretos de la app

Solo los nombres. Los valores se ponen en Fly, nunca en git. Deben ser recursos de staging (otra base, otro bucket de Spaces), no los de producción.

```bash
fly secrets set --app python-org-ve \
  DEV_SECRET_KEY= \
  DEV_DATABASE_URL= \
  DEV_AWS_BUCKET= \
  DEV_AWS_ACCESS_KEY_ID= \
  DEV_AWS_SECRET_ACCESS_KEY= \
  DEV_AWS_ENDPOINT_URL= \
  PYVE_FROM_EMAIL= \
  EMAIL_HOST= \
  EMAIL_PORT= \
  EMAIL_HOST_USER= \
  EMAIL_HOST_PASSWORD= \
  DJANGO_ADMIN_URL_PATH= \
  WAGTAIL_ADMIN_URL_PATH= \
  DEV_BASIC_AUTH_USER= \
  DEV_BASIC_AUTH_PASSWORD=
```

`DEV_BASIC_AUTH_USER` y `DEV_BASIC_AUTH_PASSWORD` cierran el sitio de desarrollo con una contraseña HTTP. El navegador la pide antes de mostrar cualquier página. `/healthz/` sigue abierto para que la sonda de Fly no falle. Si esas dos variables no están, el sitio queda abierto: así el checkout local no pide contraseña. La producción no usa este middleware.

`fly.dev.toml` ya define, sin ser secretos, `DJANGO_SETTINGS_MODULE=pyve_web.settings.dev`, `DJANGO_DEBUG=false`, `ALLOWED_HOSTS=dev.python.org.ve`, `CSRF_TRUSTED_ORIGINS=https://dev.python.org.ve` y `WAGTAILADMIN_BASE_URL=https://dev.python.org.ve`. Fly añade `FLY_APP_NAME`, y con eso la app también acepta `https://python-org-ve.fly.dev`. El correo de este módulo se imprime en la consola, no sale por SMTP.

### Deploy

```bash
fly deploy --config fly.dev.toml --ha=false
```

`--ha=false` deja una sola máquina, que es lo que busca el workflow. Con `min_machines_running = 0` la máquina puede apagarse sin tráfico y volver a arrancar en la siguiente petición.

Cuando el secreto `FLY_API_TOKEN` existe, un push a `dev` hace el mismo deploy. Un push a `main` no lo hace. El workflow pasa `--config fly.dev.toml`, así que no puede desplegar la app de producción.

## Producción en Fly, cuando toque

No la despliegues ahora. El archivo `fly.prod.toml` y el workflow `.github/workflows/fly-production.yml` quedan listos. El workflow no tiene disparador de push: solo corre si alguien lo lanza a mano, y usa el secreto `FLY_API_TOKEN_PROD`, distinto del de staging. Una máquina se queda encendida (`min_machines_running = 1`). El hostname público previsto es `www.python.org.ve`. `python-org-ve-prod.fly.dev` queda como respaldo.

Cuando decidas crear la app, sin cambiar DNS:

```bash
fly apps create python-org-ve-prod
fly tokens create deploy -a python-org-ve-prod
gh secret set FLY_API_TOKEN_PROD --repo Python-Venezuela/python_org_ve
fly secrets set --app python-org-ve-prod \
  PROD_SECRET_KEY= \
  PROD_DATABASE_URL= \
  PROD_AWS_BUCKET= \
  PROD_AWS_ACCESS_KEY_ID= \
  PROD_AWS_SECRET_ACCESS_KEY= \
  PROD_AWS_ENDPOINT_URL= \
  PYVE_FROM_EMAIL= \
  EMAIL_HOST= \
  EMAIL_PORT= \
  EMAIL_HOST_USER= \
  EMAIL_HOST_PASSWORD= \
  DJANGO_ADMIN_URL_PATH= \
  WAGTAIL_ADMIN_URL_PATH=
fly deploy --config fly.prod.toml --ha=false
```

`PROD_DATABASE_URL` tiene que ser la base de producción, no la de staging. Hasta el corte, el Linode sigue sirviendo `www.python.org.ve`.

## dev.python.org.ve

Hoy `dev.python.org.ve` ya resuelve, pero no a Fly. Es un registro `A` al Linode `172.235.149.136`. Caddy responde ahí con el texto `DEV Python.Org.Ve -> To infinity, and beyonnd!`. No es el sitio Wagtail. `www` sigue siendo otro registro `A` al mismo Linode y no hay que tocarlo para el staging.

El registro se cambia en el DNS Manager de Linode, en la zona `python.org.ve`. Los nameservers son `ns1.linode.com` a `ns5.linode.com`. En NIC.ve no hay nada que cambiar para este subdominio.

Sustituye el `A` actual. No dejes el `A` y un `CNAME` a la vez.

Preferido, por ser un subdominio:

```text
dev.python.org.ve.    CNAME    python-org-ve.fly.dev.
```

Alternativa: registros `A` y `AAAA` a las IPs dedicadas que muestra `fly ips list`.

Certificado:

```bash
fly certs add dev.python.org.ve
```

Opcional, para emitir el certificado antes de cambiar el `CNAME` de `dev`:

```text
_acme-challenge.dev.python.org.ve.    CNAME    python-org-ve.fly.dev.
```

Si `fly certs add` imprime otro destino para ese `CNAME`, usa el que imprime el comando.

Comprueba con `dig dev.python.org.ve` y abre `https://dev.python.org.ve/healthz/`.

## DNS MIGRATION CHECKLIST

Esto es para más adelante, cuando se decida mover el sitio público. No está hecho. No cambia el apex ni `www`.

1. Bajar el TTL de `www` (hoy 86400) y de `dev` (hoy 86400) un día antes. El `A` del apex ya está en 120.
2. `fly certs add python.org.ve`
3. `fly certs add www.python.org.ve`
4. El apex no puede ser un `CNAME`. Asigna una IPv4 dedicada si hace falta (`fly ips allocate-v4 --app python-org-ve`) y publica `A` y `AAAA` con las direcciones de `fly ips list`.
5. `www` como `CNAME` a `python-org-ve.fly.dev`.
6. Opcional, para emitir antes del corte: `_acme-challenge.python.org.ve` y `_acme-challenge.www.python.org.ve` como `CNAME` al destino que indique `fly certs add`.
7. No hay registros `CAA`. Si más adelante se agregan, tienen que permitir `letsencrypt.org`.
8. Los nameservers están en Linode (`ns1`–`ns5.linode.com`). Los registros se editan en el DNS Manager de Linode. El registrador .ve es NIC.ve y no hace falta entrar ahí para cambiar estos registros. No hay `DS` en `.ve` ni `DNSKEY` en la zona: DNSSEC no está activo, así que no hay una firma que actualizar.
9. Conservar el correo de Proton. Los `MX` son `mail.protonmail.ch` (10) y `mailsec.protonmail.ch` (20). Los `TXT` son `protonmail-verification=…` y `v=spf1 include:_spf.protonmail.ch ~all`.
10. Caddy hoy responde al apex con `301` hacia `https://www.python.org.ve/` (el HTTP del apex hace `308` a `https://python.org.ve/`). Fly no tiene Caddy. Hay que volver a crear esa redirección en Django o en Fly antes del corte, porque el apex no está en `ALLOWED_HOSTS`.
11. No hay `AAAA` ni un comodín. Un nombre inexistente responde `NXDOMAIN`.
12. Vuelta atrás: restaurar los `A` de apex, `www` y `dev` a `172.235.149.136`, quitar los `CNAME` nuevos y los certificados de Fly si estorban. El Linode con Caddy y Granian sigue siendo el sitio que sirve hoy.

## Qué falló la vez anterior

El PR #2 (`flyio-new-files`, cerrado sin merge el 2026-11-11) lo abrió el bot de Fly. El `fly.toml` generado asumía la app en `/code` (`console_command` y `guest_path = '/code/static'`), pero la imagen usa `/app`. El bloque `[[statics]]` tenía `tigris_bucket` vacío e iba a interceptar `/static/` en una ruta que no existe, en lugar de dejar los estáticos en Spaces.

La rama `flyio-scale-from-ui` (mergeada en el PR #1) pasó `PORT` e `internal_port` a `8054` mientras Gunicorn seguía en `8000`. El proxy no podía llegar al proceso. Un commit posterior devolvió el archivo a `8000`, pero el cambio hecho desde la interfaz de Fly pudo quedar aplicado en la app.

Tampoco había health check, el release solo corría `migrate` con el settings por defecto (`dev`, que espera otras variables), y la imagen era `python:3.15-slim-bookworm` arrancando Gunicorn. El proyecto apunta a Python 3.14 y en el Linode el proceso que responde es Granian.

`ALLOWED_HOSTS` solo sumaba `{FLY_APP_NAME}.fly.dev`. Un corte del apex hacia Fly, sin la redirección de Caddy, habría recibido `DisallowedHost`. El DNS no muestra un intento a medias: no hay `AAAA`, no hay `CAA` que bloquee Let's Encrypt, y DNSSEC está apagado. El apex sigue siendo un `A` al Linode, que es lo correcto mientras Caddy haga la redirección. Lo que sí rompe un intento de Fly es publicar un `CNAME` en el apex (no es válido) o cambiar el puerto interno sin cambiar el puerto de Granian.
