"""把 PixelGrade 产品页（源文件在 _src/pixelgrade/）生成为本站首页。

页面写到网站根目录的 index.html，样式、脚本、图标和分享图放到 /assets/pixelgrade/。
复制时做几处替换，让它成为本站的一页：
  - 字体改用本站共用的 /assets/fonts/（源文件夹里那份字体只给单独预览和出图用）
  - 样式、脚本、图标改成 /assets/pixelgrade/ 下的地址，并加内容指纹，改了文件浏览器会重新取
  - 加载全站顶栏和页脚的样式 chrome.css，<head> 里补上 canonical 和分享卡片信息（og:*）
  - 跳到正文的链接后面插入全站顶栏；产品页自己的吸顶导航保留，滚动后贴在最上面
  - 产品页的页脚换成全站页脚（保留“照片和截图由程序生成”和字体许可那句话）
每一处替换都必须正好命中预期的次数，否则报错停下：产品页结构变了，要先更新这里。
朋友圈配图的封面（share/images/01-cover.jpg）复制成 og.jpg，作为分享时的预览图。

改产品页：直接改 _src/pixelgrade/ 里的文件（可以用里面的 serve.py 单独预览），然后跑 python _src/build.py。
"""
import hashlib
import html
import pathlib
import re
import shutil

ASSETS = ["icon.svg", "css/landing.css", "js/icons.js", "js/scenes.js", "js/grade.js", "js/landing.js"]
OG_IMAGE = "share/images/01-cover.jpg"


def sub(text, old, new, count=1, where="index.html"):
    n = text.count(old)
    if n != count:
        raise SystemExit(f"{where}: 期望找到 {count} 处 {old!r}，实际 {n} 处。产品页结构改过了，先更新 _src/sync_pixelgrade.py。")
    return text.replace(old, new)


def fingerprint(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8]


def sync(src, page, assets, assets_url, bar_html, foot_html, chrome_css, site_url):
    """src：产品页源文件夹；page：生成的页面文件；assets / assets_url：静态文件的目录和对应网址。"""
    src, page, assets = pathlib.Path(src), pathlib.Path(page), pathlib.Path(assets)
    missing = [f for f in ["index.html", OG_IMAGE, *ASSETS] if not (src / f).exists()]
    if missing:
        raise SystemExit(f"{src} 里缺这些文件：{missing}")
    if assets.exists():
        shutil.rmtree(assets)
    for f in ASSETS:
        (assets / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / f, assets / f)
    shutil.copyfile(src / OG_IMAGE, assets / "og.jpg")

    css = (assets / "css/landing.css").read_text(encoding="utf-8")
    css = sub(css, 'url("../fonts/', 'url("/assets/fonts/', count=4, where="css/landing.css")
    (assets / "css/landing.css").write_text(css, encoding="utf-8", newline="\n")

    def url(f):
        return f"{assets_url}/{f}?v={fingerprint(assets / f)}"

    h = (src / "index.html").read_text(encoding="utf-8")
    title = html.unescape(re.search(r"<title>([^<]*)</title>", h).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)">', h).group(1))
    og = "\n".join([
        f'<link rel="canonical" href="{site_url}/">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{html.escape(title)}">',
        f'<meta property="og:description" content="{html.escape(desc)}">',
        f'<meta property="og:url" content="{site_url}/">',
        f'<meta property="og:image" content="{site_url}{assets_url}/og.jpg">',
        '<meta name="twitter:card" content="summary_large_image">',
    ])
    h = sub(h, 'href="icon.svg"', f'href="{url("icon.svg")}"')
    h = sub(h, '<link rel="preload" href="fonts/inter-bold.woff"', '<link rel="preload" href="/assets/fonts/inter-bold.woff"')
    h = sub(h, '<link rel="stylesheet" href="css/landing.css">',
            f'<link rel="stylesheet" href="{url("css/landing.css")}">\n'
            f'<link rel="stylesheet" href="{chrome_css}">\n{og}')
    for js in ("icons", "scenes", "grade", "landing"):
        h = sub(h, f'<script src="js/{js}.js"></script>', f'<script src="{url(f"js/{js}.js")}"></script>')
    h = sub(h, '<a class="skip" href="#main">跳到正文</a>\n', f'<a class="skip" href="#main">跳到正文</a>\n{bar_html}\n')
    footers = re.findall(r'<footer class="foot">.*?</footer>', h, flags=re.S)
    if len(footers) != 1:
        raise SystemExit(f"index.html: 期望 1 个 <footer class=\"foot\">，实际 {len(footers)} 个。先更新 _src/sync_pixelgrade.py。")
    h = h.replace(footers[0], foot_html)
    page.write_text(h, encoding="utf-8", newline="\n")
    print(f"首页 index.html 和 {assets_url}/  从 {src} 生成")
