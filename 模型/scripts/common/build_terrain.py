"""階段 2.5：真實 DEM 高程抓取快取、平滑高程場與向量化整地削平工具。"""

from __future__ import annotations

import json
import math
import ssl
import time
import urllib.request
from pathlib import Path
from typing import Sequence

import numpy as np

from . import REFERENCES_DIR
from .import_osm import (
    WGS84_A,
    WGS84_E2,
    _find_campus_way,
    _parse_osm,
    _point_in_poly,
    _polygon_centroid,
)

# 校區原點（與 import_osm.py 嚴格一致）
ORIGIN_LAT = 22.61149371496956
ORIGIN_LON = 107.92987872511729
SOUTH_GATE_XY = (253.8, -230.5)

# DEM 取樣範圍（校區外擴 150 m，30 m 間距）
DEM_X_MIN = -585.0
DEM_X_MAX = 735.0
DEM_Y_MIN = -390.0
DEM_Y_MAX = 480.0
DEM_STEP = 30.0

DEFAULT_CACHE_PATH = REFERENCES_DIR / "terrain_dem.json"


def _meters_per_deg(lat_deg: float = ORIGIN_LAT) -> tuple[float, float]:
    lat_rad = math.radians(lat_deg)
    s = math.sin(lat_rad)
    m_rad = WGS84_A * (1.0 - WGS84_E2) / ((1.0 - WGS84_E2 * s * s) ** 1.5)
    n_rad = WGS84_A / math.sqrt(1.0 - WGS84_E2 * s * s)
    return m_rad * math.pi / 180.0, n_rad * math.cos(lat_rad) * math.pi / 180.0


def xy_to_latlon(x: float, y: float) -> tuple[float, float]:
    mp_lat, mp_lon = _meters_per_deg(ORIGIN_LAT)
    return ORIGIN_LAT + y / mp_lat, ORIGIN_LON + x / mp_lon


def load_campus_polygon_xy(osm_path: Path | None = None) -> list[tuple[float, float]]:
    """讀取 campus.osm 中校區邊界多邊形並換算為本地公尺座標。"""
    p = osm_path or (REFERENCES_DIR / "campus.osm")
    nodes, ways = _parse_osm(p)
    c_way = _find_campus_way(ways)
    raw_c = [nodes[n] for n in c_way["nds"] if n in nodes]
    if len(raw_c) > 1 and raw_c[0] == raw_c[-1]:
        raw_c = raw_c[:-1]
    lat0 = sum(pt[0] for pt in raw_c) / len(raw_c)
    lon0 = sum(pt[1] for pt in raw_c) / len(raw_c)
    mp_lat, mp_lon = _meters_per_deg(lat0)
    raw_poly = [((lon - lon0) * mp_lon, (lat - lat0) * mp_lat) for lat, lon in raw_c]
    sx, sy = _polygon_centroid(raw_poly)
    return [(x - sx, y - sy) for x, y in raw_poly]


def _fetch_batch(pts_ll: list[tuple[float, float]], ctx: ssl.SSLContext) -> tuple[list[float], str]:
    """批次查詢開源高程 API（srtm30m → mapzen → open-meteo 備援）。"""
    loc_str = "|".join(f"{lat:.6f},{lon:.6f}" for lat, lon in pts_ll)
    endpoints = [
        ("opentopodata_srtm30m", f"https://api.opentopodata.org/v1/srtm30m?locations={loc_str}"),
        ("opentopodata_mapzen", f"https://api.opentopodata.org/v1/mapzen?locations={loc_str}"),
        (
            "open_meteo",
            "https://api.open-meteo.com/v1/elevation?latitude="
            + ",".join(f"{lat:.6f}" for lat, _ in pts_ll)
            + "&longitude="
            + ",".join(f"{lon:.6f}" for _, lon in pts_ll),
        ),
    ]
    last_err = None
    for source_name, url in endpoints:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "BlenderCampusDEM/1.0"})
            with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if source_name.startswith("opentopodata"):
                vals = [float(r["elevation"]) for r in data["results"] if r.get("elevation") is not None]
                if len(vals) == len(pts_ll):
                    return vals, source_name
            else:
                vals = [float(v) for v in data.get("elevation", []) if v is not None]
                if len(vals) == len(pts_ll):
                    return vals, source_name
        except Exception as exc:
            last_err = f"{source_name}: {type(exc).__name__}: {exc}"
            continue
    raise RuntimeError(f"所有高程 API 查詢失敗：{last_err}")


def _bilinear_sample_raw(
    xs: np.ndarray,
    ys: np.ndarray,
    grid: np.ndarray,
    xq: np.ndarray | float,
    yq: np.ndarray | float,
) -> np.ndarray:
    """對規則網格執行雙線性內插。"""
    x_arr = np.asarray(xq, dtype=np.float64)
    y_arr = np.asarray(yq, dtype=np.float64)
    step_x = float(xs[1] - xs[0])
    step_y = float(ys[1] - ys[0])

    fx = np.clip((x_arr - xs[0]) / step_x, 0.0, len(xs) - 1.000001)
    fy = np.clip((y_arr - ys[0]) / step_y, 0.0, len(ys) - 1.000001)
    ix = np.floor(fx).astype(np.int32)
    iy = np.floor(fy).astype(np.int32)
    tx = fx - ix
    ty = fy - iy

    z00 = grid[iy, ix]
    z10 = grid[iy, ix + 1]
    z01 = grid[iy + 1, ix]
    z11 = grid[iy + 1, ix + 1]
    return (z00 * (1.0 - tx) + z10 * tx) * (1.0 - ty) + (z01 * (1.0 - tx) + z11 * tx) * ty


def _gaussian_smooth_2d(grid: np.ndarray, sigma: float = 0.65) -> np.ndarray:
    """純 NumPy 可分離 2D 高斯平滑（消除 SRTM 1m 整數量化階梯）。"""
    if sigma <= 1e-4:
        return grid.copy()
    radius = max(1, int(math.ceil(sigma * 3.0)))
    offsets = np.arange(-radius, radius + 1, dtype=np.float64)
    kernel = np.exp(-0.5 * (offsets / sigma) ** 2)
    kernel /= np.sum(kernel)

    # X 方向平滑（邊緣複製填充）
    pad_x = np.pad(grid, ((0, 0), (radius, radius)), mode="edge")
    tmp = np.zeros_like(grid, dtype=np.float64)
    for k_i, w in enumerate(kernel):
        tmp += w * pad_x[:, k_i : k_i + grid.shape[1]]

    # Y 方向平滑
    pad_y = np.pad(tmp, ((radius, radius), (0, 0)), mode="edge")
    out = np.zeros_like(grid, dtype=np.float64)
    for k_i, w in enumerate(kernel):
        out += w * pad_y[k_i : k_i + grid.shape[0], :]
    return out


def fetch_or_load_dem(cache_path: Path | str | None = None, force_refetch: bool = False) -> dict:
    """讀取快取之 terrain_dem.json；若不存在則向開源 API 批次抓取並儲存。"""
    cpath = Path(cache_path) if cache_path else DEFAULT_CACHE_PATH
    xs = np.arange(DEM_X_MIN, DEM_X_MAX + 0.1, DEM_STEP, dtype=np.float64)
    ys = np.arange(DEM_Y_MIN, DEM_Y_MAX + 0.1, DEM_STEP, dtype=np.float64)
    nx, ny = len(xs), len(ys)

    if cpath.exists() and not force_refetch:
        cached = json.loads(cpath.read_text(encoding="utf-8"))
        arr = np.asarray(cached.get("elevations_raw", []), dtype=np.float64)
        if arr.shape == (ny, nx):
            return cached

    # 建立所有取樣點經緯度（row-major: y 外層, x 內層）
    all_ll: list[tuple[float, float]] = []
    for y in ys:
        for x in xs:
            all_ll.append(xy_to_latlon(float(x), float(y)))

    ctx = ssl.create_default_context()
    raw_vals: list[float] = []
    sources_used: set[str] = set()
    batch_size = 100
    n_batches = int(math.ceil(len(all_ll) / batch_size))

    for bi in range(n_batches):
        batch = all_ll[bi * batch_size : (bi + 1) * batch_size]
        vals, src = _fetch_batch(batch, ctx)
        raw_vals.extend(vals)
        sources_used.add(src)
        print(f"[build_terrain] DEM batch {bi + 1}/{n_batches} OK ({src}, {len(vals)} pts)")
        if bi < n_batches - 1:
            time.sleep(1.1)

    raw_grid = np.asarray(raw_vals, dtype=np.float64).reshape((ny, nx))
    h_gate = float(_bilinear_sample_raw(xs, ys, raw_grid, SOUTH_GATE_XY[0], SOUTH_GATE_XY[1]))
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
        "sources": sorted(sources_used),
        "h_gate_asl_m": round(h_gate, 3),
        "elevations_raw": [[round(float(v), 3) for v in row] for row in raw_grid],
        "elevations_rel": [[round(float(v), 3) for v in row] for row in rel_grid],
    }
    cpath.parent.mkdir(parents=True, exist_ok=True)
    cpath.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


class TerrainField:
    """平滑化且南門嚴格歸零（Z = 0.0）的相對高程場。"""

    def __init__(self, dem_data: dict, smooth_sigma: float | None = None) -> None:
        self.dem_data = dem_data
        self.xs = np.asarray(dem_data["xs"], dtype=np.float64)
        self.ys = np.asarray(dem_data["ys"], dtype=np.float64)
        self.raw_grid = np.asarray(dem_data["elevations_raw"], dtype=np.float64)
        if smooth_sigma is None:
            sources = " ".join(str(s) for s in dem_data.get("sources", [])).lower()
            smooth_sigma = 0.35 if "copernicus" in sources else 0.65
        self.smooth_sigma = float(smooth_sigma)
        smooth_raw = _gaussian_smooth_2d(self.raw_grid, sigma=self.smooth_sigma)
        self.h_gate_raw = float(_bilinear_sample_raw(self.xs, self.ys, self.raw_grid, *SOUTH_GATE_XY))
        self.h_gate_smooth = float(_bilinear_sample_raw(self.xs, self.ys, smooth_raw, *SOUTH_GATE_XY))
        self.rel_grid = smooth_raw - self.h_gate_smooth

    def sample(self, x: float, y: float) -> float:
        return float(_bilinear_sample_raw(self.xs, self.ys, self.rel_grid, x, y))

    def sample_grid(self, x_2d: np.ndarray, y_2d: np.ndarray) -> np.ndarray:
        return _bilinear_sample_raw(self.xs, self.ys, self.rel_grid, x_2d, y_2d)

    def campus_elevation_stats(self, campus_poly: Sequence[tuple[float, float]] | None = None) -> dict:
        poly = list(campus_poly) if campus_poly else load_campus_polygon_xy()
        vals_raw = []
        vals_rel = []
        south_vals = []
        north_vals = []
        for yi, y in enumerate(self.ys):
            for xi, x in enumerate(self.xs):
                if _point_in_poly(float(x), float(y), poly):
                    vr = float(self.raw_grid[yi, xi])
                    vz = float(self.rel_grid[yi, xi])
                    vals_raw.append((vr, float(x), float(y)))
                    vals_rel.append((vz, float(x), float(y)))
                    if y < -140.0:
                        south_vals.append(vz)
                    elif y > 160.0:
                        north_vals.append(vz)

        min_raw = min(vals_raw, key=lambda t: t[0])
        max_raw = max(vals_raw, key=lambda t: t[0])
        min_rel = min(vals_rel, key=lambda t: t[0])
        max_rel = max(vals_rel, key=lambda t: t[0])
        s_mean = sum(south_vals) / max(1, len(south_vals))
        n_mean = sum(north_vals) / max(1, len(north_vals))

        # 亦回傳滿版 DEM 範囲（含外擴 150m）
        return {
            "h_gate_raw_m": round(self.h_gate_raw, 2),
            "h_gate_smooth_m": round(self.h_gate_smooth, 2),
            "sources": self.dem_data.get("sources", []),
            "dem_grid_shape": [int(self.raw_grid.shape[0]), int(self.raw_grid.shape[1])],
            "campus_raw_min_m": round(min_raw[0], 2),
            "campus_raw_min_xy": [min_raw[1], min_raw[2]],
            "campus_raw_max_m": round(max_raw[0], 2),
            "campus_raw_max_xy": [max_raw[1], max_raw[2]],
            "campus_rel_min_m": round(min_rel[0], 2),
            "campus_rel_min_xy": [min_rel[1], min_rel[2]],
            "campus_rel_max_m": round(max_rel[0], 2),
            "campus_rel_max_xy": [max_rel[1], max_rel[2]],
            "campus_total_relief_m": round(max_rel[0] - min_rel[0], 2),
            "south_band_mean_rel_m": round(s_mean, 2),
            "north_band_mean_rel_m": round(n_mean, 2),
            "south_to_north_delta_m": round(n_mean - s_mean, 2),
            "full_dem_rel_min_m": round(float(np.min(self.rel_grid)), 2),
            "full_dem_rel_max_m": round(float(np.max(self.rel_grid)), 2),
        }


def apply_grading(
    x_2d: np.ndarray,
    y_2d: np.ndarray,
    z_2d: np.ndarray,
    pads: Sequence[dict],
) -> np.ndarray:
    """向量化整地削平（smoothstep 平滑過渡），支援旋轉矩形（rect）與弧形環帶（arc）。

    rect pad：{"cx", "cy", "width", "depth", "rotation_z_deg", "target_z", "blend_m"}
    arc pad ：{"shape_type": "arc", "cx", "cy", "inner_radius", "outer_radius",
               "start_angle_deg", "end_angle_deg", "target_z", "blend_m"}
    """
    out = z_2d.astype(np.float64, copy=True)
    for pad in pads:
        cx = float(pad["cx"])
        cy = float(pad["cy"])
        target_z = float(pad["target_z"])
        blend = max(0.5, float(pad.get("blend_m", 5.0)))
        shape_type = pad.get("shape_type", "rect")

        if shape_type == "arc":
            r_in = float(pad["inner_radius"])
            r_out = float(pad["outer_radius"])
            a0 = math.radians(float(pad["start_angle_deg"]))
            a1 = math.radians(float(pad["end_angle_deg"]))
            if a1 < a0:
                a0, a1 = a1, a0
            a_mid = 0.5 * (a0 + a1)
            half_span = 0.5 * (a1 - a0)

            reach = r_out + blend + 1.0
            mask = (
                (x_2d >= cx - reach)
                & (x_2d <= cx + reach)
                & (y_2d >= cy - reach)
                & (y_2d <= cy + reach)
            )
            if not np.any(mask):
                continue

            dx = x_2d[mask] - cx
            dy = y_2d[mask] - cy
            rr = np.hypot(dx, dy)
            ang = np.arctan2(dy, dx)
            # 相對角距 wrap 到 [-pi, pi]
            da = np.abs(np.arctan2(np.sin(ang - a_mid), np.cos(ang - a_mid)))
            ang_excess = np.maximum(da - half_span, 0.0)
            r_clamp = np.clip(rr, r_in, r_out)
            d_rad = np.maximum(np.maximum(r_in - rr, rr - r_out), 0.0)
            d_arc = np.where(ang_excess > 0.0, r_clamp * ang_excess, 0.0)
            dist = np.hypot(d_rad, d_arc)
        else:
            hw = float(pad["width"]) * 0.5
            hd = float(pad["depth"]) * 0.5
            ang = math.radians(float(pad.get("rotation_z_deg", 0.0)))

            reach = math.hypot(hw, hd) + blend + 1.0
            mask = (
                (x_2d >= cx - reach)
                & (x_2d <= cx + reach)
                & (y_2d >= cy - reach)
                & (y_2d <= cy + reach)
            )
            if not np.any(mask):
                continue

            dx = x_2d[mask] - cx
            dy = y_2d[mask] - cy
            ca = math.cos(-ang)
            sa = math.sin(-ang)
            lx = dx * ca - dy * sa
            ly = dx * sa + dy * ca

            ox = np.maximum(np.abs(lx) - hw, 0.0)
            oy = np.maximum(np.abs(ly) - hd, 0.0)
            dist = np.hypot(ox, oy)

        t = np.clip(dist / blend, 0.0, 1.0)
        w = 1.0 - (3.0 * t * t - 2.0 * t * t * t)
        out[mask] = out[mask] * (1.0 - w) + target_z * w
    return out


def sample_graded_point(x: float, y: float, base_field: TerrainField, pads: Sequence[dict]) -> float:
    """在任意單點查詢整地後精確高度。"""
    xa = np.array([[float(x)]], dtype=np.float64)
    ya = np.array([[float(y)]], dtype=np.float64)
    za = base_field.sample_grid(xa, ya)
    zg = apply_grading(xa, ya, za, pads)
    return float(zg[0, 0])


if __name__ == "__main__":
    data = fetch_or_load_dem()
    tf = TerrainField(data)
    print("[build_terrain] stats:", json.dumps(tf.campus_elevation_stats(), ensure_ascii=False, indent=2))
