"""把长图页导出成一张 JPEG：本目录的 pixelgrade-long.jpg。

做法：临时起一个只监听本机的静态服务；先用无界面 Chrome 读出页面高度，再按 2 倍像素
分段截图（页面整体往上平移，一段一段截），用 Pillow 拼起来、缩到目标宽度、存成 JPEG。
分段是因为整页一次截会超过 Chrome 单张截图的像素上限。需要本机装有 Chrome（或 Edge）和 Pillow。

用法：python export.py [--width 1080] [--quality 90]
"""
import argparse
import functools
import http.server
import pathlib
import re
import subprocess
import sys
import tempfile
import threading

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
SITE = HERE.parent  # 产品页源文件夹（_src/pixelgrade），长图页要用到上一级的样式和字体
OUT = HERE / "pixelgrade-long.jpg"
PAGE_W = 1080
CHUNK_H = 2000
SCALE = 2

sys.path.insert(0, str(SITE / "share"))
from export import find_browser  # noqa: E402  配图导出脚本里找浏览器的函数


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def chrome(browser, profile, *args, capture=False):
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        f"--user-data-dir={profile}",
        "--virtual-time-budget=10000",
        *args,
    ]
    r = subprocess.run(cmd, check=True, capture_output=True, timeout=180)
    return r.stdout.decode("utf-8", "replace") if capture else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=1080, help="导出宽度（像素），默认 1080")
    ap.add_argument("--quality", type=int, default=90, help="JPEG 质量，默认 90")
    args = ap.parse_args()

    browser = find_browser()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/long/?export=1"

    try:
        with tempfile.TemporaryDirectory() as tmp:
            profile = pathlib.Path(tmp) / "profile"
            dom = chrome(browser, profile, f"--window-size={PAGE_W},{CHUNK_H}", "--dump-dom", base, capture=True)
            m = re.search(r'data-height="(\d+)"', dom)
            if not m or 'data-ready="1"' not in dom:
                sys.exit("没读到页面高度：页面里的图片或字体没加载完。")
            height = int(m.group(1))

            parts = []
            for i, y in enumerate(range(0, height, CHUNK_H)):
                shot = pathlib.Path(tmp) / f"part-{i}.png"
                chrome(
                    browser,
                    profile,
                    f"--force-device-scale-factor={SCALE}",
                    f"--window-size={PAGE_W},{CHUNK_H}",
                    f"--screenshot={shot}",
                    f"{base}&y={y}",
                )
                with Image.open(shot) as im:
                    keep = min(CHUNK_H, height - y) * SCALE
                    parts.append(im.convert("RGB").crop((0, 0, PAGE_W * SCALE, keep)))

            full = Image.new("RGB", (PAGE_W * SCALE, height * SCALE), (252, 252, 252))
            y = 0
            for p in parts:
                full.paste(p, (0, y))
                y += p.height
            out_h = round(height * args.width / PAGE_W)
            full = full.resize((args.width, out_h), Image.LANCZOS)
            full.save(OUT, "JPEG", quality=args.quality, optimize=True, progressive=True, subsampling=0)
            print(f"{OUT.name}  {args.width} x {out_h}  {OUT.stat().st_size // 1024} KB")
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
