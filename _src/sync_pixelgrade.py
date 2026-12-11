"""把 pixel-grade 仓库里的产品页（docs/landing）同步到本站的 /pixelgrade/。

只复制页面本身要用的文件，并做几处替换，让它成为本站的一页：
  - 字体改用本站共用的 /assets/fonts/（产品页那份字体不复制）
  - 加载全站顶栏和页脚的样式 chrome.css，<head> 里补上分享卡片信息（og:*）
  - 跳到正文的链接后面插入全站顶栏；产品页自己的吸顶导航保留，滚动后贴在最上面
  - 产品页的页脚换成全站页脚（保留“照片和截图由程序生成”和字体许可那句话）
  - 样式和脚本地址加内容指纹，改了文件浏览器会重新取
每一处替换都必须正好命中预期的次数，否则报错停下：产品页结构变了，要先更新这里。
朋友圈配图的封面（share/images/01-cover.jpg）复制成 og.jpg，作为分享时的预览图。

通常由 build.py 调用。也可以单独跑：python _src/sync_pixelgrade.py <docs/landing 目录>
"""
import hashlib
import html
import pathlib
import re
import shutil
import sys

FILES = ["index.html", "icon.svg", "css/landing.css", "js/icons.js", "js/scenes.js", "js/grade.js", "js/landing.js"]
OG_IMAGE = "share/images/01-cover.jpg"


def sub(text, old, new, count=1, where="index.html"):
    n = text.count(old)
    if n != count:
        raise SystemExit(f"{where}: 期望找到 {count} 处 {old!r}，实际 {n} 处。产品页结构改过了，先更新 _src/sync_pixelgrade.py。")
    return text.replace(old, new)


def fingerprint(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8]


def sync(src, out, bar_html, foot_html, chrome_css="/assets/css/chrome.css", site_url=""):
    src, out = pathlib.Path(src), pathlib.Path(out)
    missing = [f for f in FILES if not (src / f).exists()]
    if missing:
        raise SystemExit(f"{src} 里缺这些文件：{missing}")
    if out.exists():
        shutil.rmtree(out)
    for f in FILES[1:]:
        (out / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / f, out / f)
    has_og = (src / OG_IMAGE).exists()
    if has_og:
        shutil.copyfile(src / OG_IMAGE, out / "og.jpg")

    css = (out / "css/landing.css").read_text(encoding="utf-8")
    css = sub(css, 'url("../fonts/', 'url("/assets/fonts/', count=4, where="css/landing.css")
    (out / "css/landing.css").write_text(css, encoding="utf-8", newline="\n")

    h = (src / "index.html").read_text(encoding="utf-8")
    title = html.unescape(re.search(r"<title>([^<]*)</title>", h).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)">', h).group(1))
    page_url = f"{site_url}/pixelgrade/"
    og = "\n".join([
        f'<link rel="canonical" href="{page_url}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{html.escape(title)}">',
        f'<meta property="og:description" content="{html.escape(desc)}">',
        f'<meta property="og:url" content="{page_url}">',
        *([f'<meta property="og:image" content="{site_url}/pixelgrade/og.jpg">',
           '<meta name="twitter:card" content="summary_large_image">'] if has_og else []),
    ])
    h = sub(h, '<link rel="preload" href="fonts/inter-bold.woff"', '<link rel="preload" href="/assets/fonts/inter-bold.woff"')
    h = sub(h, '<link rel="stylesheet" href="css/landing.css">',
            f'<link rel="stylesheet" href="css/landing.css?v={fingerprint(out / "css/landing.css")}">\n'
            f'<link rel="stylesheet" href="{chrome_css}">\n{og}')
    for js in ("icons", "scenes", "grade", "landing"):
        h = sub(h, f'<script src="js/{js}.js"></script>', f'<script src="js/{js}.js?v={fingerprint(out / f"js/{js}.js")}"></script>')
    h = sub(h, '<a class="skip" href="#main">跳到正文</a>\n', f'<a class="skip" href="#main">跳到正文</a>\n{bar_html}\n')
    footers = re.findall(r'<footer class="foot">.*?</footer>', h, flags=re.S)
    if len(footers) != 1:
        raise SystemExit(f"index.html: 期望 1 个 <footer class=\"foot\">，实际 {len(footers)} 个。先更新 _src/sync_pixelgrade.py。")
    h = h.replace(footers[0], foot_html)
    (out / "index.html").write_text(h, encoding="utf-8", newline="\n")
    print(f"pixelgrade/  从 {src} 同步了 {len(FILES)} 个文件")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import build  # 顶栏和页脚的写法在 build.py 里，借用它
    build.SITE = build.json.loads((build.HERE / "site.json").read_text(encoding="utf-8"))
    sync(sys.argv[1], build.ROOT / "pixelgrade", build.bar("pixelgrade"),
         build.foot(note=build.SITE["pixelgrade"]["foot_note"], flush=True),
         chrome_css=build.asset("/assets/css/chrome.css"), site_url=build.SITE["url"])
