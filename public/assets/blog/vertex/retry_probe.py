"""Count how many HTTP requests google-genai sends when the server always answers 429.

A local stub server stands in for the API; no real endpoint or key is used.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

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

cases = {
    "no retry_options": types.HttpOptions(base_url=base),
    "HttpRetryOptions(attempts=3)": types.HttpOptions(
        base_url=base,
        retry_options=types.HttpRetryOptions(attempts=3, initial_delay=0.01, max_delay=0.05)),
}
for label, http_options in cases.items():
    HITS.clear()
    client = genai.Client(api_key="local-test", http_options=http_options)
    try:
        client.models.generate_content(model="any-model", contents="hello")
    except errors.ClientError as e:
        print(f"{label:30s} requests sent: {len(HITS)}  raised ClientError code={e.code} status={e.status}")
server.shutdown()
