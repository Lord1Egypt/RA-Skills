"""WGS84/GCJ-02 conversion and walking-catchment helpers.

All public functions take longitude first and latitude second, in degrees.
OSM city PMTiles and MapLibre use WGS84; AMap/gaode-map-pro returns GCJ-02.
Convert before mixing data from the two systems.
"""

from __future__ import annotations

import math

from shapely.geometry import Polygon


_A = 6378245.0
_EE = 0.00669342162296594323


def out_of_china(lon: float, lat: float) -> bool:
    return not (72.004 <= lon <= 137.8347 and 0.8293 <= lat <= 55.8271)


def _transform_lat(x: float, y: float) -> float:
    value = (
        -100.0
        + 2.0 * x
        + 3.0 * y
        + 0.2 * y * y
        + 0.1 * x * y
        + 0.2 * math.sqrt(abs(x))
    )
    value += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    value += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
    value += (160.0 * math.sin(y / 12.0 * math.pi) + 320.0 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
    return value


def _transform_lon(x: float, y: float) -> float:
    value = (
        300.0
        + x
        + 2.0 * y
        + 0.1 * x * x
        + 0.1 * x * y
        + 0.1 * math.sqrt(abs(x))
    )
    value += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    value += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
    value += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
    return value


def wgs84_to_gcj02(lon: float, lat: float) -> tuple[float, float]:
    """Convert WGS84 (GPS/OSM) to GCJ-02 (AMap/Tencent/Chinese basemaps)."""
    if out_of_china(lon, lat):
        return lon, lat
    dlat = _transform_lat(lon - 105.0, lat - 35.0)
    dlon = _transform_lon(lon - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = math.sin(radlat)
    magic = 1.0 - _EE * magic * magic
    sqrtmagic = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((_A * (1.0 - _EE)) / (magic * sqrtmagic) * math.pi)
    dlon = (dlon * 180.0) / (_A / sqrtmagic * math.cos(radlat) * math.pi)
    return lon + dlon, lat + dlat


def gcj02_to_wgs84(lon: float, lat: float) -> tuple[float, float]:
    """Iteratively invert GCJ-02 back to WGS84."""
    if out_of_china(lon, lat):
        return lon, lat
    wlon, wlat = lon, lat
    for _ in range(5):
        glon, glat = wgs84_to_gcj02(wlon, wlat)
        wlon += lon - glon
        wlat += lat - glat
    return wlon, wlat


def walk_circle(
    lon: float,
    lat: float,
    minutes: float,
    *,
    speed_kmh: float = 4.8,
    detour: float = 1.2,
    steps: int = 64,
) -> Polygon:
    """Approximate a walking catchment as a Shapely Polygon in WGS84.

    No road network is available for this helper; the radius is reduced by
    ``detour`` to account for a non-straight walking path. Plot/report the
    result as an estimate, not a measured walking isochrone.
    """
    if minutes <= 0:
        return Polygon()
    radius_m = speed_kmh * 1000.0 * (minutes / 60.0) / max(detour, 0.1)
    if radius_m <= 0:
        return Polygon()
    lat_scale = 111_320.0
    lon_scale = lat_scale * math.cos(math.radians(lat))
    dlat = radius_m / lat_scale
    dlon = radius_m / lon_scale
    ring = []
    for index in range(steps):
        angle = 2.0 * math.pi * index / steps
        ring.append((lon + dlon * math.cos(angle), lat + dlat * math.sin(angle)))
    ring.append(ring[0])
    return Polygon(ring)
