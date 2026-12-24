"""Optional: lets your Nova web page control this PC. Run: python bridge.py"""
import json, secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
import tools

SITE = "https://nissan-thegoat.github.io"
TOKEN = secrets.token_urlsafe(16)

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, text=""):
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", SITE)
        self.send_header("Access-Control-Allow-Headers", "content-type, x-token")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()
        self.wfile.write(text.encode())

    def do_OPTIONS(self):
        self.reply(204 if self.headers.get("Origin") == SITE else 403)

    def do_POST(self):
        if self.headers.get("Origin") != SITE or not secrets.compare_digest(
                self.headers.get("x-token", "").encode(), TOKEN.encode()):
            return self.reply(403, "Wrong site or token")
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if data["name"] == "restore_theme":
            tools.restore_theme()
            return self.reply(200, "Theme restored")
        self.reply(200, tools.run(data["name"], data["args"]))

print("Paste this token into the Nova page:", TOKEN)
HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
