import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch
import bridge


class TestBridge(unittest.TestCase):
    def test_request(self):
        with bridge.ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler) as server:
            server.host = "127.0.0.1:%d" % server.server_port
            server.prefix = "/test"
            server.parser = ""
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.shutdown)
            client = HTTPConnection(server.host, timeout=3)
            client.request("GET", "/test.js?v=1")
            self.assertIn(("http://" + server.host + "/test/add").encode(), client.getresponse().read())
            magnet = "magnet:?xt=urn:btih:" + "a"*40
            with patch("bridge.subprocess.Popen") as launch:
                for path, body, status in [
                    ("/wrong/add", magnet, 403),
                    ("/test/add", "file:///test", 422),
                    ("/test/add", magnet + "\n--help", 422),
                    ("/test/add", magnet, 202)
                ]:
                    client.request("POST", path, body)
                    with client.getresponse() as response:
                        self.assertEqual(response.status, status)
                launch.assert_called_once_with([str(bridge.QB), "--skip-dialog=true", magnet])
            server.shutdown()

    def test_parser(self):
        origin = "https://parser.example"
        self.assertTrue(bridge.allowed(origin + "/get?id=42", origin))
        self.assertFalse(bridge.allowed(origin + ".invalid/get", origin))
        self.assertFalse(bridge.allowed(origin + "/get", ""))
