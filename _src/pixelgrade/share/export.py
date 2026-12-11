"""把朋友圈配图导出成 JPEG，放到本目录的 images/ 里。

做法：临时起一个只监听本机的静态服务，用无界面的 Chrome 按 2 倍像素截下每一张（?card=N），
再用 Pillow 缩到目标边长、存成 JPEG。需要本机装有 Chrome（或 Edge）和 Pillow。

用法：python export.py [--size 1440] [--quality 92]
"""
import argparse
import functools
import http.server
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
SITE = HERE.parent  # 产品页源文件夹（_src/pixelgrade），配图页要用到上一级的样式、字体和脚本
OUT = HERE / "images"

CARDS = [
    (1, "01-cover"),
    (2, "02-auto-grade"),
    (3, "03-connect"),
    (4, "04-shoot"),
    (5, "05-library"),
    (6, "06-grading-tools"),
]

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
]


def find_browser():
    for b in BROWSERS:
        if os.path.isabs(b) and os.path.exists(b):
            return b
        if not os.path.isabs(b) and shutil.which(b):
            return shutil.which(b)
    sys.exit("没找到 Chrome 或 Edge。")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=1440, help="导出的边长（像素），默认 1440")
    ap.add_argument("--quality", type=int, default=92, help="JPEG 质量，默认 92")
    args = ap.parse_args()

    browser = find_browser()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    OUT.mkdir(exist_ok=True)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            for n, name in CARDS:
                shot = pathlib.Path(tmp) / f"{name}.png"
                subprocess.run(
                    [
                        browser,
                        "--headless=new",
                        "--disable-gpu",
                        "--hide-scrollbars",
                        "--no-first-run",
                        "--no-default-browser-check",
                        f"--user-data-dir={pathlib.Path(tmp) / 'profile'}",
                        "--force-device-scale-factor=2",
                        "--window-size=1080,1080",
                        "--virtual-time-budget=8000",
                        f"--screenshot={shot}",
                        f"http://127.0.0.1:{port}/share/?card={n}",
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=120,
                )
                with Image.open(shot) as im:
                    if im.size != (2160, 2160):
                        sys.exit(f"{name}: 截图尺寸是 {im.size}，不是 2160 × 2160。")
                    im = im.convert("RGB").resize((args.size, args.size), Image.LANCZOS)
                    dest = OUT / f"{name}.jpg"
                    im.save(dest, "JPEG", quality=args.quality, optimize=True, progressive=True, subsampling=0)
                print(f"{dest.relative_to(HERE)}  {dest.stat().st_size // 1024} KB")
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
