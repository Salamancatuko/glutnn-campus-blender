"""獨立腳本（免 bpy）：抓取 Esri World Imagery Z18 正射衛星底圖並生成精確 WGS84 sat_meta.json。

執行方式：
    uv run --with requests --with pillow python "F:\\Blender\\GUI\\模型\\scripts\\common\\fetch_sat_ortho.py"
"""

from __future__ import annotations

import json
import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

PROJECT_ROOT = Path(r"F:\Blender\GUI")
REFERENCES_DIR = PROJECT_ROOT / "素材" / "references"
OUT_PNG = REFERENCES_DIR / "campus_sat_ortho.png"
OUT_META = REFERENCES_DIR / "sat_meta.json"

# 與 import_osm.py / build_terrain.py 嚴格一致的校區原點與 WGS84 參數
ORIGIN_LAT = 22.61149371496956
ORIGIN_LON = 107.92987872511729
WGS84_A = 6378137.0
WGS84_E2 = 0.00669437999014

# 校區邊界 X: [-432.5, +579.9], Y: [-235.2, +329.2]，外擴 100 m（略留餘裕至整瓦片）
TARGET_X_MIN = -535.0
TARGET_X_MAX = 685.0
TARGET_Y_MIN = -340.0
TARGET_Y_MAX = 435.0

ZOOM = 18
TILE_SIZE = 256
ESRI_URL_TMPL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


def _meters_per_deg(lat_deg: float = ORIGIN_LAT) -> tuple[float, float]:
    lat_rad = math.radians(lat_deg)
    s = math.sin(lat_rad)
    m_rad = WGS84_A * (1.0 - WGS84_E2) / ((1.0 - WGS84_E2 * s * s) ** 1.5)
    n_rad = WGS84_A / math.sqrt(1.0 - WGS84_E2 * s * s)
    return m_rad * math.pi / 180.0, n_rad * math.cos(lat_rad) * math.pi / 180.0


def _xy_to_latlon(x: float, y: float) -> tuple[float, float]:
    mp_lat, mp_lon = _meters_per_deg(ORIGIN_LAT)
    return ORIGIN_LAT + y / mp_lat, ORIGIN_LON + x / mp_lon


def _latlon_to_xy(lat: float, lon: float) -> tuple[float, float]:
    mp_lat, mp_lon = _meters_per_deg(ORIGIN_LAT)
    return (lon - ORIGIN_LON) * mp_lon, (lat - ORIGIN_LAT) * mp_lat


def _latlon_to_tile(lat: float, lon: float, z: int) -> tuple[int, int]:
    n = 2 ** z
    tx = int((lon + 180.0) / 360.0 * n)
    lat_rad = math.radians(lat)
    ty = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return tx, ty


def _tile_to_latlon_nw(tx: int, ty: int, z: int) -> tuple[float, float]:
    """回傳瓦片左上角（西北角）之 WGS84 (lat, lon)。"""
    n = 2 ** z
    lon = tx / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * ty / n))))
    return lat, lon


def _download_tile(tx: int, ty: int, z: int, retries: int = 3) -> tuple[int, int, Image.Image]:
    url = ESRI_URL_TMPL.format(z=z, y=ty, x=tx)
    headers = {"User-Agent": "BlenderCampusSatOrtho/1.0"}
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, headers=headers, timeout=20)
            r.raise_for_status()
            img = Image.open(BytesIO(r.content)).convert("RGB")
            return tx, ty, img
        except Exception as exc:
            last_err = exc
            time.sleep(0.5 * attempt)
    raise RuntimeError(f"無法下載瓦片 z={z} x={tx} y={ty}: {last_err}")


def fetch_esri_ortho(zoom: int = ZOOM) -> dict:
    lat_min_t, lon_min_t = _xy_to_latlon(TARGET_X_MIN, TARGET_Y_MIN)
    lat_max_t, lon_max_t = _xy_to_latlon(TARGET_X_MAX, TARGET_Y_MAX)

    tx0, ty1 = _latlon_to_tile(lat_min_t, lon_min_t, zoom)
    tx1, ty0 = _latlon_to_tile(lat_max_t, lon_max_t, zoom)

    cols = tx1 - tx0 + 1
    rows = ty1 - ty0 + 1
    total = cols * rows
    print(f"[fetch_sat_ortho] Esri Z{zoom}: cols={cols} ({tx0}..{tx1}), rows={rows} ({ty0}..{ty1}), total={total} tiles")

    mosaic = Image.new("RGB", (cols * TILE_SIZE, rows * TILE_SIZE))
    done = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = [
            pool.submit(_download_tile, tx, ty, zoom)
            for ty in range(ty0, ty1 + 1)
            for tx in range(tx0, tx1 + 1)
        ]
        for fut in as_completed(futs):
            tx, ty, img = fut.result()
            mosaic.paste(img, ((tx - tx0) * TILE_SIZE, (ty - ty0) * TILE_SIZE))
            done += 1
            if done % 15 == 0 or done == total:
                print(f"[fetch_sat_ortho] downloaded {done}/{total}")

    # 精確計算拼接圖四邊界（左上角為西北，右下角為東南）
    lat_max, lon_min = _tile_to_latlon_nw(tx0, ty0, zoom)
    lat_min, lon_max = _tile_to_latlon_nw(tx1 + 1, ty1 + 1, zoom)
    x_min, y_max = _latlon_to_xy(lat_max, lon_min)
    x_max, y_min = _latlon_to_xy(lat_min, lon_max)

    img_w, img_h = mosaic.size
    REFERENCES_DIR.mkdir(parents=True, exist_ok=True)
    mosaic.save(OUT_PNG, format="PNG")

    meta = {
        "source": "esri_world_imagery",
        "zoom": zoom,
        "tile_x_range": [tx0, tx1],
        "tile_y_range": [ty0, ty1],
        "img_width": img_w,
        "img_height": img_h,
        "origin_lat": ORIGIN_LAT,
        "origin_lon": ORIGIN_LON,
        "lat_min": round(lat_min, 8),
        "lat_max": round(lat_max, 8),
        "lon_min": round(lon_min, 8),
        "lon_max": round(lon_max, 8),
        "x_min": round(x_min, 3),
        "x_max": round(x_max, 3),
        "y_min": round(y_min, 3),
        "y_max": round(y_max, 3),
        "m_per_px_x": round((x_max - x_min) / img_w, 5),
        "m_per_px_y": round((y_max - y_min) / img_h, 5),
    }
    OUT_META.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return meta


if __name__ == "__main__":
    fetch_esri_ortho()
