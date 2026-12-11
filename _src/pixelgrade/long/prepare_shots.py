"""把手机截图整理成长图要用的素材：擦掉系统状态栏（长图里换成统一的干净状态栏），存成 JPEG。

截图来自 1080 × 2388 的手机（adb exec-out screencap -p）。状态栏在最上面 96 像素以内，
用 App 的底色 #FCFCFC 盖掉；其余像素不动。

用法：python prepare_shots.py <原始截图目录>
原始目录里按 SHOTS 的键名放 PNG，输出到本目录的 shots/。
"""
import pathlib
import sys

from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "shots"
STATUS_BAR = 96
GROUND = (252, 252, 252)

# 原始文件名 → 长图里用的名字
SHOTS = {
    "03-editor-film": "editor",
    "01-library": "library",
    "01b-library-scroll": "library-2",
    "20-connect": "connect-usb",
    "04b-brightness-more": "grade-light",
    "07-wb": "grade-wb",
    "05-hsl": "grade-hsl",
    "16-compare": "compare",
    "13-portrait": "portrait",
    "14-skin": "portrait-skin",
    "15-shape": "portrait-shape",
    "18-mask-add": "mask",
    "09-effects": "effects",
    "19b-export-full": "export",
}

# 只要一块的截图：原始文件名 → (输出名, 裁切框 左 上 右 下)
CROPS = {
    "22-wifi": ("connect-wifi-card", (0, 930, 1080, 2110)),
    "21-ftp": ("connect-ftp-card", (0, 930, 1080, 1905)),
}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = pathlib.Path(sys.argv[1])
    OUT.mkdir(exist_ok=True)
    for raw, name in SHOTS.items():
        with Image.open(src / f"{raw}.png") as im:
            im = im.convert("RGB")
            if im.size != (1080, 2388):
                sys.exit(f"{raw}: 尺寸是 {im.size}，不是 1080 × 2388。")
            ImageDraw.Draw(im).rectangle((0, 0, im.width, STATUS_BAR - 1), fill=GROUND)
            im.save(OUT / f"{name}.jpg", "JPEG", quality=90, optimize=True, progressive=True, subsampling=0)
        print(f"shots/{name}.jpg")
    for raw, (name, box) in CROPS.items():
        with Image.open(src / f"{raw}.png") as im:
            im.convert("RGB").crop(box).save(OUT / f"{name}.jpg", "JPEG", quality=90, optimize=True, progressive=True, subsampling=0)
        print(f"shots/{name}.jpg")


if __name__ == "__main__":
    main()
