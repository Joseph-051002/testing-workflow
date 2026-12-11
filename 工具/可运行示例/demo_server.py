"""Dependency-free, localhost-only demo API and page."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


HTML = """<!doctype html><html lang='zh-CN'><meta charset='utf-8'>
<title>测试演示页</title><body><h1>测试演示页</h1>
<label for='name'>名称</label><input id='name'>
<button id='submit'>提交</button><p id='result' role='status'></p>
<script>document.querySelector('#submit').addEventListener('click', () => {
  const value = document.querySelector('#name').value.trim();
  document.querySelector('#result').textContent = value ? `你好，${value}` : '请输入名称';
});</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            data, content_type, status = HTML.encode(), "text/html; charset=utf-8", 200
        elif self.path == "/health":
            data, content_type, status = json.dumps({"status": "ok"}).encode(), "application/json", 200
        elif self.path == "/items":
            data, content_type, status = json.dumps({"items": [{"id": 1, "name": "demo"}]}).encode(), "application/json", 200
        else:
            data, content_type, status = json.dumps({"error": "not found"}).encode(), "application/json", 404
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("演示服务：http://127.0.0.1:8765", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
