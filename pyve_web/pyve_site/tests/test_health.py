"""Pruebas de la sonda /healthz/ y del comando que la consulta desde el contenedor."""

import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from django.core.exceptions import DisallowedHost
from django.test import SimpleTestCase, override_settings

from entrypoints import ContainerHealthcheck, cli_run_healthcheck
from pyve_web.health import HEALTHCHECK_BODY


class ProbeReply(BaseHTTPRequestHandler):
    """Contesta en local con el código que la prueba dejó en la clase."""

    status_code = 200

    def do_GET(self) -> None:
        """Devuelve un cuerpo corto. El código sale de status_code."""
        body = b'ok'
        self.send_response(self.status_code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        """No escribe el access log mientras corren las pruebas."""
        return


class HealthcheckTests(SimpleTestCase):
    """La sonda responde antes de que Django revise el host."""

    def test_healthz_answers_ok(self) -> None:
        """GET /healthz/ devuelve 200 y el cuerpo ok."""
        response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, HEALTHCHECK_BODY.encode())
        self.assertEqual(response['Content-Type'].split(';')[0], 'text/plain')

    def test_bare_path_is_also_the_probe(self) -> None:
        """/healthz, sin la barra final, también es la sonda."""
        response = self.client.get('/healthz')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, HEALTHCHECK_BODY.encode())

    @override_settings(ALLOWED_HOSTS=['www.python.org.ve'])
    def test_unlisted_host_still_gets_the_probe(self) -> None:
        """Un Host que el sitio no tiene en la lista no tumba la sonda."""
        response = self.client.get('/healthz/', HTTP_HOST='172.19.0.8')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, HEALTHCHECK_BODY.encode())

    @override_settings(ALLOWED_HOSTS=['www.python.org.ve'])
    def test_other_paths_still_reject_an_unlisted_host(self) -> None:
        """El resto de las rutas sigue rechazando un Host que no está permitido."""
        with self.assertRaises(DisallowedHost):
            self.client.get('/', HTTP_HOST='172.19.0.8')

    def test_post_is_not_a_probe(self) -> None:
        """Un POST no se responde como sonda."""
        response = self.client.post('/healthz/')
        self.assertEqual(response.status_code, 405)


class ContainerHealthcheckTests(SimpleTestCase):
    """run_healthcheck sale en 0 solo cuando /healthz/ responde 200."""

    def listen(self, status_code: int) -> ThreadingHTTPServer:
        """Abre un servidor en un puerto libre y lo deja sirviendo."""
        ProbeReply.status_code = status_code
        server = ThreadingHTTPServer(('127.0.0.1', 0), ProbeReply)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server

    def test_ok_answers_zero(self) -> None:
        """Un 200 deja la sonda en cero, que es lo que usa el HEALTHCHECK."""
        server = self.listen(status_code=200)
        port = server.server_address[1]
        try:
            self.assertEqual(ContainerHealthcheck(port=port).run(), 0)
            with patch.dict(os.environ, {'PORT': str(port)}):
                with self.assertRaises(SystemExit) as raised:
                    cli_run_healthcheck()
            self.assertEqual(raised.exception.code, 0)
        finally:
            server.shutdown()
            server.server_close()

    def test_anything_else_answers_one(self) -> None:
        """Otra respuesta, o un puerto cerrado, sale en uno."""
        server = self.listen(status_code=500)
        port = server.server_address[1]
        try:
            self.assertEqual(ContainerHealthcheck(port=port).run(), 1)
            with patch.dict(os.environ, {'PORT': str(port)}):
                with self.assertRaises(SystemExit) as raised:
                    cli_run_healthcheck()
            self.assertEqual(raised.exception.code, 1)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(ContainerHealthcheck(port=9).run(), 1)
