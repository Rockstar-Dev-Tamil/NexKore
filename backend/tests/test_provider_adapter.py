"""Tests for OpenAI-compatible provider requests and failure redaction."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from backend.providers.openai_compatible import ChatMessage, OpenAICompatibleProvider, ProviderConfig, ProviderError


class Secrets:
    def __init__(self, token=None): self.token=token
    def get(self, key): return self.token
    def set(self, key, value): self.token=value
    def delete(self, key): self.token=None


class ProviderHandler(BaseHTTPRequestHandler):
    response_code=200
    response_body={"choices":[{"message":{"content":"connected"}}]}
    request_headers=None
    request_body=None
    def do_POST(self):
        size=int(self.headers.get("Content-Length","0"))
        type(self).request_headers=dict(self.headers.items())
        type(self).request_body=json.loads(self.rfile.read(size))
        data=json.dumps(type(self).response_body).encode()
        self.send_response(type(self).response_code)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, format, *args): pass


class ProviderAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),ProviderHandler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}/v1"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(timeout=2)
    def setUp(self):
        ProviderHandler.response_code=200
        ProviderHandler.response_body={"choices":[{"message":{"content":"connected"}}]}
        self.secrets=Secrets("secret-do-not-log")
        self.provider=OpenAICompatibleProvider(ProviderConfig("test","Local test",self.base,"unit-model"),self.secrets)
    def test_request_uses_saved_secret_and_requested_json_mode(self):
        result=self.provider.generate([ChatMessage("user","plan this")],json_mode=True,max_tokens=64)
        self.assertEqual(result,"connected")
        self.assertEqual(ProviderHandler.request_headers["Authorization"],"Bearer secret-do-not-log")
        self.assertEqual(ProviderHandler.request_body["model"],"unit-model")
        self.assertEqual(ProviderHandler.request_body["response_format"],{"type":"json_object"})
        self.assertEqual(ProviderHandler.request_body["max_tokens"],64)
    def test_authentication_errors_never_echo_response_body_or_token(self):
        ProviderHandler.response_code=401
        ProviderHandler.response_body={"error":"bad secret-do-not-log"}
        with self.assertRaises(ProviderError) as caught:
            self.provider.generate([ChatMessage("user","test")])
        self.assertNotIn("secret-do-not-log",str(caught.exception))
        self.assertEqual(str(caught.exception),"Provider authentication failed. Check the saved credential.")
    def test_remote_plain_http_and_embedded_credentials_are_rejected(self):
        with self.assertRaisesRegex(ValueError,"HTTPS"):
            ProviderConfig("remote","Remote","http://example.com/v1","m").validated()
        with self.assertRaisesRegex(ValueError,"credentials"):
            ProviderConfig("bad","Bad","https://user:pass@example.com/v1","m").validated()

if __name__ == "__main__": unittest.main()
