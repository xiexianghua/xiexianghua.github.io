"""宣传页的本地预览服务：提供本目录的静态文件，禁用缓存，改完文件刷新就能看到。

本目录是完整的静态站点（字体已子集化放在 fonts/ 里），可以原样部署到任何静态托管。

用法：python serve.py [端口]，默认 4176，只监听本机。
"""
import functools
import http.server
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4176
    handler = functools.partial(Handler, directory=str(ROOT))
    http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
