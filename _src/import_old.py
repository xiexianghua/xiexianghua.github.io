"""一次性：把旧站（Hugo + Eternity）的照片导进新站。

读 _src/_old/ 里每个旧单图页（先跑 fetch_old.py 下载），取出标题、标签、拍摄信息和图片；
按标题前缀分组，同一张原图只收一次；照片用 photos.py 缩成三种尺寸放到 photos/<组>/；
结果写进 _src/albums.json。每张照片记下它来自哪些旧页面（old），build.py 用来生成跳转页。

旧页面的拍摄信息（Exif）只属于该页的第一张图；同一页的其他图只记日期。

用法：python _src/import_old.py
"""
import datetime as dt
import html
import pathlib
import re
import shutil
import sys
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from photos import ROOT, process, save_albums  # noqa: E402

OLD = ROOT / "_src" / "_old"

# (日期, 标题前缀) → (新地址, 显示标题)
GROUPS = {
    ("20221218", "爱晚亭"): ("2022-12-aiwanting", "爱晚亭"),
    ("20230304", "望月湖公园"): ("2023-03-wangyuehu", "望月湖公园"),
    ("20230329", "油菜花"): ("2023-03-youcaihua", "油菜花"),
    ("20230403", "烈士公园木绣球"): ("2023-04-lieshi-park", "烈士公园 · 木绣球"),
    ("20230416", "月见草"): ("2023-04-yuejiancao", "月见草"),
}
TITLE = re.compile(r"^(\d{8})(\D+?)-?(\d+)$")
IMG = re.compile(r'<img src="/([^"]+_3000x0_[^"]+)"[^>]*>')
EXIF = re.compile(r"<li>([A-Za-z ]+): ([^<]+)</li>")
TAG = re.compile(r'href=https?://[^/]+/tags/([a-z]+)>#')


def parse_date(s):
    return dt.datetime.strptime(s.strip(), "%B %d, %Y").date().isoformat()


def parse_post(page):
    text = page.read_text(encoding="utf-8")
    h1 = re.search(r"<h1>([^<]+)</h1>", text)
    if 'class="slide-imgs' not in text or not h1:
        return None
    m = TITLE.match(html.unescape(h1.group(1)).strip())
    if not m:
        return None
    slide = text.split('class="slide-imgs', 1)[1].split('class="slide-info', 1)[0]
    exif = {k.strip(): v.strip() for k, v in EXIF.findall(text)}
    rec = {}
    if "Date" in exif:
        rec["taken"] = parse_date(exif["Date"])
    if "Model" in exif:
        rec["camera"] = exif["Model"]
    if "Lens Model" in exif:
        rec["lens"] = exif["Lens Model"]
    if "Focal Length" in exif:
        rec["focal"] = round(float(exif["Focal Length"]))
    if "Exposure Time" in exif:
        rec["shutter"] = exif["Exposure Time"]
    if "F Number" in exif:
        f = float(exif["F Number"])
        if f > 1:  # 手动镜头报的 f/1 不是真的光圈
            rec["aperture"] = round(f, 1)
    if "ISO Speed Ratings" in exif:
        rec["iso"] = int(exif["ISO Speed Ratings"])
    return {
        "dir": page.parent.name,
        "date": m.group(1),
        "name": m.group(2),
        "num": int(m.group(3)),
        "images": IMG.findall(slide),
        "tags": sorted(set(TAG.findall(text))),
        "exif": rec,
    }


def main():
    if not OLD.is_dir():
        sys.exit("没有 _src/_old/，先跑 python _src/fetch_old.py")
    posts = [p for p in (parse_post(f) for f in sorted(OLD.glob("*/index.html"))) if p]
    unknown = {(p["date"], p["name"]) for p in posts} - set(GROUPS)
    if unknown:
        sys.exit(f"这些旧页面不知道该归到哪一组，在 GROUPS 里补上：{sorted(unknown)}")

    albums = []
    for (date8, name), (slug, title) in GROUPS.items():
        group = sorted((p for p in posts if (p["date"], p["name"]) == (date8, name)), key=lambda p: p["num"])
        out_dir = ROOT / "photos" / slug
        if out_dir.exists():
            shutil.rmtree(out_dir)
        photos, by_original = [], {}
        for post in group:
            for k, img in enumerate(post["images"]):
                original = img.split("_", 1)[0]  # Hugo 缩放图的文件名以原图名开头
                rec = by_original.get(original)
                if rec is None:
                    src = OLD / img
                    if not src.exists():
                        sys.exit(f"缺图片 {img}，再跑一次 fetch_old.py")
                    rec = process(src, out_dir, len(photos) + 1)
                    # 拍摄信息只属于页面的第一张图，其他图只留日期
                    rec.update(post["exif"] if k == 0 else {x: v for x, v in post["exif"].items() if x == "taken"})
                    rec["tags"] = post["tags"]
                    rec["old"] = []
                    photos.append(rec)
                    by_original[original] = rec
                if k == 0:  # 旧页面跳转到它第一张图
                    rec["old"].append(post["dir"])
        date = f"{date8[:4]}-{date8[4:6]}-{date8[6:]}"
        albums.append({"slug": slug, "title": title, "date": date, "cover": 1, "photos": photos})
        size = sum(f.stat().st_size for f in out_dir.iterdir())
        print(f"{slug}  {title}  旧页面 {len(group)} 个，照片 {len(photos)} 张，{size / 1e6:.1f} MB")

    save_albums(albums)
    total = sum(f.stat().st_size for f in (ROOT / "photos").rglob("*.jpg"))
    print(f"共 {sum(len(a['photos']) for a in albums)} 张，{total / 1e6:.1f} MB；已写 _src/albums.json")


if __name__ == "__main__":
    main()
