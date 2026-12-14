# Lista: protección contra bots

El formulario de la portada y el de `/unirse/` comparten `signup_form.html`. Antes de guardar, el envío pasa por tres filtros. Ninguno pide una cuenta ni un paso extra a quien deja un correo personal o del trabajo.

El campo trampa se llama `company_website`. Está en el HTML, fuera de la pantalla, y el lector de pantalla lo salta. Si viene con texto, la respuesta es el aviso de siempre y no se guarda a nadie ni se manda correo.

El tope es cinco envíos por IP por hora. La IP sale de `Fly-Client-IP` y, si no viene, de `REMOTE_ADDR`. No se usa `X-Forwarded-For`. La cuenta vive en la caché de Django.

En la app de desarrollo (`DJANGO_DEBUG=false`) y en la de producción la caché es `LocMemCache`. El tope queda por proceso y por máquina de Fly. No es un tope global del sitio.

Un correo de un dominio temporal conocido, o de un subdominio suyo, no se anota. La lista está en el código, sin un paquete nuevo.

`python manage.py sweep_spam_subscribers` solo imprime. `--flag` marca en el JSON `data` (`spam_flag`). `--purge` borra y pide `--yes` o escribir `si`. No se corrió contra una base real.

## Camino futuro: Cloudflare Turnstile

Turnstile no está conectado. Cuando haga falta, entra en el mismo formulario, sin quitar lo de arriba.

1. En la plantilla compartida, el widget de Turnstile y la clave pública del sitio.
2. En la vista, antes de guardar, un POST a `https://challenges.cloudflare.com/turnstile/v0/siteverify` con el token del formulario y el secreto.
3. El secreto va en un secreto de Fly (`python-org-ve-dev` y `python-org-ve-prod`), no en el repositorio ni en `fly.dev.toml` / `fly.prod.toml`.
4. Si el token no valida, se muestra un error del formulario y no se guarda. Si Cloudflare no responde, se puede dejar pasar y seguir cortando con el tope por IP, el campo trampa y los dominios.
5. El campo trampa, el tope y los dominios se quedan: Turnstile cubre el navegador, y esos tres cubren a quien no ejecuta JavaScript.
