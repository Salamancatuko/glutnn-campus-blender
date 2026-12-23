"""獨立 Pillow 合成工具（免 bpy）：產出 1:1 衛星比對三聯圖與校正疊合圖。

執行方式：
    uv run --with pillow python compose_sat_diff.py diff <sat_png> <sat_meta> <blender_png> <bx0> <bx1> <by0> <by1> <col_name> <out_png>
    uv run --with pillow python compose_sat_diff.py calib <sat_png> <sat_meta> <blender_png> <bx0> <bx1> <by0> <by1> <out_png>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int = 20) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        Path(r"C:\Windows\Fonts\msyhbd.ttc"),
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\arialbd.ttf"),
    ):
        if fp.exists():
            try:
                return ImageFont.truetype(str(fp), size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _crop_sat_by_meters(
    sat_img: Image.Image,
    meta: dict,
    bx0: float,
    bx1: float,
    by0: float,
    by1: float,
    target_size: tuple[int, int],
) -> Image.Image:
    """依精確 Blender 公尺邊界 (bx0, bx1, by0, by1) 裁切衛星圖並維持 1:1 幾何對齊（超界處補底色）。"""
    iw, ih = sat_img.size
    sx0, sx1 = float(meta["x_min"]), float(meta["x_max"])
    sy0, sy1 = float(meta["y_min"]), float(meta["y_max"])
    px_per_mx = iw / (sx1 - sx0)
    px_per_my = ih / (sy1 - sy0)

    # 在衛星圖座標系中，+Y（北）對應影像頂部 row=0
    c_left = int(round((bx0 - sx0) * px_per_mx))
    c_right = int(round((bx1 - sx0) * px_per_mx))
    c_top = int(round((sy1 - by1) * px_per_my))
    c_bottom = int(round((sy1 - by0) * px_per_my))

    cw = max(1, c_right - c_left)
    ch = max(1, c_bottom - c_top)
    canvas = Image.new("RGBA", (cw, ch), (48, 52, 56, 255))

    src_l = max(0, c_left)
    src_t = max(0, c_top)
    src_r = min(iw, c_right)
    src_b = min(ih, c_bottom)
    if src_r > src_l and src_b > src_t:
        patch = sat_img.crop((src_l, src_t, src_r, src_b)).convert("RGBA")
        canvas.paste(patch, (src_l - c_left, src_t - c_top))

    return canvas.resize(target_size, Image.Resampling.LANCZOS)


def compose_diff(
    sat_png: Path,
    meta_json: Path,
    blender_png: Path,
    bx0: float,
    bx1: float,
    by0: float,
    by1: float,
    col_name: str,
    out_png: Path,
) -> None:
    meta = json.loads(meta_json.read_text(encoding="utf-8"))
    sat_img = Image.open(sat_png).convert("RGBA")
    bl_img = Image.open(blender_png).convert("RGBA")
    pw, ph = bl_img.size

    sat_crop = _crop_sat_by_meters(sat_img, meta, bx0, bx1, by0, by1, (pw, ph))

    # 右圖：Blender 頂視圖（透明背景襯淺中性灰）
    neutral_bg = Image.new("RGBA", (pw, ph), (222, 226, 230, 255))
    bl_panel = Image.alpha_composite(neutral_bg, bl_img)

    # 中圖：50% 半透明疊合（僅針對有不透明像素的 Blender 構件做混合，保留衛星周邊樹林清晰）
    r, g, b, a = bl_img.split()
    a_half = a.point(lambda v: int(v * 0.56))
    bl_half = Image.merge("RGBA", (r, g, b, a_half))
    overlay_panel = Image.alpha_composite(sat_crop, bl_half)

    header_h = 44
    div_w = 6
    total_w = pw * 3 + div_w * 2
    total_h = ph + header_h

    sheet = Image.new("RGB", (total_w, total_h), (24, 28, 34))
    sheet.paste(sat_crop.convert("RGB"), (0, header_h))
    sheet.paste(overlay_panel.convert("RGB"), (pw + div_w, header_h))
    sheet.paste(bl_panel.convert("RGB"), (pw * 2 + div_w * 2, header_h))

    draw = ImageDraw.Draw(sheet)
    # 白色分隔線
    draw.rectangle([pw, header_h, pw + div_w - 1, total_h], fill=(245, 245, 245))
    draw.rectangle([pw * 2 + div_w, header_h, pw * 2 + div_w * 2 - 1, total_h], fill=(245, 245, 245))

    font = _load_font(20)
    span_x = bx1 - bx0
    span_y = by1 - by0
    titles = [
        f"Satellite (1:1 WGS84)  [{span_x:.0f}m x {span_y:.0f}m]",
        "50% Overlay (Sat + Blender)",
        f"Blender Top ({col_name})",
    ]
    for idx, title in enumerate(titles):
        ox = idx * (pw + div_w)
        draw.text((ox + 16, 10), title, fill=(240, 244, 248), font=font)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, format="PNG")
    print(f"[compose_sat_diff] saved diff triptych: {out_png} ({sheet.size[0]}x{sheet.size[1]})")


def compose_calib(
    sat_png: Path,
    meta_json: Path,
    blender_png: Path,
    bx0: float,
    bx1: float,
    by0: float,
    by1: float,
    out_png: Path,
) -> None:
    meta = json.loads(meta_json.read_text(encoding="utf-8"))
    sat_img = Image.open(sat_png).convert("RGBA")
    bl_img = Image.open(blender_png).convert("RGBA")
    pw, ph = bl_img.size

    sat_crop = _crop_sat_by_meters(sat_img, meta, bx0, bx1, by0, by1, (pw, ph))

    # 高辨識度疊合：將 OSM 路網、L01~L16 運動場地與 B01 南門以 72% 透明度疊上衛星圖
    r, g, b, a = bl_img.split()
    a_ov = a.point(lambda v: int(v * 0.72))
    bl_ov = Image.merge("RGBA", (r, g, b, a_ov))
    comp = Image.alpha_composite(sat_crop, bl_ov)

    header_h = 46
    sheet = Image.new("RGB", (pw, ph + header_h), (20, 24, 30))
    sheet.paste(comp.convert("RGB"), (0, header_h))

    draw = ImageDraw.Draw(sheet)
    font = _load_font(20)
    src = meta.get("source", "unknown")
    label = (
        f"Satellite Calibration Check  |  Source: {src} (Z{meta.get('zoom', '?')})  |  "
        f"Overlay: OSM_Roads + OSM_Leisure (L01-L16) + B01_SouthGate  |  "
        f"Bounds X:[{bx0:.0f},{bx1:.0f}] Y:[{by0:.0f},{by1:.0f}] m"
    )
    draw.text((16, 11), label, fill=(245, 232, 130), font=font)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, format="PNG")
    print(f"[compose_sat_diff] saved calib check: {out_png} ({sheet.size[0]}x{sheet.size[1]})")


def compose_pano(
    ref_crop_path: Path,
    blender_png: Path,
    label: str,
    out_png: Path,
) -> None:
    """產出「左：720yun 實景裁切圖｜右：Blender 同角度算圖」並排比對圖 pano_diff.png。"""
    ref_img = Image.open(ref_crop_path).convert("RGB")
    bl_img = Image.open(blender_png).convert("RGB")
    pw, ph = bl_img.size
    if ref_img.size != (pw, ph):
        ref_img = ref_img.resize((pw, ph), Image.Resampling.LANCZOS)

    header_h = 46
    div_w = 6
    total_w = pw * 2 + div_w
    total_h = ph + header_h

    sheet = Image.new("RGB", (total_w, total_h), (24, 28, 34))
    sheet.paste(ref_img, (0, header_h))
    sheet.paste(bl_img, (pw + div_w, header_h))

    draw = ImageDraw.Draw(sheet)
    draw.rectangle([pw, header_h, pw + div_w - 1, total_h], fill=(245, 245, 245))

    font = _load_font(20)
    draw.text((16, 11), f"720yun Real Photo ({ref_crop_path.name})", fill=(245, 232, 130), font=font)
    draw.text((pw + div_w + 16, 11), f"Blender Same-View ({label})", fill=(160, 224, 255), font=font)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, format="PNG")
    print(f"[compose_sat_diff] saved pano diff: {out_png} ({sheet.size[0]}x{sheet.size[1]})")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: compose_sat_diff.py <diff|calib|pano> ...")
    mode = sys.argv[1]
    if mode == "diff":
        _, _, sat_p, meta_p, bl_p, bx0, bx1, by0, by1, col_name, out_p = sys.argv
        compose_diff(Path(sat_p), Path(meta_p), Path(bl_p), float(bx0), float(bx1), float(by0), float(by1), col_name, Path(out_p))
    elif mode == "calib":
        _, _, sat_p, meta_p, bl_p, bx0, bx1, by0, by1, out_p = sys.argv
        compose_calib(Path(sat_p), Path(meta_p), Path(bl_p), float(bx0), float(bx1), float(by0), float(by1), Path(out_p))
    elif mode == "pano":
        _, _, ref_p, bl_p, label, out_p = sys.argv
        compose_pano(Path(ref_p), Path(bl_p), label, Path(out_p))
    else:
        raise SystemExit(f"Unknown mode: {mode}")


if __name__ == "__main__":
    main()
