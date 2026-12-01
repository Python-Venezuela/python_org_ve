# Lista filtrada de materiales históricos de PyVE

Nota de investigación para una futura página de legado. No es una página de Wagtail ni contenido en vivo.

Se revisó el 29 de noviembre de 2026, directo en GitHub, en las páginas públicas y en las cuentas que siguen respondiendo. Un número de una nota anterior entra aquí solo si se pudo volver a ver. Donde no se pudo, se dice.

Entra lo que tuvo actividad sostenida y todavía se puede enlazar: muchos commits a lo largo de años, un archivo de eventos, una lista con cientos de conversaciones, o una cuenta con seguidores y publicaciones en un arco largo. Queda por fuera lo que fue un arranque corto o de muy poca actividad. Al final hay un apartado con lo que quedó cerca, por si se quiere rescatar.

La organización [pyve](https://github.com/pyve) se creó el 4 de junio de 2012. Hoy tiene 30 repositorios públicos, 31 seguidores y 18 miembros públicos. El correo público de la organización es `python-venezuela@googlegroups.com`. Esa organización es el archivero; abajo se puntúan las piezas, no la cuenta en abstracto.

No se copió una lista previa de personas. Alguien entra en un crédito solo si un video, un archivo o un historial de commits de contenido lo sostiene. Un commit de merge, un typo o un cambio de metadata no alcanza.

## Historia

### Sitio viejo, repositorio pyve/pyve.github.io

- **URL del archivo:** https://github.com/pyve/pyve.github.io (rama `generator`, que es la rama por defecto)
- **Qué es:** el sitio de la comunidad que se construyó entre 2013 y 2019, con Lektor. Ahí están la página de la fundación, la de comunidad y las fichas de eventos.
- **Actividad:** 327 commits en todas las ramas, del 24 de febrero de 2013 al 29 de septiembre de 2026. De esos, 304 son de personas y 23 son de Lektor Bot, Dependabot y pyvebot. Sin contar bots, el peso está en 2013 (127 commits) y 2016 (162). En 2019 David Hernández agregó PyTatuy. En agosto de 2020 Jesús Gómez solo tocó el CNAME. En 2024 y 2026 no hay contenido nuevo: es un bump de Lektor y el merge de ese bump. 17 estrellas y 19 forks.
- **Ojo con el enlace público:** https://pyve.github.io/ responde 301 hacia https://python.org.ve/ y de ahí a https://www.python.org.ve/ (HTTP 200 el 29 de noviembre de 2026). El archivo `CNAME` del repo dice `python.org.ve`. El sitio histórico no se ve en esa URL; se ve en el repositorio.

La página de la fundación, como está hoy en `content/fundacion/contents.lr`, dice que la Fundación Python de Venezuela es una organización sin fines de lucro creada el 2 de febrero de 2015. Hernán Ramírez agregó esa página el 2 de febrero de 2016 y Jesús Gómez la volvió a incluir el 6 de febrero de 2016. El afiche de PyTatuy 2016, en el repo de materiales, imprime «Fundación Python de Venezuela» y el RIF J-40540577-5. Ese RIF está en el afiche; no se contrastó con un registro.

Eventos que el propio sitio documenta:

- 1er Encuentro Python 2008, en `content/comunidad/contents.lr`, con la carpeta `assets/img/encuentro_python_2008` (13 fotos). Los títulos de la galería son de pila: Carlos, Carolina, Nerissa, Francisco, Milton y Roberto. Con eso no se arma un crédito de nombre completo.
- PyCon Venezuela 2012, como galería en la misma página de comunidad. La fecha y la sede salen de otro lado: el 30 de julio de 2012 Israel Fermín Montilla escribió a la lista `conferences@python.org` que el PyCon sería el 1, 2 y 3 de noviembre de 2012 en la Universidad Católica Andrés Bello, y que el sitio iba a ser www.pyconve.com. El hilo está en https://mail.python.org/archives/list/conferences@python.org/thread/5ZT6Y35OECWNH6FXHPIMA3XGJFZZFIL4/
- PyTatuy 2013, «Día Python de Mérida», el 23 de noviembre, en el Colegio Universitario Hotel Escuela de Los Andes Venezolanos. La página está en `assets/eventos/pytatuy2013/index.html`.
- PyTatuy 2016 y PyDay Caracas 2016 (1), con programa. El detalle de ponentes está en Eventos, porque el programa y las presentaciones viven en `materiales-eventos`, y las fichas largas también están en este sitio.
- PyTatuy 2019, «5to Día Python de Mérida», el 13 de septiembre de 2019, en la Av. 3 entre calles 20 y 21, Torre Empresarial Gran Mundo, piso 7, oficina 7-2, Mérida. Lo agregó David Hernández el 6 de septiembre de 2019.

Créditos de quien sostuvo el repo:

- Carlos Gustavo Ruiz ([carlosgruiz-dev](https://github.com/carlosgruiz-dev)): el primer commit, «first sketch», es suyo, el 24 de febrero de 2013. También escribió el texto de «¿Qué es Python?» (14 de marzo de 2013) y, en enero de 2016, el enlace al howto de ofertas de empleo. 13 commits en total, contando merges de 2018.
- Nhomar Hernández ([nhomar](https://github.com/nhomar)): 107 commits entre noviembre de 2013 y abril de 2016, el bloque más grande del sitio, incluyendo el trabajo de dominio alrededor de python.info.ve (febrero de 2016).
- Jesús Gómez ([jgomo3](https://github.com/jgomo3)): 57 commits, de 2013 a agosto de 2020. Incluyó la página de la fundación (6 de febrero de 2016) y armó las fichas del PyDay Caracas 2016, con fechas y ponencias, en abril de 2016.
- Luis Alberto Santana ([jackboot7](https://github.com/jackboot7)): 24 commits entre 2013 y 2017. Agregó el enlace de próximos eventos (29 de octubre de 2013), la lista de pythonistas desde GitHub y el CNAME hacia python.org.ve (4 de febrero de 2016), y tocó la barra de navegación.
- J. Hernán Ramírez R ([hernanramirez](https://github.com/hernanramirez)): 22 commits. En febrero de 2016 agregó la página de contactos, la página de la fundación y el enlace al histórico de PyDay, y reparó el enlace del index de PyTatuy. El ajuste de la URL de LinkedIn del 2 de diciembre de 2018 es un cambio chico al lado de eso.
- Israel Fermín Montilla ([iferminm](https://github.com/iferminm)): en marzo de 2013 agregó la página del PyConVE 2012 y el contenido de la sección de actividades. 17 commits en el repo, varios de ellos merges.
- Francisco Palm ([map0logo](https://github.com/map0logo)): el 21 de noviembre de 2013 metió el sitio de PyTatuy. 14 commits en noviembre de 2013, entre contenido y merges.
- Manuel Márquez ([mamcode](https://github.com/mamcode)): 14 commits del 15 de enero al 5 de febrero de 2016. Armó el home con Bootstrap y la página Comunidad, con la sección de eventos. El perfil de GitHub hoy dice Manuel Alejandro; los commits están firmados Manuel Márquez y la API los ata a `mamcode`.
- Sebastián Magrí ([sebasmagri](https://github.com/sebasmagri)): 9 commits en 2013 y 2014. Cargó la lista de miembros de la organización para la sección de pythonistas (29 de marzo de 2013), agregó el Google Calendar de eventos (17 de noviembre de 2013) y la cartelera de empleos (11 de noviembre de 2014).
- Wil Alvarez ([satanas](https://github.com/satanas)): 11 commits en febrero de 2016. Dejó el index, el nav y el footer responsive, propuso los features de la portada y agregó `CONTRIBUTING.md`.
- David Hernández ([davidhdz](https://github.com/davidhdz)): el 6 de septiembre de 2019 agregó el evento PyTatuy 2019 (`content/eventos/pytatuy-2019/`). 7 commits en el repo.
- Leonardo J. Caballero G. ([macagua](https://github.com/macagua)): en octubre y noviembre de 2013 agregó la sección del Día de Plone en Venezuela 2013. El commit del 29 de septiembre de 2026 es solo el merge del bump de Lektor.

Ponentes con nombre en las fichas de este sitio (PyDay Caracas 2016 y PyTatuy 2019). El programa de PyTatuy 2016 se repite en Eventos, que es donde está el archivo gráfico.

PyDay Caracas 2016 (1), 21 y 22 de abril, Facultad de Ciencias de la UCV. Las fichas están en `content/eventos/pyday-caracas-2016-1/`:

- Carlos Gustavo Ruiz ([carlosgruiz-dev](https://github.com/carlosgruiz-dev)): taller de Pyramid (21 de abril) y charla de python-mode en vim (21 de abril). El resumen de la ficha de vim repite por error el texto del taller de Pyramid; el título de la ficha sí es el de vim.
- Mariano Ramirez: «Bots en Telegram y Django», 22 de abril.
- Rafael D. Torres R.: «Python y Selenium» y «Instalación y personalización de pydev en eclipse», 22 de abril.
- Fernando Crema: taller «Machine Learning con Scikit-Learn», 22 de abril.

PyTatuy 2019, fichas del 13 de septiembre de 2019:

- Leonardo Caballero ([macagua](https://github.com/macagua)): «¿Qué es Plone CMS?» y «Introducción al Data Science, Machine Learning, Deep Learning, Artificial Intelligence con Python».
- Hernán Ramírez ([hernanramirez](https://github.com/hernanramirez)): «Creación de proyectos Python/Django y otras especies con plantillas».
- Francisco Palm ([map0logo](https://github.com/map0logo)): «Cuadernos de Jupyter».
- Jesús Gómez ([jgomo3](https://github.com/jgomo3)): «El patrón funcional».
- Leonardo Alviarez: «Ambientes de desarrollo usando pyenv y pipenv». El archivo no trae usuario de GitHub.
- Carlos Gutiérrez: «Procesamiento de lenguaje natural con Python».
- Nelson Carrasquel: «Automatización industrial con Python (Rackio Framework)».
- Miguel Angel Rivera Notararigo: «Programar con Vim (casi) donde sea».

## Eventos

### Materiales de eventos, pyve/materiales-eventos

- **URL:** https://github.com/pyve/materiales-eventos
- **Qué es:** el archivero de fotos, afiches y presentaciones. El README pide una carpeta `AAAAMMDD-NombreEvento` con audios, documentos, fotos, videos y presentaciones.
- **Actividad:** 26 commits, del 27 de noviembre de 2013 al 2 de mayo de 2016. 3 estrellas, 1 fork. El clon pesa unos 49 MB. Son cinco carpetas de evento, no un repo que se haya movido todos los meses, pero el material sí cubre varios años.

Carpetas y lo que se pudo leer adentro:

- `20121101-PyConVe`: fotos del PyConVE 2012, subidas el 2 de mayo de 2016. La fecha del 1 al 3 de noviembre de 2012 y la sede (UCAB) están en el correo de Israel Fermín Montilla citado arriba.
- `20131123-PyDay-Maracay`: la presentación «Todos deberían programar» está fechada en la lámina, PyDay Maracay, 23 de noviembre de 2013, y la lámina dice «Lic. Jesús Gómez». `videos/Youtube.rst` lista cinco videos. Esos videos siguen en línea y oEmbed los atribuye al canal de YouTube Luis Marin Guitar, que es quien los publicó, no un ponente nombrado en el repo: [Python en la web](https://www.youtube.com/watch?v=1nI2esa3nRs), [Testing etapa olvidada](https://www.youtube.com/watch?v=qtgBpA8-Als), [Django](https://www.youtube.com/watch?v=2MRGtsRlRpA), [Web2Py](https://www.youtube.com/watch?v=8guOTQd8Muw) y [OpenERP](https://www.youtube.com/watch?v=4G-7q2lbItc).
- `20131127-PloneDay-Caracas`: fotos y `persistencia-de-datos-con-zodb.pdf`. El PDF no soltó texto buscable; no se le pone autor de charla más allá de quien lo subió.
- `20160212-PyDay-Merida`: PyTatuy 2016, 12 y 13 de febrero, Biblioteca del CIDA, Av. Alberto Carnevali, sector La Hechicera, Mérida. El afiche imprime la fundación y el RIF J-40540577-5. El programa en SVG, y la misma corrida en `content/eventos/pytatuy-2016/contents.lr` del sitio viejo, nombra a los ponentes de abajo.
- `20160421-PyDay-Caracas-1`: `vim-python-mode.pdf` y `taller-intro-pyramid.tgz`, subidos el 28 de abril de 2016. Los nombres de ponente están en las fichas del sitio, no dentro de estos binarios.

Quienes armaron el repo:

- Carlos Gustavo Ruiz ([carlosgruiz-dev](https://github.com/carlosgruiz-dev)): lo creó el 27 de noviembre de 2013 (10 commits). Subió las direcciones de los videos del PyDay Maracay, la presentación de ZODB y fotos del PloneDay, las fotos del PyConVE 2012 y las primeras presentaciones del PyDay Caracas 2016.
- David Hernández ([davidhdz](https://github.com/davidhdz)): 10 commits entre el 18 de enero y el 15 de febrero de 2016. Hizo el afiche y el programa de PyTatuy 2016 (SVG y PNG, con patrocinantes y fechas) y subió las primeras cuatro presentaciones de ese evento.
- Leonardo J. Caballero G. ([macagua](https://github.com/macagua)): el 28 de noviembre de 2013 subió las fotos del PloneDay Caracas. El otro commit de ese día solo renombra la carpeta del PyDay Maracay.

Ponentes nombrados en el archivo (no hace falta que hayan commiteado):

- Jesús Gómez ([jgomo3](https://github.com/jgomo3)): autor de la presentación «Todos deberían programar», PyDay Maracay, 23 de noviembre de 2013. La lámina trae su nombre y el commit del 1 de diciembre de 2013 es suyo.
- Francisco Palm ([map0logo](https://github.com/map0logo)): «Marco de desarrollo Python», viernes 12 de febrero de 2016, y el panel de la tarde.
- Flavio Percoco Premoli: «IaaS beyond Infrastructure» y «System Integration: OpenStack's success story», y el panel. El programa no trae usuario de GitHub. El apellido «Premoli» aparece en la línea del panel.
- Ernesto Crespo: «Usando Django con Docker», y el panel.
- J. Hernán Ramírez R ([hernanramirez](https://github.com/hernanramirez)): «API-REST con Python, frameworks para webservice». La presentación `02_PyTatuy2016_ApiREST.odp` abre con python.org.ve y `@HernanRamirez`. También está en el panel.
- Leonardo J. Caballero G. ([macagua](https://github.com/macagua)): «Soluciones empresariales con Python usando Quaive y Odoo», y el panel.
- Miguel Angel Rivera Notararigo: «Desarrollo de alto rendimiento con Wheezy Web».

El sábado 13 el programa dice «Todo el día: Taller Django» y no le pone nombre.

Luis Alberto Santana y Wil Alvarez aparecen en este repo solo en merges de pull requests. Eso no se cuenta como crédito.

## Recursos

### Lista curada, pyve/awesome-pyve

- **URL:** https://github.com/pyve/awesome-pyve
- **Qué es:** la lista de recursos que la comunidad fue armando. El README pasa de 500 líneas. El sitio viejo la enlaza desde la portada como «Awesome PyVe».
- **Actividad:** 102 commits de personas, del 29 de julio de 2015 al 15 de julio de 2019. 15 estrellas y 15 forks. El grueso es agosto de 2015; hay otra pasada en 2016 y un cierre en junio y julio de 2019.

Créditos:

- J. Hernán Ramírez R ([hernanramirez](https://github.com/hernanramirez)): 25 commits en agosto de 2015. Armó buena parte del glosario y los enlaces del README.
- Carlos Gustavo Ruiz ([carlosgruiz-dev](https://github.com/carlosgruiz-dev)): 24 commits entre el 29 de julio y el 13 de agosto de 2015. Está desde el arranque de la lista.
- Wil Alvarez ([satanas](https://github.com/satanas)): 22 commits entre agosto de 2015 y mayo de 2016. Sumó entradas (el commit «Agregando records», 11 de febrero de 2016) y el archivo `CONTRIBUTING`.
- Luis Alberto Santana ([jackboot7](https://github.com/jackboot7)): 12 commits entre el 7 de agosto y el 7 de septiembre de 2015, entre ellos el enlace a «Python Django Starter Kit».
- Leonardo J. Caballero G. ([macagua](https://github.com/macagua)): 5 commits del 6 al 14 de julio de 2019. Agregó secciones de Zope, de CMS en Python, de Pyramid y de Flask.
- Jesús Gómez ([jgomo3](https://github.com/jgomo3)): el 12 de junio de 2019 agregó recursos para aprender y estudiar, y el 5 de julio de 2019 recursos para poner a prueba sistemas y carga. Los otros commits suyos en este repo son merges.
- Francisco Palm ([map0logo](https://github.com/map0logo)): el 10 de agosto de 2015 agregó la sección de cómputo científico (numpy, scipy, sympy, matplotlib, scikits y pillow). El otro commit de ese día es una corrección de redacción.

Camilo Torres tiene 4 commits de esos días (sumó Celery) y Leonardo Javier Alviarez Hernández tiene 2 commits el 24 de mayo de 2016 que cambian 13 líneas del README. Nhomar Hernández tiene un solo merge. No entran como autores de la lista.

## Canales

### Lista de correo python-venezuela

- **URL:** https://groups.google.com/g/python-venezuela
- **Qué es:** la lista de la comunidad. La página «Acerca de» la describe como «Lista de correo de la comunidad de Python de Venezuela», en español de Latinoamérica, con conversaciones visibles para cualquiera y el enlace www.python.org.ve. El sitio viejo la llama el canal principal y apunta a las reglas de etiqueta del repo `documentos`.
- **Actividad:** el índice público dice «1–30 of 861». Eso son 861 conversaciones en el listado, no un conteo de mensajes sueltos dentro de cada hilo; ese total no se pudo sacar. El hilo más viejo que apareció en una búsqueda anterior a junio de 2013 es del 25 de marzo de 2013. Hay un hilo fijado del 17 de mayo de 2013, «Cómo hacer preguntas inteligentes». Lo más nuevo en la primera página, el 29 de noviembre de 2026, es del 21 de agosto de 2024. La lista de miembros no es pública (solo la ven owners y managers), así que no hay un número de suscriptores verificado.

No se acredita a una persona por haber escrito en la lista. El material es el archivo del grupo.

### Telegram, t.me/python_venezuela

- **URL:** https://t.me/python_venezuela
- **Qué es:** el grupo «Python Venezuela». La vista pública dice «Let's talk python to you».
- **Actividad:** el 29 de noviembre de 2026 la vista pública mostraba 299 miembros y 38 en línea. No hay historial público de mensajes ni fecha de creación en esa vista, así que el respaldo es el tamaño y que había gente conectada, no un archivo de chats. Una búsqueda previa decía 300 miembros y 59 en línea; el número que se usa es el de esta visita.

No hay admins visibles en la vista pública, así que no hay créditos de persona.

### X, @PythonVE

- **URL:** https://x.com/PythonVE
- **Qué es:** la cuenta «Python Venezuela», descripción «Grupo de usuarios Python de Venezuela», ubicación Caracas. El usuario que devuelve la API es `PythonVE`.
- **Actividad:** creada el 2 de abril de 2011. Contadores públicos al 29 de noviembre de 2026: 816 seguidores, 436 publicaciones, 33 con media, 62 seguidos. El post más viejo que se recuperó es del mismo 2 de abril de 2011 («Hoy es la reunión de Python Caracas a las 10:30AM en el Colegio de Ingenieros de Venezuela», https://x.com/PythonVE/status/54183476861214720). El original más reciente que devolvió la API, sin respuestas ni retweets, es del 28 de octubre de 2021. No se paginó el total de 436, así que el arco verificado con posts concretos es abril 2011 a octubre 2021, y el contador de la cuenta es 436. No se verificó quién puede publicar hoy.

No hay, en lo que se leyó, un nombre de quien administra la cuenta. Sin eso no se acredita a una persona.

### X, @PyConVE

- **URL:** https://x.com/PyConVE
- **Qué es:** la cuenta «PyCon Venezuela». La descripción dice «Cuenta oficial del PyCon Venezuela. Primera edición, 2012». Ubicación Caracas. El usuario que devuelve la API es `PyConVE`.
- **Actividad:** creada el 31 de julio de 2012. Contadores públicos: 583 seguidores, 2796 publicaciones, 24 con media, 124 seguidos. Hay posts de diciembre de 2012 (por ejemplo https://x.com/PyConVE/status/281835078571671552) y la actividad original más reciente que se vio es del 30 de noviembre de 2018. Tampoco se recorrieron las 2796 una por una. El 20 de septiembre de 2018 la cuenta anunció la entrevista a Carlos Gustavo Ruiz y enlazó el canal de YouTube: https://x.com/PyConVE/status/1042853438114000896. El 30 de noviembre de 2018 publicó la entrevista a Luis Alberto Santana: https://x.com/PyConVE/status/1068301725621149696.

Igual que la otra cuenta: no se vio un operador con nombre, así que no hay crédito personal.

## Entrevistas

Ningún canal de video pasó el filtro de actividad sostenida. Las tres entrevistas de 2018 existen y están verificadas; quedan en el apartado de abajo porque el canal publicó en un lapso de diez semanas y después no volvió a subir nada.

## Para revisar

Esto no entró a la lista corta. Está aquí porque el material importa más que el ritmo del repo o de la cuenta, y se puede querer igual en la página de legado.

### Canal de YouTube Fundación Python Venezuela (PyVe)

- **URL:** https://www.youtube.com/channel/UCRwNHOZLuGxUcEXM8-0iUAA
- **Por qué quedó fuera:** el canal se publicó el 19 de septiembre de 2018. La cabecera dice 76 suscriptores. También dice «9 videos», pero la lista pública de subidas y el RSS solo devuelven 4. Esos 4 son los que se pudieron nombrar. Tres son entrevistas, entre el 21 de septiembre y el 30 de noviembre de 2018, y después no hay uploads. No es un canal sostenido.
- **Lo que sí está:**
  - [Entrevista a Carlos Gustavo Ruiz | Python Venezuela 2018](https://www.youtube.com/watch?v=eVb2HipUoI8), publicada el 21 de septiembre de 2018, 342 vistas, 29 calificaciones en el RSS, duración 3886 segundos (1 hora 4 minutos).
  - [Entrevista a Nhomar Hernández | Python Venezuela 2018](https://www.youtube.com/watch?v=1R2c86j8Z0o), 8 de octubre de 2018, 289 vistas, 16 calificaciones, 3055 segundos (50 minutos 55 segundos). La descripción dice «Nhoomar Hernández, fundador de Vauxoo». Ese título es el de Vauxoo, tal como lo escribe el video, no un cargo en PyVE.
  - [Entrevista a Luis Alberto Santana | Python Venezuela 2018](https://www.youtube.com/watch?v=mWUzcw7Bzvg), 30 de noviembre de 2018, 183 vistas, 13 calificaciones, 4625 segundos (1 hora 17 minutos).
  - [Python Venezuela Fundación Live Stream](https://www.youtube.com/watch?v=pHx3txBBoPQ), 20 de septiembre de 2018, 0 vistas, sin descripción. Al abrirlo, el reproductor lo reporta offline.

Si se rescatan, los créditos que sí se pueden sostener son estos:

- Carlos Gustavo Ruiz ([carlosgruiz-dev](https://github.com/carlosgruiz-dev)): entrevistado en el video del 21 de septiembre de 2018. En su nota del mismo día dice que lo entrevistó Jesús Gómez: https://carlosgruiz.dev/posts/entrevista-python-venezuela/
- Nhomar Hernández ([nhomar](https://github.com/nhomar)): entrevistado en el video del 8 de octubre de 2018. La descripción del video no nombra a quien entrevista.
- Luis Alberto Santana ([jackboot7](https://github.com/jackboot7)): entrevistado en el video del 30 de noviembre de 2018. La cuenta @PyConVE lo etiquetó ese día. La descripción del video no nombra a quien entrevista.
- Jesús Gómez ([jgomo3](https://github.com/jgomo3)): quien entrevista en el video de Carlos Gustavo Ruiz, según la nota de Carlos y el anuncio de @PyConVE de esa tarde. No hay la misma prueba, en el título o la descripción, para los videos de Nhomar y de Luis Alberto, así que no se le cuelga esas dos.

### Repositorio pyve/documentos

- **URL:** https://github.com/pyve/documentos
- **Por qué quedó fuera:** son las guías del grupo (etiqueta de la lista, ofertas de empleo, una minuta de hangout de enero de 2016, una carta modelo de PyDay) y el sitio viejo enlaza las reglas de etiqueta. Pero son 19 commits entre el 8 de septiembre de 2014 y el 9 de noviembre de 2017, con huecos largos. 3 estrellas, 2 forks. Poca actividad para la lista corta.
- **Si se rescata:** Carlos Gustavo Ruiz ([carlosgruiz-dev](https://github.com/carlosgruiz-dev)) creó el repo y escribió las reglas de etiqueta, la guía de ofertas de empleo, la minuta y la carta de solicitudes (8 commits). J. Hernán Ramírez R ([hernanramirez](https://github.com/hernanramirez)) escribió `como-responder-una-oferta-de-empleo.md` (24 de octubre de 2015). Wil Alvarez solo tiene correcciones chicas, Axel Díaz correcciones mínimas a la carta, Jesús Gómez una línea sobre la ubicación del trabajo, y Luis Alberto Santana cinco líneas en las reglas en 2017. Eso no alcanza.

### Repositorio pyve/pyve-assets

- **URL:** https://github.com/pyve/pyve-assets
- **Por qué quedó fuera:** 6 commits, todos de Leonardo J. Caballero G., el 8 y 9 de octubre de 2019. 0 estrellas. Es un volcado de un día: logos de comunidad, Mérida, GitHub y YouTube.
- **Si se rescata:** el README del repo dice que el logo lo creó Francisco Palm ([map0logo](https://github.com/map0logo)). Leonardo ([macagua](https://github.com/macagua)) es quien publicó el set en el repo.

### Repositorio pyve/pyconve-site

- **URL:** https://github.com/pyve/pyconve-site
- **Por qué quedó fuera:** la descripción dice «Website base para el PyConVe 2016». El trabajo de contenido es de Luis Alberto Santana entre el 9 y el 24 de septiembre de 2015 (registro de charlas, ponentes, home). Después, de 2019 a febrero de 2023, los commits son bumps de dependencias y merges de Dependabot. 29 commits en total, 21 suyos y 8 del bot. 1 estrella. No se vio un sitio público sostenido, solo la base y el mantenimiento de seguridad.
- **Si se rescata:** Luis Alberto Santana ([jackboot7](https://github.com/jackboot7)) es el autor de esa base. `CONTRIBUTORS.txt` lo agregó él el 9 de septiembre de 2015.

### Repositorio pyve/pycon-site

- **URL:** https://github.com/pyve/pycon-site
- **Por qué quedó fuera:** 196 commits, pero todos entre el 23 de julio y el 24 de octubre de 2012. Es el sitio del PyConVE 2012, intenso y corto. 0 estrellas, 2 forks. La conferencia sí queda documentada en el sitio viejo, en las fotos de `materiales-eventos` y en el correo a python.org.
- **Si se rescata:** Israel Fermín Montilla ([iferminm](https://github.com/iferminm)) tiene 98 commits. También hay volumen sin usuario de GitHub resuelto: horacio (41), fernando (26) y Mauricio Reyes (22). Carlos Zager ([czager](https://github.com/czager)) tiene 9, en julio de 2012.

### Bot de Telegram, pyve/PyVenezuelaBot

- **URL:** https://github.com/pyve/PyVenezuelaBot
- **Por qué quedó fuera:** busca paquetes en PyPI y los manda a Telegram. 37 commits. Casi todos son del 15 al 18 de marzo de 2016. En 2019 solo hay un bump de `requests` y el merge. 0 estrellas, 2 forks.
- **Si se rescata:** Juan Molero ([DrBomb](https://github.com/DrBomb), en los commits también Juan Molero) hizo la versión inicial y el `/help` (10 commits ese 16 y 17 de marzo). Nhomar Hernández ([nhomar](https://github.com/nhomar)) lo siguió el 17 y 18 de marzo (24 commits: token, formato, Travis). Santiago Zarate tiene el merge del bump de 2019, nada más. Carlos Celis Flen-Bers tiene un commit, «Update bot.py», el 17 de marzo de 2016.

### Imagen institucional, concurso de logotipos

- **URL:** https://github.com/pyve/imagen-institucional
- **Por qué quedó fuera:** 2 commits el 22 de febrero de 2016, los dos de Carlos Gustavo Ruiz. Es el concurso, no un repo que haya seguido.
- **Si se rescata:** las carpetas traen propuestas a nombre de Axel Díaz, Carlos Ruiz, David Hernández y Francisco Palm. El README de cada propuesta está en el repo; no se les sumó un usuario de GitHub que el archivo no escriba, salvo donde ya está verificado por otros repos: Carlos Gustavo Ruiz ([carlosgruiz-dev](https://github.com/carlosgruiz-dev)), David Hernández ([davidhdz](https://github.com/davidhdz)), Francisco Palm ([map0logo](https://github.com/map0logo)) y Axel Díaz ([axeliodiaz](https://github.com/axeliodiaz)).

### Facebook, python.ve

- **URL:** https://www.facebook.com/python.ve
- **Por qué quedó fuera:** la página existe y el sitio viejo la enlaza en contactos. La meta descripción dice «Python Venezuela. 421 followers. Grupo de usuarios de Python de Venezuela». Sin sesión no se vio el muro ni una fecha de publicación, así que el único número verificado es 421 seguidores. Con eso no se sostiene que la página haya seguido activa.

### LinkedIn, Fundación Python de Venezuela

- **URL que publica el sitio viejo:** https://www.linkedin.com/company/fundación-python-de-venezuela (está en `content/contactos/contents.lr`)
- **Por qué quedó fuera:** el 29 de noviembre de 2026 la página respondió 403, detrás de un reto de Cloudflare. No se pudo confirmar que siga visible ni un número de seguidores. Una ficha de terceros menciona 124 seguidores; ese número no se usa.

## Actividad baja

Estos estaban en el inventario o pegados a él, y no dan para rescatarlos como archivo:

- `pyve/empresas`: 1 commit, el 3 de diciembre de 2019, de Leonardo J. Caballero G. El README es el título y nada más. 1 estrella.
- `pyve/pytweetbot`: 6 commits, del 7 de septiembre al 3 de octubre de 2012, todos de Israel Fermín Montilla. Un bot de Twitter de un mes.
- `pyve/pyve-killer-turpial-bot`: 11 commits, del 2 al 4 de septiembre de 2013, entre Carlos Gustavo Ruiz, Israel Fermín Montilla y Wil Alvarez.
- El resto de la organización (tema y política vacíos de PyCon, forks de un día, `pyve/site` como propuesta en Odoo, `jobs-on-fire` en noviembre de 2014) no llega al mismo umbral. No se inventaron cuentas ni repos fuera de lo que se pudo abrir.

## Qué no coincidió con notas anteriores

- Lo de «861 mensajes» de la lista es, en la interfaz actual, 861 conversaciones («1–30 of 861»). Los mensajes dentro de cada hilo no se contaron.
- El canal de YouTube anuncia 9 videos y la lista pública de subidas tiene 4.
- Telegram se había anotado en unos 300 miembros. La vista del 29 de noviembre de 2026 decía 299 miembros y 38 en línea.
- Facebook, LinkedIn y el acceso de publicación en X no se pudieron confirmar más allá de lo escrito en cada ficha. Las cuentas de X sí se leen; no se probó si alguien puede publicar en ellas.
- https://pyve.github.io/ ya no muestra el sitio de 2019. Redirige al sitio actual.
