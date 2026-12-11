"""本地预览：提供仓库根目录的静态文件，禁用缓存，改完重新生成刷新就能看到。

和 GitHub Pages 一样：找不到的地址返回 404.html，下划线开头的目录（_src 等）不提供。
用法：python _src/serve.py [端口]，默认 4177，只监听本机。
"""
import functools
import http.server
import pathlib
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_head(self):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        hidden = any(part.startswith(("_", ".")) for part in path.split("/") if part)
        target = ROOT / path.lstrip("/")
        if hidden or not (target.is_file() or (target / "index.html").is_file()):
            body = (ROOT / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return None
        return super().send_head()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4177
    handler = functools.partial(Handler, directory=str(ROOT))
    http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
