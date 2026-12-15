# Lista: protección contra bots

El formulario de la portada y el de `/unirse/` comparten `signup_form.html`. Antes de guardar, el envío pasa por tres filtros. Ninguno pide una cuenta ni un paso extra a quien deja un correo personal o del trabajo.

El campo trampa se llama `company_website`. Está en el HTML, fuera de la pantalla, y el lector de pantalla lo salta. Si viene con texto, la respuesta es el aviso de siempre y no se guarda a nadie ni se manda correo.

El tope es cinco envíos por IP por hora. La IP sale de `Fly-Client-IP` y, si no viene, de `REMOTE_ADDR`. No se usa `X-Forwarded-For`. La cuenta vive en la caché de Django.

En la app de desarrollo (`DJANGO_DEBUG=false`) y en la de producción la caché es `LocMemCache`. El tope queda por proceso y por máquina de Fly. No es un tope global del sitio.

Un correo de un dominio temporal conocido, o de un subdominio suyo, no se anota. La lista está en el código, sin un paquete nuevo.

`python manage.py sweep_spam_subscribers` solo imprime. `--flag` marca en el JSON `data` (`spam_flag`). `--purge` borra y pide `--yes` o escribir `si`. No se corrió contra una base real.

## Cloudflare Turnstile

El mismo `signup_form.html` pinta el widget en modo administrado cuando `CICD_TURNSTILE_SITE_KEY` tiene valor. La portada, `/unirse/` y el resto de páginas que incluyen ese formulario lo muestran. El pie del sitio no pinta el formulario: solo enlaza a `/unirse/`.

Antes de crear o actualizar una ficha, la vista manda el token `cf-turnstile-response`, el secreto y la IP de `Fly-Client-IP` a `https://challenges.cloudflare.com/turnstile/v0/siteverify`. Si el token falta, no valida, o Cloudflare no responde a tiempo, se muestra un error y no se guarda nada. El campo trampa, el tope por IP y los dominios temporales siguen.

En desarrollo y en las pruebas, si las dos claves están vacías, la verificación se omite y queda un aviso en el log. En producción no se omite: sin claves el alta se rechaza. Las claves no van en el repositorio ni en `fly.dev.toml` / `fly.prod.toml`. Se llaman `CICD_TURNSTILE_SITE_KEY` y `CICD_TURNSTILE_SECRET_KEY`, igual que el resto de los `CICD_`. Van en los secretos de GitHub de los entornos `development` y `production`. El deploy las copia a las dos apps de Fly. Si falta alguna, ese deploy se detiene. Hay que ponerlas antes de promover a `main`.

El sitio no envía `Content-Security-Policy`. El script y el iframe de `challenges.cloudflare.com` no están bloqueados. Si más adelante hay una política, ese host tiene que entrar en `script-src`, `frame-src` y `connect-src`.
