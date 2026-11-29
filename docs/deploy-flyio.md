# Despliegue en Fly.io

Las dos apps viven en la organización de Fly `python-venezuela`. La de desarrollo publica `dev.python.org.ve` y sigue la rama `dev`. La de producción publicará `www.python.org.ve` cuando se haga el corte de DNS, y se despliega con cada push a `main` y con una corrida a mano desde esa rama. `python-org-ve-dev.fly.dev` y `python-org-ve-prod.fly.dev` quedan como respaldo mientras el DNS no apunte a Fly.

La región primaria es `dfw` (Dallas). Fly ya no deja crear máquinas en `mia` (Miami). `iad` (Ashburn) sirve si Dallas no tiene capacidad: cambia `primary_region` en `fly.dev.toml` o en `fly.prod.toml` y vuelve a desplegar ese archivo.

La imagen no sube estáticos durante `docker build`. No hay credenciales de Spaces en el build. GitHub Actions corre `uv run run_release` antes de `fly deploy`, con los secretos del entorno `development` o `production`. Ese paso siempre migra. `collectstatic` corre solo cuando `CICD_COLLECT_STATIC` es `true`, `1` o `yes`, da igual si viene en mayúsculas. Si no, no corre, y el log lo dice. Fly no lanza una máquina de release. Después arranca `run_granian_wsgi_server_docker`. Los dos leen `DJANGO_SETTINGS_MODULE` del entorno. El comando no cambia.

Hay una sola imagen y dos apps de Fly. `fly.dev.toml` es la de desarrollo (`python-org-ve-dev`, `pyve_web.settings.dev`, secretos `DEV_*`). `fly.prod.toml` es la de producción (`python-org-ve-prod`, `pyve_web.settings.prod`, secretos `PROD_*`). No hay `fly.toml`: hay que pasar `--config`, así un deploy no elige la app por accidente. `DJANGO_DEBUG=false` en la app de desarrollo deja el almacenamiento en Spaces. Con debug encendido, `collectstatic` escribiría en el disco de la máquina y se perdería. El DNS de `www.python.org.ve` no se cambia hasta el corte.

## Entornos de GitHub

El workflow se dispara en cada push, a cualquier rama, y también a mano. El mapa de rama a entorno vive en un solo sitio, `FlyIODeployments.BRANCH_ENVIRONMENTS`: `main` es `production` y `dev` es `development`. El job Plan lo lee. El job Deploy usa esa misma respuesta para el `environment` y para decidir si corre. Un push a `dev`, o una corrida a mano desde `dev`, abre el entorno `development` y despliega la app `python-org-ve-dev` con `fly.dev.toml`, `pyve_web.settings.dev` y los secretos `DEV_*`. Un push a `main`, o una corrida a mano desde `main`, abre el entorno `production` y despliega `python-org-ve-prod` con `fly.prod.toml`, `pyve_web.settings.prod` y los secretos `PROD_*`. Cualquier otra rama dispara el workflow, el job Deploy se salta, no abre ningún entorno de GitHub y no toca ninguna app de Fly. La corrida a mano no elige el entorno: usa la rama desde la que se disparó. La regla de ramas del entorno tiene que coincidir: `development` solo `dev`, `production` solo `main`.

Cada entorno lleva sus secretos y sus variables, también los que se llaman `CICD_`. El de desarrollo lleva los `DEV_*`. El de producción lleva los `PROD_*`. `CICD_FLY_API_TOKEN` va en los dos, con el mismo valor.

El workflow `.github/workflows/fly-deploy.yml` corre `uv run run_fly_plan`, después `uv run run_release` y después `uv run run_fly_deploy`. La clase `FlyIODeployments` en `pyve_cicd/flyio.py` elige la app, corre `flyctl` y lista las variables y los secretos de cada despliegue. `main` usa `fly.prod.toml`. `dev` usa `fly.dev.toml`. El workflow solo lee el repositorio: no crea commits ni cambia el autor. No hay script de bash ni un comando de deploy dentro de la imagen que sirve el sitio.

`workflow_dispatch` tiene un input booleano, `collect_static`, que arranca en `false`. El paso de release lo recibe como `CICD_COLLECT_STATIC`, con `${{ inputs.collect_static || 'false' }}`. En un push no hay input, así que la variable queda en `false` y `collectstatic` no corre. Para recoger estáticos hay que disparar el workflow a mano y marcar `collect_static`. Las migraciones corren igual, con o sin esa marca.

El token se le pasa a `flyctl` con `--access-token`. El log dice que el flag va, y no imprime el valor. Es un token de la organización, así sirve para las dos apps. No lo pongas en el repositorio.

```bash
fly auth login
fly tokens create org --org python-venezuela --name "github python-org-ve"
gh secret set CICD_FLY_API_TOKEN --env development --repo Python-Venezuela/python_org_ve
gh secret set CICD_FLY_API_TOKEN --env production --repo Python-Venezuela/python_org_ve
```

`fly tokens create org` imprime el token, con el prefijo `FlyV1 ` y el espacio. Pega la misma línea cuando `gh secret set` lo pida, una vez por entorno.

## Primera vez en Fly

En esta máquina no había `CICD_FLY_API_TOKEN` en el entorno `development`, así que el staging no se desplegó. El primer `uv run run_fly_deploy` crea `python-org-ve-dev` en `python-venezuela` si esa organización todavía no tiene la app, y después despliega. Estos son los comandos para hacerlo a mano y obtener `https://python-org-ve-dev.fly.dev` y, después del DNS, `https://dev.python.org.ve`.

```bash
fly auth login
fly apps create python-org-ve-dev --org python-venezuela
```

Si prefieres el asistente y ya estás en un checkout que tiene `fly.dev.toml`:

```bash
fly launch --no-deploy --copy-config --config fly.dev.toml --name python-org-ve-dev --org python-venezuela --region dfw --yes
```

`--copy-config` conserva `fly.dev.toml`. El intento anterior dejó una app llamada `python-org-ve`. Esta configuración usa `python-org-ve-dev`, así que hay que crear esa app. La vieja no se reutiliza.

### Base de datos

La app de desarrollo usa `pyve_web.settings.dev`, así que la base se lee de `DEV_DATABASE_URL` (con SSL). Tiene que ser una base de desarrollo, no la de producción.

Fly Postgres:

```bash
fly postgres create --name python-org-ve-dev-db --org python-venezuela --region dfw
fly postgres attach --app python-org-ve-dev python-org-ve-dev-db
```

`attach` inyecta `DATABASE_URL`. Este proyecto no lee esa variable. Copia la cadena a `DEV_DATABASE_URL`.

Postgres externo (DigitalOcean u otro): usa su cadena de conexión como `DEV_DATABASE_URL`. Tiene que aceptar SSL, porque el ajuste de desarrollo lo exige.

### Secretos de la app

Solo los nombres. Los valores se ponen en Fly, nunca en git. `DEV_*` es de esta app. `CICD_*` es el mismo ajuste en las dos apps (correo y rutas de admin), con el valor de este entorno. Deben ser recursos de staging (otra base, otro bucket de Spaces), no los de producción.

```bash
fly secrets set --app python-org-ve-dev \
  DEV_SECRET_KEY= \
  DEV_DATABASE_URL= \
  DEV_AWS_BUCKET= \
  DEV_AWS_ACCESS_KEY_ID= \
  DEV_AWS_SECRET_ACCESS_KEY= \
  DEV_AWS_ENDPOINT_URL= \
  CICD_PYVE_FROM_EMAIL= \
  CICD_EMAIL_HOST= \
  CICD_EMAIL_PORT= \
  CICD_EMAIL_HOST_USER= \
  CICD_EMAIL_HOST_PASSWORD= \
  CICD_DJANGO_ADMIN_URL_PATH= \
  CICD_WAGTAIL_ADMIN_URL_PATH= \
  DEV_BASIC_AUTH_USER= \
  DEV_BASIC_AUTH_PASSWORD=
```

`DEV_BASIC_AUTH_USER` y `DEV_BASIC_AUTH_PASSWORD` cierran el sitio de desarrollo con una contraseña HTTP. El navegador la pide antes de mostrar cualquier página. `/health/` sigue abierto para que la sonda de Fly no falle. El deploy toma del entorno de GitHub todos los secretos de esa app (`DEV_SECRET_KEY`, `DEV_DATABASE_URL`, `DEV_AWS_*`, el correo `CICD_*`, las rutas de admin y estas dos) y los deja en la app de Fly antes de `fly deploy`. La contraseña va por el mismo camino que la clave de Django y Spaces. Si falta alguno, ese deploy se detiene. En el checkout local no están, y el sitio queda abierto. La producción hace lo mismo con `PROD_*` y los `CICD_*`, sin la contraseña.

`fly.dev.toml` ya define, sin ser secretos, `CICD_PORT`, `CICD_WEB_WORKERS`, `CICD_WEB_THREADS`, `DJANGO_SETTINGS_MODULE=pyve_web.settings.dev`, `DJANGO_DEBUG=false`, `ALLOWED_HOSTS=dev.python.org.ve`, `CSRF_TRUSTED_ORIGINS=https://dev.python.org.ve` y `WAGTAILADMIN_BASE_URL=https://dev.python.org.ve`. Fly añade `FLY_APP_NAME`, y con eso la app también acepta `https://python-org-ve-dev.fly.dev`. El correo de este módulo se imprime en la consola, no sale por SMTP.

### Deploy

```bash
fly deploy --config fly.dev.toml --ha=false
```

`--ha=false` deja una sola máquina, que es lo que busca el workflow. Con `min_machines_running = 0` la máquina puede apagarse sin tráfico y volver a arrancar en la siguiente petición.

Cuando el secreto `CICD_FLY_API_TOKEN` existe en el entorno `development`, un push a `dev` hace el mismo deploy, sin `collectstatic`. Un push a `main` despliega producción, con los secretos del entorno `production` y `fly.prod.toml`, también sin `collectstatic`. Un push a cualquier otra rama no despliega nada: el workflow arranca y el job Deploy no corre, así que no abre el entorno `development` ni el `production`, y no llega a `python-org-ve-dev` ni a `python-org-ve-prod`. Para subir estáticos nuevos a Spaces, corre el workflow a mano sobre la rama que toca (`dev` o `main`) con `collect_static` marcado.

## Producción en Fly

Un push a `main`, o una corrida a mano desde `main`, despliega esta app. `fly.prod.toml` ya la describe. El job abre el entorno `production`, que tiene su propia copia de `CICD_FLY_API_TOKEN`. Una máquina se queda encendida (`min_machines_running = 1`). El hostname público previsto es `www.python.org.ve`. `python-org-ve-prod.fly.dev` queda como respaldo. El DNS de `www` sigue siendo un paso aparte: hasta el corte, ese nombre no apunta aquí.

Cuando decidas crear la app, sin cambiar DNS:

```bash
fly apps create python-org-ve-prod --org python-venezuela
fly secrets set --app python-org-ve-prod \
  PROD_SECRET_KEY= \
  PROD_DATABASE_URL= \
  PROD_AWS_BUCKET= \
  PROD_AWS_ACCESS_KEY_ID= \
  PROD_AWS_SECRET_ACCESS_KEY= \
  PROD_AWS_ENDPOINT_URL= \
  CICD_PYVE_FROM_EMAIL= \
  CICD_EMAIL_HOST= \
  CICD_EMAIL_PORT= \
  CICD_EMAIL_HOST_USER= \
  CICD_EMAIL_HOST_PASSWORD= \
  CICD_DJANGO_ADMIN_URL_PATH= \
  CICD_WAGTAIL_ADMIN_URL_PATH=
fly deploy --config fly.prod.toml --ha=false
```

`PROD_DATABASE_URL` tiene que ser la base de producción, no la de desarrollo. Hasta el corte de DNS, `www.python.org.ve` no apunta a esta app.

## dev.python.org.ve

Hoy `dev.python.org.ve` ya resuelve, pero no a Fly. Hay que sustituir ese registro. No toques el apex ni `www` para publicar desarrollo.

El registro se cambia en la zona DNS de `python.org.ve`. El registrador es NIC.ve y no hace falta entrar ahí para cambiar un subdominio.

Sustituye el `A` actual. No dejes el `A` y un `CNAME` a la vez.

Preferido, por ser un subdominio:

```text
dev.python.org.ve.    CNAME    python-org-ve-dev.fly.dev.
```

Alternativa: registros `A` y `AAAA` a las IPs dedicadas que muestra `fly ips list`.

Certificado:

```bash
fly certs add dev.python.org.ve
```

Opcional, para emitir el certificado antes de cambiar el `CNAME` de `dev`:

```text
_acme-challenge.dev.python.org.ve.    CNAME    python-org-ve-dev.fly.dev.
```

Si `fly certs add` imprime otro destino para ese `CNAME`, usa el que imprime el comando.

Comprueba con `dig dev.python.org.ve` y abre `https://dev.python.org.ve/health/`.

## DNS MIGRATION CHECKLIST

Esto es para más adelante, cuando se decida mover el sitio público. No está hecho. No cambia el apex ni `www`.

1. Bajar el TTL de `www` (hoy 86400) y de `dev` (hoy 86400) un día antes. El `A` del apex ya está en 120.
2. `fly certs add python.org.ve`
3. `fly certs add www.python.org.ve`
4. El apex no puede ser un `CNAME`. Asigna una IPv4 dedicada si hace falta (`fly ips allocate-v4 --app python-org-ve-prod`) y publica `A` y `AAAA` con las direcciones de `fly ips list -a python-org-ve-prod`.
5. `www` como `CNAME` a `python-org-ve-prod.fly.dev`.
6. Opcional, para emitir antes del corte: `_acme-challenge.python.org.ve` y `_acme-challenge.www.python.org.ve` como `CNAME` al destino que indique `fly certs add`.
7. No hay registros `CAA`. Si más adelante se agregan, tienen que permitir `letsencrypt.org`.
8. Los registros se editan en la zona DNS de `python.org.ve`. El registrador .ve es NIC.ve y no hace falta entrar ahí si los nameservers ya apuntan al servicio de DNS. No hay `DS` en `.ve` ni `DNSKEY` en la zona: DNSSEC no está activo, así que no hay una firma que actualizar.
9. Conservar el correo de Proton. Los `MX` son `mail.protonmail.ch` (10) y `mailsec.protonmail.ch` (20). Los `TXT` son `protonmail-verification=…` y `v=spf1 include:_spf.protonmail.ch ~all`.
10. El apex tiene que redirigir a `https://www.python.org.ve/`. Hay que crear esa redirección en Django o en Fly antes del corte, porque el apex no está en `ALLOWED_HOSTS`.
11. No hay `AAAA` ni un comodín. Un nombre inexistente responde `NXDOMAIN`.
12. Vuelta atrás: anota los registros anteriores antes de cambiarlos, restaura esos `A` y `AAAA`, quita los `CNAME` nuevos y los certificados de Fly si estorban.

## Qué falló la vez anterior

El PR #2 (`flyio-new-files`, cerrado sin merge el 2026-11-11) lo abrió el bot de Fly. El `fly.toml` generado asumía la app en `/code` (`console_command` y `guest_path = '/code/static'`), pero la imagen usa `/app`. El bloque `[[statics]]` tenía `tigris_bucket` vacío e iba a interceptar `/static/` en una ruta que no existe, en lugar de dejar los estáticos en Spaces.

La rama `flyio-scale-from-ui` (mergeada en el PR #1) pasó `PORT` e `internal_port` a `8054` mientras Gunicorn seguía en `8000`. El proxy no podía llegar al proceso. Un commit posterior devolvió el archivo a `8000`, pero el cambio hecho desde la interfaz de Fly pudo quedar aplicado en la app. El proceso ahora lee `CICD_PORT`, y ese valor tiene que coincidir con `internal_port`.

Tampoco había health check, el release solo corría `migrate` con el settings por defecto (`dev`, que espera otras variables), y la imagen era `python:3.15-slim-bookworm` arrancando Gunicorn. El proyecto apunta a Python 3.14 y el proceso que sirve el sitio es Granian.

`ALLOWED_HOSTS` solo sumaba `{FLY_APP_NAME}.fly.dev`. Un corte del apex hacia Fly, sin la redirección a `www`, habría recibido `DisallowedHost`. El DNS no muestra un intento a medias: no hay `AAAA`, no hay `CAA` que bloquee Let's Encrypt, y DNSSEC está apagado. El apex tiene que seguir siendo `A` y `AAAA`, porque un `CNAME` en el apex no es válido. Lo otro que rompe un deploy es cambiar el puerto interno sin cambiar el puerto de Granian.
