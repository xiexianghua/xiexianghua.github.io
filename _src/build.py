"""生成整个网站：读 _src/site.json、_src/albums.json 和 _src/templates/，把页面写到仓库根目录。

生成的东西（都不要手改，改源文件后重跑）：
  index.html                 首页
  photos/index.html          作品：全部拍摄
  photos/<组>/index.html     每组照片（照片文件本身由 photos.py / import_old.py 生成）
  about/index.html  404.html  sitemap.xml  robots.txt
  pixelgrade/                产品页，从 pixel-grade 仓库的 docs/landing 同步（sync_pixelgrade.py）
  旧网站地址的跳转页          旧单图页 → 对应的组和序号；/work/、/tags/… → /photos/

用法：
  python _src/build.py            生成
  python _src/build.py --check    生成后检查：站内链接和图片都找得到，跳转页指向的照片存在
GitHub Pages 用 Jekyll 发布，下划线开头的 _src/ 不会被发布出去。
"""
import argparse
import collections
import datetime as dt
import hashlib
import html
import html.parser
import json
import pathlib
import re
import string
import sys
import urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import sync_pixelgrade  # noqa: E402

E = html.escape
OLD_SECTIONS = ["work", "tags/archive", "tags/flower", "tags/nature", "tags/people", "tags/work"]

ICONS = {
    "mail": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M4 7.5l8 5.5 8-5.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    "unsplash": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.5 3.5h7v5h-7zM3.5 11h5v4.5h7V11h5v9.5h-17z" fill="currentColor"/></svg>',
    "instagram": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="5" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="17.2" cy="6.8" r="1.2" fill="currentColor"/></svg>',
    "weibo": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10.2 19.5c-4 0-7.2-1.9-7.2-4.6 0-1.5 1-3.3 2.6-4.9 2.2-2.2 4.8-3.2 5.8-2.2.4.4.5 1.2.2 2.1-.1.4.4.2.4.2 1.9-.8 3.6-.8 4.2.1.3.5.3 1.1 0 1.8-.1.3 0 .4.3.5 1.3.4 2.7 1.4 2.7 3 0 2.4-3.5 4-9 4z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M16.5 4.5a4 4 0 014 4M16 7.2a1.6 1.6 0 011.8 1.6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
    "prev": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "next": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "close": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
}

# 产品页图标（和 pixel-grade 仓库 docs/landing 里的一致），首页的 PixelGrade 卡片用
PG_MARK = ('<svg class="h-pg-mark" viewBox="0 0 512 512" aria-hidden="true">'
           '<path fill="currentColor" fill-rule="evenodd" d="M117 317V94A4 4 0 0 1 121 90H270A123 123 0 0 1 393 213A123 123 0 0 1 270 336H217.32L175.58 363.83L150.83 347.33L217.32 303H270A90 90 0 0 0 360 213A90 90 0 0 0 270 123H155V291.67ZM130.5 101H178V112H141.5V148.5H130.5ZM213.99 292L131 347.33L175.58 377.05L217.32 349.22V363.64L175.58 391.47L139.55 367.45A5.5 5.5 0 0 0 133.45 376.6L175.58 404.69L217.32 376.86V392A28 28 0 0 1 189.32 420H121A4 4 0 0 1 117 416V330.22L217.83 263H270A50 50 0 0 0 320 213A50 50 0 0 0 270 163H198V263L166 284.33V134H270A79 79 0 0 1 349 213A79 79 0 0 1 270 292Z"/>'
           '<path fill="none" stroke="currentColor" stroke-width="5.5" stroke-linecap="round" d="M218 250C226.37 235.51 244.28 228.22 260 222.5C275.72 216.78 293.63 209.49 302 195"/>'
           '<path fill="currentColor" d="M210 250a8 8 0 1 0 16 0a8 8 0 1 0 -16 0ZM252 222.5a8 8 0 1 0 16 0a8 8 0 1 0 -16 0ZM294 195a8 8 0 1 0 16 0a8 8 0 1 0 -16 0Z"/></svg>')


# ---------------------------------------------------------------- 小工具

def asset(path):
    """静态文件地址加上内容指纹，改了文件浏览器就会重新取。"""
    digest = hashlib.sha1((ROOT / path.lstrip("/")).read_bytes()).hexdigest()[:8]
    return f"{path}?v={digest}"


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def title_html(t):
    """标题里用“ · ”分开的几段各自不断行。"""
    return " · ".join(f'<span class="ph">{E(x)}</span>' for x in t.split(" · "))


def date_cn(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.year} 年 {d.month} 月 {d.day} 日"


def date_dot(iso):
    return iso.replace("-", ".")


def img_url(album, p, size=""):
    return f"/photos/{album['slug']}/{p['file']}{size}.jpg"


def srcset(album, p):
    return (f"{img_url(album, p, '-s')} {p['s'][0]}w, {img_url(album, p, '-m')} {p['m'][0]}w, "
            f"{img_url(album, p)} {p['w']}w")


def alt(album, n):
    return f"{album['title']}，第 {n} 张"


def camera(album):
    c = collections.Counter(p["camera"] for p in album["photos"] if p.get("camera"))
    return c.most_common(1)[0][0] if c else ""


def photo_info(album, p):
    out = [date_cn(p.get("taken") or album["date"])]
    if p.get("camera"):
        out.append(p["camera"])
    if p.get("focal"):
        out.append(f"{p['focal']} mm")
    if p.get("shutter"):
        out.append(f"{p['shutter']} s")
    if p.get("aperture"):
        out.append(f"f/{p['aperture']:g}")
    if p.get("iso"):
        out.append(f"ISO {p['iso']}")
    return out


# ---------------------------------------------------------------- 顶栏、页脚、版式

def bar(current=""):
    links = [("photos", "/photos/", "摄影"), ("pixelgrade", "/pixelgrade/", "PixelGrade"), ("about", "/about/", "关于")]
    items = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if key == current else ""}>{label}</a>' for key, href, label in links)
    return (f'<header class="s-bar"><div class="s-wrap s-bar-row">'
            f'<a class="s-name" href="/">{E(SITE["name"])}</a>'
            f'<nav class="s-links" aria-label="网站">{items}</nav></div></header>')


def foot(note="", flush=False):
    year = dt.date.today().year
    social = "".join(
        f'<a href="{E(s["url"])}" aria-label="{E(s["label"])}" title="{E(s["label"])}"'
        f'{"" if s["url"].startswith("mailto:") else " target=\"_blank\" rel=\"noopener\""}>{ICONS[s["id"]]}</a>'
        for s in SITE["social"])
    note_html = f'<p class="s-wrap s-foot-note">{note}</p>' if note else ""
    return (f'<footer class="s-foot{" s-flush" if flush else ""}"><div class="s-wrap s-foot-row">'
            f'<span class="s-foot-name">{E(SITE["name"])}</span>'
            f'<span class="s-foot-copy">© {SITE["since"]}–{year} {E(SITE["owner"])}</span>'
            f'<span class="s-social">{social}</span></div>{note_html}</footer>')


LAYOUT = string.Template((HERE / "templates" / "layout.html").read_text(encoding="utf-8"))


def page(rel, *, title, body, description=None, current="", image=None, scripts="", og_title=None):
    path = "/" + rel.removesuffix("index.html")
    out = LAYOUT.substitute(
        title=E(title),
        og_title=E(og_title or title),
        description=E(description or SITE["description"]),
        site_name=E(SITE["name"]),
        url=E(SITE["url"] + urllib.parse.quote(path)),
        image=E(SITE["url"] + (image or HOME_IMAGE)),
        css_base=asset("/assets/css/base.css"),
        css_chrome=asset("/assets/css/chrome.css"),
        css_site=asset("/assets/css/site.css"),
        bar=bar(current),
        body=body,
        foot=foot(),
        scripts=scripts,
    )
    write(rel, out)
    PAGES.append(path)


# ---------------------------------------------------------------- 各页

def build_home():
    picks = []
    for slug, n in SITE["featured"]:
        a = BY_SLUG[slug]
        p = a["photos"][n - 1]
        picks.append(
            f'<a href="/photos/{slug}/#{n}"><img src="{img_url(a, p, "-m")}" srcset="{srcset(a, p)}" '
            f'sizes="(max-width: 1080px) 50vw, 28vw" width="{p["m"][0]}" height="{p["m"][1]}" '
            f'alt="{E(alt(a, n))}" loading="lazy" decoding="async"></a>')
    cols = [picks[0::2], picks[1::2]]
    pick_html = "".join(f'<div class="h-pick-col">{"".join(c)}</div>' for c in cols)
    total = sum(len(a["photos"]) for a in ALBUMS)
    pg = SITE["pixelgrade"]
    points = "".join(f"<li>{E(t)}</li>" for t in pg["points"])
    body = f"""
<section class="wrap h-intro">
  <h1 class="h-name">{E(SITE["name"])}</h1>
  <p class="h-lead">{E(SITE["lead"])}</p>
</section>
<div class="wrap h-duo">
  <section class="h-photos" aria-labelledby="hPhotos">
    <div class="h-head"><h2 id="hPhotos">摄影</h2><span class="muted">{len(ALBUMS)} 组 · {total} 张</span><a class="go" href="/photos/">全部作品</a></div>
    <div class="h-pick">{pick_html}</div>
  </section>
  <aside class="h-pg" aria-labelledby="hPg">
    {PG_MARK}
    <p class="h-pg-kicker">PixelGrade · 安卓应用</p>
    <h2 id="hPg">相机拍，<br>手机调。</h2>
    <p>{E(pg["summary"])}</p>
    <ul class="h-pg-points">{points}</ul>
    <a class="btn btn-ink" href="/pixelgrade/">了解 PixelGrade</a>
    <p class="fine">{E(pg["status"])}</p>
  </aside>
</div>
<section class="wrap h-recent" aria-labelledby="hRecent">
  <div class="h-head"><h2 id="hRecent">最近的拍摄</h2></div>
  <ol class="rows">{"".join(row(a) for a in ALBUMS)}</ol>
</section>"""
    page("index.html", title=f'{SITE["name"]}：摄影和 PixelGrade', og_title=SITE["name"], body=body)


def row(a):
    c = a["photos"][a["cover"] - 1]
    return (f'<li><a class="row" href="/photos/{a["slug"]}/">'
            f'<img class="row-img" src="{img_url(a, c, "-s")}" width="{c["s"][0]}" height="{c["s"][1]}" alt="" loading="lazy" decoding="async">'
            f'<span class="row-title">{title_html(a["title"])}</span>'
            f'<span class="row-date">{date_dot(a["date"])}</span>'
            f'<span class="row-n">{len(a["photos"])} 张</span>'
            f'<span class="row-go" aria-hidden="true">→</span></a></li>')


def build_photos():
    items = []
    for i, a in enumerate(ALBUMS):
        c = a["photos"][a["cover"] - 1]
        cam = camera(a)
        items.append(f"""
  <li class="p-album{" p-album-r" if i % 2 else ""}">
    <a class="p-cover" href="/photos/{a["slug"]}/" tabindex="-1" aria-hidden="true"><img src="{img_url(a, c, "-m")}" srcset="{srcset(a, c)}" sizes="(max-width: 1080px) 100vw, 66vw" width="{c["m"][0]}" height="{c["m"][1]}" alt="" loading="{"eager" if i == 0 else "lazy"}" decoding="async"></a>
    <div class="p-meta">
      <p class="p-date">{date_dot(a["date"])}</p>
      <h2><a href="/photos/{a["slug"]}/">{title_html(a["title"])}</a></h2>
      <p class="p-count">{len(a["photos"])} 张{f" · {E(cam)}" if cam else ""}</p>
      <a class="go" href="/photos/{a["slug"]}/" aria-label="看 {E(a["title"])} 这组">看这组</a>
    </div>
  </li>""")
    body = f"""
<section class="wrap p-head">
  <h1>摄影</h1>
  <p>{E(SITE["photos_lead"])}</p>
</section>
<ol class="wrap p-albums">{"".join(items)}
</ol>"""
    first = ALBUMS[0]
    page("photos/index.html", title=f'摄影 · {SITE["name"]}', body=body, current="photos",
         description=SITE["photos_lead"], image=img_url(first, first["photos"][first["cover"] - 1], "-m"))


def build_album(i, a):
    items, data = [], []
    for n, p in enumerate(a["photos"], 1):
        ar = p["w"] / p["h"]
        items.append(
            f'<a class="a-item" href="{img_url(a, p)}" data-i="{n}" style="--ar:{ar:.4f}">'
            f'<img src="{img_url(a, p, "-s")}" srcset="{img_url(a, p, "-s")} {p["s"][0]}w, {img_url(a, p, "-m")} {p["m"][0]}w" '
            f'sizes="(max-width: 640px) 60vw, (max-width: 1080px) 40vw, 30vw" width="{p["s"][0]}" height="{p["s"][1]}" '
            f'alt="{E(alt(a, n))}" loading="{"eager" if n <= 4 else "lazy"}" decoding="async"></a>')
        data.append({"src": img_url(a, p), "w": p["w"], "h": p["h"], "alt": alt(a, n), "info": photo_info(a, p)})
    newer = ALBUMS[i - 1] if i > 0 else None
    older = ALBUMS[i + 1] if i + 1 < len(ALBUMS) else None
    pager = ""
    if newer:
        pager += f'<a class="prev" href="/photos/{newer["slug"]}/"><span>← 上一组</span><b>{title_html(newer["title"])}</b></a>'
    if older:
        pager += f'<a class="next" href="/photos/{older["slug"]}/"><span>下一组 →</span><b>{title_html(older["title"])}</b></a>'
    cam = camera(a)
    meta = " · ".join(x for x in (date_cn(a["date"]), f'{len(a["photos"])} 张', cam) if x)
    album_json = json.dumps({"photos": data}, ensure_ascii=False).replace("</", "<\\/")
    body = f"""
<section class="wrap a-head">
  <a class="a-back" href="/photos/">← 摄影</a>
  <h1>{title_html(a["title"])}</h1>
  <p class="a-meta">{E(meta)}</p>
</section>
<div class="wrap">
  <div class="a-grid">{"".join(items)}</div>
  <nav class="a-pager" aria-label="其他组">{pager}</nav>
</div>
<div class="viewer" id="viewer" hidden role="dialog" aria-modal="true" aria-label="{E(a["title"])}：看大图">
  <div class="v-top"><span class="v-count" id="vCount" aria-live="polite"></span><button class="btn btn-quiet btn-sm v-close" id="vClose" type="button">{ICONS["close"]}关闭</button></div>
  <div class="v-stage">
    <img class="v-img" id="vImg" alt="">
    <button class="v-nav v-prev" id="vPrev" type="button" aria-label="上一张">{ICONS["prev"]}</button>
    <button class="v-nav v-next" id="vNext" type="button" aria-label="下一张">{ICONS["next"]}</button>
  </div>
  <p class="v-info" id="vInfo"></p>
</div>
<script type="application/json" id="album-data">{album_json}</script>"""
    c = a["photos"][a["cover"] - 1]
    page(f'photos/{a["slug"]}/index.html', title=f'{a["title"]} · 摄影 · {SITE["name"]}', og_title=a["title"],
         description=f'{a["title"]}，{meta}。', body=body, current="photos", image=img_url(a, c, "-m"),
         scripts=f'<script src="{asset("/assets/js/viewer.js")}" defer></script>')


def build_about():
    ab = SITE["about"]
    photo = ""
    if (ROOT / ab["photo"].lstrip("/")).exists():
        photo = f'<figure class="ab-photo"><img src="{ab["photo"]}" alt="{E(ab["photo_alt"])}" decoding="async"></figure>'
    quotes = "".join(f'<p lang="{q["lang"]}">{E(q["text"])}</p>' for q in ab["quotes"])
    hobbies = "".join(f'<li class="pill">{E(h)}</li>' for h in ab["hobbies"])
    contact = "".join(
        f'<li><a href="{E(s["url"])}"{"" if s["url"].startswith("mailto:") else " target=\"_blank\" rel=\"noopener\""}>'
        f'{ICONS[s["id"]]}<b>{E(s["label"])}</b><span>{E(s["handle"])}</span></a></li>' for s in SITE["social"])
    body = f"""
<section class="wrap ab">
  <h1>关于</h1>
  {photo}
  <div class="ab-side">
    <p class="ab-lead">{E(ab["intro"])}</p>
    <blockquote class="ab-quote">{quotes}</blockquote>
  </div>
  <div class="ab-text">
    <h2>喜欢做的事</h2>
    <ul class="ab-pills">{hobbies}</ul>
    <p class="ab-motto">{E(ab["motto"])}</p>
    <h2>在做的东西</h2>
    <p>{E(ab["making"])}</p>
    <a class="go" href="/pixelgrade/">了解 PixelGrade</a>
    <h2>联系我</h2>
    <ul class="ab-contact">{contact}</ul>
  </div>
</section>"""
    page("about/index.html", title=f'关于 · {SITE["name"]}', body=body, current="about",
         description=ab["intro"], image=ab["photo"] if photo else None)


def build_404():
    body = """
<section class="wrap nf">
  <p class="nf-code">404</p>
  <h1>这一页不在了。</h1>
  <p>网站重新做过，旧地址可能已经换了。照片都在作品页里。</p>
  <div class="nf-acts"><a class="btn btn-ink" href="/photos/">看作品</a><a class="btn btn-quiet" href="/">回首页</a></div>
</section>"""
    page("404.html", title=f'找不到这一页 · {SITE["name"]}', body=body)
    PAGES.remove("/404.html")  # 不进 sitemap


REDIRECT = string.Template("""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>已搬到新地址</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="$canonical">
<meta http-equiv="refresh" content="0; url=$target">
<script>location.replace($target_js);</script>
</head>
<body><p>这一页搬到了 <a href="$target">$target_text</a>。</p></body>
</html>
""")


def redirect(old_dir, target, canonical_path):
    write(f"{old_dir}/index.html", REDIRECT.substitute(
        canonical=E(SITE["url"] + canonical_path), target=E(target), target_js=json.dumps(target),
        target_text=E(urllib.parse.unquote(target))))
    REDIRECTS.append((old_dir, target))


def build_redirects():
    for a in ALBUMS:
        for n, p in enumerate(a["photos"], 1):
            for old in p.get("old", []):
                redirect(old, f'/photos/{a["slug"]}/#{n}', f'/photos/{a["slug"]}/')
    for d in OLD_SECTIONS:
        redirect(d, "/photos/", "/photos/")


def build_sitemap():
    today = dt.date.today().isoformat()
    urls = "".join(f"<url><loc>{E(SITE['url'] + urllib.parse.quote(p))}</loc><lastmod>{today}</lastmod></url>\n"
                   for p in PAGES)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n'
                         f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE['url']}/sitemap.xml\n")


def build_pixelgrade():
    src = (ROOT / SITE["pixelgrade_src"]).resolve()
    if not src.is_dir():
        print(f"没找到产品页源文件 {src}，/pixelgrade/ 保持原样")
        return
    sync_pixelgrade.sync(src, ROOT / "pixelgrade", bar("pixelgrade"),
                         foot(note=SITE["pixelgrade"]["foot_note"], flush=True),
                         chrome_css=asset("/assets/css/chrome.css"), site_url=SITE["url"])
    PAGES.append("/pixelgrade/")


# ---------------------------------------------------------------- 检查

class Links(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if v is None:
                continue
            if k in ("href", "src"):
                self.urls.append(v)
            elif k == "srcset":
                self.urls += [part.strip().split(" ")[0] for part in v.split(",") if part.strip()]


def check():
    problems = []
    files = [p for p in ROOT.rglob("*.html") if not any(part.startswith(("_", ".")) for part in p.relative_to(ROOT).parts)]
    for f in files:
        parser = Links()
        parser.feed(f.read_text(encoding="utf-8"))
        for u in parser.urls:
            if re.match(r"^(https?:|mailto:|#|data:|javascript:)", u):
                continue
            path = urllib.parse.unquote(urllib.parse.urlsplit(u).path)
            if not path:
                continue
            target = (ROOT / path.lstrip("/")) if path.startswith("/") else (f.parent / path)
            if path.endswith("/"):
                target = target / "index.html"
            if not target.exists():
                problems.append(f"{f.relative_to(ROOT)}: 找不到 {u}")
    counts = {a["slug"]: len(a["photos"]) for a in ALBUMS}
    for old, target in REDIRECTS:
        m = re.match(r"^/photos/([^/]+)/#(\d+)$", target)
        if m and not (m.group(1) in counts and 1 <= int(m.group(2)) <= counts[m.group(1)]):
            problems.append(f"{old}: 跳转目标 {target} 不存在")
    for p in problems:
        print(p)
    print(f"检查了 {len(files)} 个页面、{len(REDIRECTS)} 个跳转：" + ("没有问题" if not problems else f"{len(problems)} 个问题"))
    return not problems


# ---------------------------------------------------------------- 入口

def main():
    global SITE, ALBUMS, BY_SLUG, HOME_IMAGE, PAGES, REDIRECTS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="生成后检查链接和跳转")
    args = ap.parse_args()

    SITE = json.loads((HERE / "site.json").read_text(encoding="utf-8"))
    ALBUMS = sorted(json.loads((HERE / "albums.json").read_text(encoding="utf-8")), key=lambda a: a["date"], reverse=True)
    BY_SLUG = {a["slug"]: a for a in ALBUMS}
    slug, n = SITE["featured"][0]
    HOME_IMAGE = img_url(BY_SLUG[slug], BY_SLUG[slug]["photos"][n - 1], "-m")
    PAGES, REDIRECTS = [], []

    build_home()
    build_photos()
    for i, a in enumerate(ALBUMS):
        build_album(i, a)
    build_about()
    build_pixelgrade()
    build_404()
    build_redirects()
    build_sitemap()
    print(f"生成了 {len(PAGES) + 1} 个页面、{len(REDIRECTS)} 个跳转页")
    if args.check and not check():
        sys.exit(1)


if __name__ == "__main__":
    main()
