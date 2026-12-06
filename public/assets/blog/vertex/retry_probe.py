"""Count how many HTTP requests google-genai sends when the server always answers 429.

A local stub server stands in for the API; no real endpoint, key or credential is used.
Three client modes are tried: Gemini Developer API key, enterprise=True (the current flag
for the platform formerly called Vertex AI) and vertexai=True (the older flag).
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import google.auth.credentials as gac
from google import genai
from google.genai import errors, types

HITS = []


class Always429(BaseHTTPRequestHandler):
    def do_POST(self):
        HITS.append(self.path)
        body = json.dumps({"error": {"code": 429, "message": "Resource exhausted, please try again later.",
                                     "status": "RESOURCE_EXHAUSTED"}}).encode()
        self.send_response(429)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


server = HTTPServer(("127.0.0.1", 0), Always429)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"


class FakeCredentials(gac.Credentials):
    """Static credentials so that the platform modes need no Google account."""

    def __init__(self):
        super().__init__()
        self.token = "fake"
        self.expiry = None

    def refresh(self, request):
        pass

    @property
    def valid(self):
        return True


MODES = {
    "api key": lambda o: genai.Client(api_key="local-test", http_options=o),
    "enterprise=True": lambda o: genai.Client(enterprise=True, project="p", location="global",
                                              credentials=FakeCredentials(), http_options=o),
    "vertexai=True": lambda o: genai.Client(vertexai=True, project="p", location="global",
                                            credentials=FakeCredentials(), http_options=o),
}


def options(retry):
    return types.HttpOptions(base_url=base, retry_options=retry)


RETRY = {
    "no retry_options": None,
    "HttpRetryOptions(attempts=3)": types.HttpRetryOptions(attempts=3, initial_delay=0.01, max_delay=0.05),
}


def probe():
    """Return [(mode, retry label, requests sent, error code, error status)]."""
    rows = []
    for mode, make in MODES.items():
        for label, retry in RETRY.items():
            HITS.clear()
            client = make(options(retry))
            try:
                client.models.generate_content(model="any-model", contents="hello")
            except errors.ClientError as e:
                rows.append((mode, label, len(HITS), e.code, e.status))
    return rows


if __name__ == "__main__":
    for mode, label, sent, code, status in probe():
        print(f"{mode:16s} {label:30s} requests sent: {sent}  raised ClientError code={code} status={status}")
    server.shutdown()
