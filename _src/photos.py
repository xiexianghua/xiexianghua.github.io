"""照片处理：缩成网页用的三种尺寸，读拍摄信息。导入旧站和以后加新照片都用这里。

每张照片在 photos/<组>/ 下生成三个文件（NN 是两位序号）：
  NN.jpg    长边 2400，看大图用
  NN-m.jpg  长边 1400，列表和封面用
  NN-s.jpg  长边 800， 缩略图用
按 EXIF 方向转正，保留色彩配置文件，不写 EXIF（包括 GPS）；只缩小，不放大。

加一组新照片：
  python _src/photos.py add <照片目录> --slug 2026-05-tulips --title 郁金香 [--date 2026-05-01]
照片按文件名排序编号，拍摄信息从 EXIF 读，结果追加到 _src/albums.json；然后跑 python _src/build.py。
"""
import argparse
import datetime as dt
import json
import pathlib
import sys

from PIL import Image, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALBUMS = ROOT / "_src" / "albums.json"
SIZES = (("", 2400, 84), ("-m", 1400, 82), ("-s", 800, 80))
EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}


def process(src, out_dir, n):
    """把 src 缩成三种尺寸存到 out_dir，返回 {"file": "NN", "w", "h", "m": [w, h], "s": [w, h]}。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        icc = im.info.get("icc_profile")
        im = ImageOps.exif_transpose(im).convert("RGB")
        rec = {"file": f"{n:02d}"}
        for suffix, long_edge, quality in SIZES:
            r = im.copy()
            r.thumbnail((long_edge, long_edge), Image.LANCZOS)
            kw = {"quality": quality, "optimize": True, "progressive": True}
            if icc:
                kw["icc_profile"] = icc
            r.save(out_dir / f"{n:02d}{suffix}.jpg", "JPEG", **kw)
            if suffix == "":
                rec["w"], rec["h"] = r.size
            else:
                rec[suffix[1:]] = list(r.size)
    return rec


def _ratio(v):
    try:
        return float(v)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def read_exif(src):
    """从 EXIF 取拍摄日期、机身、镜头、焦距、快门、光圈、ISO；没有的项不返回。"""
    out = {}
    with Image.open(src) as im:
        ex = im.getexif()
        sub = ex.get_ifd(0x8769)
    model = ex.get(0x0110)
    if model:
        out["camera"] = str(model).strip("\x00 ")
    taken = sub.get(0x9003) or ex.get(0x0132)
    if taken:
        try:
            out["taken"] = dt.datetime.strptime(str(taken)[:10], "%Y:%m:%d").date().isoformat()
        except ValueError:
            pass
    lens = sub.get(0xA434)
    if lens:
        out["lens"] = str(lens).strip("\x00 ")
    focal = _ratio(sub.get(0x920A))
    if focal:
        out["focal"] = round(focal)
    t = _ratio(sub.get(0x829A))
    if t:
        out["shutter"] = f"1/{round(1 / t)}" if t < 1 else f"{t:g}"
    f = _ratio(sub.get(0x829D))
    if f and f > 1:  # 手动镜头常报 0 或 1，不显示
        out["aperture"] = round(f, 1)
    iso = sub.get(0x8827)
    if isinstance(iso, tuple):
        iso = iso[0] if iso else None
    if iso:
        out["iso"] = int(iso)
    return out


def load_albums():
    return json.loads(ALBUMS.read_text(encoding="utf-8")) if ALBUMS.exists() else []


def save_albums(albums):
    albums.sort(key=lambda a: a["date"], reverse=True)
    ALBUMS.write_text(json.dumps(albums, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def cmd_add(args):
    src_dir = pathlib.Path(args.folder)
    files = sorted(p for p in src_dir.iterdir() if p.suffix.lower() in EXTS)
    if not files:
        sys.exit(f"{src_dir} 里没有照片")
    albums = load_albums()
    if any(a["slug"] == args.slug for a in albums):
        sys.exit(f"已经有一组叫 {args.slug}；换一个 --slug，或者先从 albums.json 里删掉它")
    out_dir = ROOT / "photos" / args.slug
    photos = []
    for n, f in enumerate(files, 1):
        rec = process(f, out_dir, n)
        rec.update(read_exif(f))
        photos.append(rec)
        print(f"photos/{args.slug}/{rec['file']}.jpg  {rec['w']} x {rec['h']}")
    date = args.date or next((p["taken"] for p in photos if "taken" in p), dt.date.today().isoformat())
    albums.append({"slug": args.slug, "title": args.title, "date": date, "cover": 1, "photos": photos})
    save_albums(albums)
    print(f"已加到 _src/albums.json：{args.title}，{len(photos)} 张。改封面就改 cover（序号），然后 python _src/build.py")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="把一个目录里的照片加成新的一组")
    a.add_argument("folder")
    a.add_argument("--slug", required=True, help="地址里用的名字，比如 2026-05-tulips")
    a.add_argument("--title", required=True, help="显示的标题")
    a.add_argument("--date", help="这组的日期 YYYY-MM-DD，默认取第一张的拍摄日期")
    args = ap.parse_args()
    if args.cmd == "add":
        cmd_add(args)


if __name__ == "__main__":
    main()
