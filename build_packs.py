#!/usr/bin/env python3
"""Build the Minecraft Java Edition "Dialect Mood" language resource packs.

Run:  pip install pillow && python build_packs.py
Outputs: dist/MCDialectMood-*.zip and unpacked copies under packs/
"""
import json
import os
import shutil
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DIST = ROOT / "dist"
PACKS = ROOT / "packs"
TEMPLATE_DIR = ROOT / ".build"

DIALECTS = [
    {"id": "xinjiang", "file": "01-Xinjiang", "folder": "01-新疆话-热情攒劲版", "char": "疆", "color": (224, 116, 44),
     "name": "新疆话 · 热情攒劲版", "mood": "热情、豪爽、爱夸人"},
    {"id": "yunnan", "file": "02-Yunnan", "folder": "02-云南话-松弛板扎版", "char": "滇", "color": (46, 150, 110),
     "name": "云南话 · 松弛板扎版", "mood": "松弛、慢悠悠、会享受"},
    {"id": "hebei", "file": "03-Hebei", "folder": "03-河北话-实在直爽版", "char": "冀", "color": (176, 70, 48),
     "name": "河北话 · 实在直爽版", "mood": "实在、直爽、有点急脾气"},
    {"id": "henan", "file": "04-Henan", "folder": "04-河南话-憨厚得劲版", "char": "豫", "color": (202, 150, 42),
     "name": "河南话 · 憨厚得劲版", "mood": "憨厚、乐观、踏实"},
    {"id": "beijing", "file": "05-Beijing", "folder": "05-北京话-贫嘴倍儿版", "char": "京", "color": (172, 42, 62),
     "name": "北京话 · 贫嘴倍儿版", "mood": "贫嘴、嘚瑟、爱逗闷子"},
    {"id": "dongbei", "file": "06-Dongbei", "folder": "06-东北话-豪爽嘎嘎版", "char": "东", "color": (66, 108, 168),
     "name": "东北话 · 豪爽嘎嘎版", "mood": "豪爽、咋呼、热心肠"},
    {"id": "sichuan", "file": "07-Sichuan", "folder": "07-四川话-安逸巴适版", "char": "川", "color": (198, 62, 50),
     "name": "四川话 · 安逸巴适版", "mood": "安逸、火辣、幽默"},
    {"id": "shandong", "file": "08-Shandong", "folder": "08-山东话-实在管版", "char": "鲁", "color": (54, 116, 156),
     "name": "山东话 · 实在管版", "mood": "实在、豪爽、嗓门大"},
    {"id": "shaanxi", "file": "09-Shaanxi", "folder": "09-陕西话-豪迈嫽扎版", "char": "秦", "color": (148, 96, 56),
     "name": "陕西话 · 豪迈嫽扎版", "mood": "豪迈、直爽、生冷硬倔"},
    {"id": "tianjin", "file": "10-Tianjin", "folder": "10-天津话-相声哏儿版", "char": "津", "color": (116, 78, 160),
     "name": "天津话 · 相声哏儿版", "mood": "乐呵、贫嘴、相声味儿"},
]

# 1.20.2 = 18, 1.21.4 = 46, 26.4 = 104
PACK_FORMAT_LEGACY = 46
MIN_FORMAT = 18
MAX_FORMAT = 104


def make_icon(path: Path, char: str, color):
    size = 128
    img = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    block = 16
    c2 = tuple(max(0, int(c * 0.72)) for c in color)
    for y in range(0, size, block):
        for x in range(0, size, block):
            d.rectangle([x, y, x + block - 1, y + block - 1],
                        fill=color if ((x // block + y // block) % 2 == 0) else c2)
    d.rectangle([0, 0, size - 1, size - 1], outline=(24, 18, 12, 255), width=4)
    d.rectangle([16, 22, 111, 92], fill=(250, 244, 226, 255), outline=(24, 18, 12, 255), width=4)
    d.polygon([(38, 92), (38, 114), (62, 92)], fill=(250, 244, 226, 255), outline=(24, 18, 12, 255))
    d.line([(36, 91), (63, 91)], fill=(250, 244, 226, 255), width=4)
    font = None
    for fp in [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
        "/usr/share/fonts/truetype/arphic/uming.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    ]:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, 54)
                break
            except Exception:
                pass
    if font is None:
        raise RuntimeError("No CJK font found. Install fonts-noto-cjk or edit make_icon().")
    bbox = d.textbbox((0, 0), char, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size - tw) / 2 - bbox[0], 57 - th / 2 - bbox[1]), char, font=font, fill=(24, 18, 12, 255))
    img.save(path, "PNG")


def build_one(d, keys):
    vals = json.loads((DATA / f"{d['id']}.json").read_text(encoding="utf-8"))
    assert len(vals) == len(keys), f"{d['id']}: {len(vals)} != {len(keys)}"
    lang = {k: v for k, v in zip(keys, vals)}
    out_dir = TEMPLATE_DIR / d["id"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    lang_dir = out_dir / "assets" / "minecraft" / "lang"
    lang_dir.mkdir(parents=True)
    (lang_dir / "zh_cn.json").write_text(
        json.dumps(lang, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    mcmeta = {
        "pack": {
            "pack_format": PACK_FORMAT_LEGACY,
            "supported_formats": [MIN_FORMAT, MAX_FORMAT],
            "min_format": MIN_FORMAT,
            "max_format": MAX_FORMAT,
            "description": [
                {"text": d["name"], "color": "gold"},
                {"text": f"\n心情：{d['mood']}\n", "color": "gray"},
                {"text": "一次只启用一个方言包", "color": "yellow"},
            ],
        }
    }
    (out_dir / "pack.mcmeta").write_text(
        json.dumps(mcmeta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    make_icon(out_dir / "pack.png", d["char"], d["color"])

    dest = PACKS / d["folder"]
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for rel in ["pack.mcmeta", "pack.png", "assets/minecraft/lang/zh_cn.json"]:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_dir / rel, target)

    zip_path = DIST / f"MCDialectMood-{d['file']}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in ["pack.mcmeta", "pack.png", "assets/minecraft/lang/zh_cn.json"]:
            zf.write(out_dir / rel, rel)
    return zip_path, len(lang)


def main():
    keys = json.loads((ROOT / "keys.json").read_text(encoding="utf-8"))
    DIST.mkdir(exist_ok=True)
    PACKS.mkdir(exist_ok=True)
    for old in DIST.glob("*.zip"):
        old.unlink()
    zips = []
    for d in DIALECTS:
        zp, n = build_one(d, keys)
        zips.append(zp)
        print(f"built {zp.name} ({zp.stat().st_size} bytes, {n} keys)")
    bundle = DIST / "MCDialectMood-AllPacks.zip"
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zf:
        for zp in zips:
            zf.write(zp, f"resourcepacks/{zp.name}")
        zf.writestr("resourcepacks/安装说明.txt",
                    "把本压缩包里的 10 个 zip 全部解压到 .minecraft/resourcepacks 文件夹。\n"
                    "进入游戏：选项 → 资源包 → 把想用的方言包移到右侧（只启用一个）→ 完成。\n")
    print(f"built {bundle.name} ({bundle.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
