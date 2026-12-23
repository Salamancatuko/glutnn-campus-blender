"""獨立腳本（免 bpy）：裁切本機 Copernicus GLO-30 GeoTIFF 覆蓋更新 terrain_dem.json。

執行方式：
    uv run --with rasterio --with numpy python "F:\\Blender\\GUI\\模型\\scripts\\common\\extract_dem.py"
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform as warp_transform

# 路徑設定（嚴格使用 pathlib.Path 與 UTF-8）
PROJECT_ROOT = Path(r"F:\Blender\GUI")
REFERENCES_DIR = PROJECT_ROOT / "素材" / "references"
DEFAULT_TIF_PATH = REFERENCES_DIR / "copernicus_N22_E107_30m.tif"
DEFAULT_OUT_PATH = REFERENCES_DIR / "terrain_dem.json"

# 與 import_osm.py / build_terrain.py 嚴格一致的座標與格網定義
ORIGIN_LAT = 22.61149371496956
ORIGIN_LON = 107.92987872511729
SOUTH_GATE_XY = (253.8, -230.5)
WGS84_A = 6378137.0
WGS84_E2 = 0.00669437999014

DEM_X_MIN = -585.0
DEM_X_MAX = 735.0
DEM_Y_MIN = -390.0
DEM_Y_MAX = 480.0
DEM_STEP = 30.0


def _meters_per_deg(lat_deg: float = ORIGIN_LAT) -> tuple[float, float]:
    lat_rad = math.radians(lat_deg)
    s = math.sin(lat_rad)
    m_rad = WGS84_A * (1.0 - WGS84_E2) / ((1.0 - WGS84_E2 * s * s) ** 1.5)
    n_rad = WGS84_A / math.sqrt(1.0 - WGS84_E2 * s * s)
    return m_rad * math.pi / 180.0, n_rad * math.cos(lat_rad) * math.pi / 180.0


def _xy_to_latlon_arrays(xs: np.ndarray, ys: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mp_lat, mp_lon = _meters_per_deg(ORIGIN_LAT)
    x_2d, y_2d = np.meshgrid(xs, ys)
    lats = ORIGIN_LAT + y_2d / mp_lat
    lons = ORIGIN_LON + x_2d / mp_lon
    return lats, lons


def _bilinear_sample_raster(
    data: np.ndarray,
    inv_transform,
    xs_crs: np.ndarray,
    ys_crs: np.ndarray,
    area_or_point: str,
    nodata: float | None,
) -> np.ndarray:
    """以子像元雙線性內插對 GeoTIFF 進行高精度採樣。"""
    cols, rows = inv_transform * (xs_crs, ys_crs)
    # 若為 Area（像元角點定義），減 0.5 對齊像元中心；Point（已對齊中心）不偏移
    if (area_or_point or "").strip().lower() != "point":
        cols = cols - 0.5
        rows = rows - 0.5

    h, w = data.shape
    if np.any(cols < 0.0) or np.any(cols > w - 1.0) or np.any(rows < 0.0) or np.any(rows > h - 1.0):
        raise ValueError(
            f"採樣範圍超出 GeoTIFF 邊界：col=[{float(np.min(cols)):.2f}, {float(np.max(cols)):.2f}] (0..{w-1}), "
            f"row=[{float(np.min(rows)):.2f}, {float(np.max(rows)):.2f}] (0..{h-1})"
        )

    c0 = np.floor(cols).astype(np.int32)
    r0 = np.floor(rows).astype(np.int32)
    c1 = np.minimum(c0 + 1, w - 1)
    r1 = np.minimum(r0 + 1, h - 1)
    tc = cols - c0
    tr = rows - r0

    v00 = data[r0, c0]
    v10 = data[r0, c1]
    v01 = data[r1, c0]
    v11 = data[r1, c1]

    if nodata is not None:
        bad = (
            np.isclose(v00, nodata)
            | np.isclose(v10, nodata)
            | np.isclose(v01, nodata)
            | np.isclose(v11, nodata)
            | np.isnan(v00)
            | np.isnan(v10)
            | np.isnan(v01)
            | np.isnan(v11)
        )
        if np.any(bad):
            raise ValueError(f"校區採樣格點含 nodata / NaN，數量：{int(np.sum(bad))}")

    out = (v00 * (1.0 - tc) + v10 * tc) * (1.0 - tr) + (v01 * (1.0 - tc) + v11 * tc) * tr
    return out


def extract_copernicus_dem(
    tif_path: Path = DEFAULT_TIF_PATH,
    out_path: Path = DEFAULT_OUT_PATH,
) -> dict:
    if not tif_path.exists():
        raise FileNotFoundError(f"找不到 GeoTIFF 檔案：{tif_path}")

    xs = np.arange(DEM_X_MIN, DEM_X_MAX + 0.1, DEM_STEP, dtype=np.float64)
    ys = np.arange(DEM_Y_MIN, DEM_Y_MAX + 0.1, DEM_STEP, dtype=np.float64)
    nx, ny = len(xs), len(ys)

    lats, lons = _xy_to_latlon_arrays(xs, ys)
    mp_lat, mp_lon = _meters_per_deg(ORIGIN_LAT)
    gate_lat = ORIGIN_LAT + SOUTH_GATE_XY[1] / mp_lat
    gate_lon = ORIGIN_LON + SOUTH_GATE_XY[0] / mp_lon

    with rasterio.open(tif_path) as ds:
        crs = ds.crs
        tags = ds.tags()
        area_or_point = tags.get("AREA_OR_POINT", "Area")
        nodata = ds.nodata
        band = ds.read(1).astype(np.float64)
        inv_tf = ~ds.transform

        if crs is not None and crs.to_epsg() != 4326:
            qx, qy = warp_transform("EPSG:4326", crs, lons.ravel().tolist(), lats.ravel().tolist())
            xs_crs = np.asarray(qx, dtype=np.float64).reshape((ny, nx))
            ys_crs = np.asarray(qy, dtype=np.float64).reshape((ny, nx))
            gx_l, gy_l = warp_transform("EPSG:4326", crs, [gate_lon], [gate_lat])
            gate_x_crs = np.asarray(gx_l, dtype=np.float64)
            gate_y_crs = np.asarray(gy_l, dtype=np.float64)
        else:
            xs_crs = lons
            ys_crs = lats
            gate_x_crs = np.asarray([gate_lon], dtype=np.float64)
            gate_y_crs = np.asarray([gate_lat], dtype=np.float64)

        raw_grid = _bilinear_sample_raster(band, inv_tf, xs_crs, ys_crs, area_or_point, nodata)
        h_gate = float(
            _bilinear_sample_raster(band, inv_tf, gate_x_crs, gate_y_crs, area_or_point, nodata)[0]
        )
        res_info = [float(ds.res[0]), float(ds.res[1])]
        dtype_info = str(ds.dtypes[0])
        crs_str = str(crs)

    rel_grid = raw_grid - h_gate
    payload = {
        "origin_lat": ORIGIN_LAT,
        "origin_lon": ORIGIN_LON,
        "south_gate_xy": list(SOUTH_GATE_XY),
        "x_min": float(xs[0]),
        "x_max": float(xs[-1]),
        "y_min": float(ys[0]),
        "y_max": float(ys[-1]),
        "step_m": DEM_STEP,
        "nx": nx,
        "ny": ny,
        "xs": [round(float(v), 2) for v in xs],
        "ys": [round(float(v), 2) for v in ys],
        "sources": ["copernicus_glo30_local_tif"],
        "tif_file": tif_path.name,
        "crs": crs_str,
        "raster_dtype": dtype_info,
        "raster_res": res_info,
        "area_or_point": area_or_point,
        "h_gate_asl_m": round(h_gate, 3),
        "elevations_raw": [[round(float(v), 3) for v in row] for row in raw_grid],
        "elevations_rel": [[round(float(v), 3) for v in row] for row in rel_grid],
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "tif": str(tif_path),
        "out": str(out_path),
        "crs": crs_str,
        "dtype": dtype_info,
        "area_or_point": area_or_point,
        "shape": [ny, nx],
        "h_gate_asl_m": round(h_gate, 3),
        "full_raw_min_m": round(float(np.min(raw_grid)), 3),
        "full_raw_max_m": round(float(np.max(raw_grid)), 3),
        "full_rel_min_m": round(float(np.min(rel_grid)), 3),
        "full_rel_max_m": round(float(np.max(rel_grid)), 3),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


if __name__ == "__main__":
    extract_copernicus_dem()
