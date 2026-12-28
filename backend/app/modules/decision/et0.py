"""Reference evapotranspiration helpers (FAO-56 Penman-Monteith)."""

import math


def saturation_vapor_pressure(temperature_c: float) -> float:
    return 0.6108 * math.exp(17.27 * temperature_c / (temperature_c + 237.3))


def fao56_et0(
    air_temperature_c: float,
    relative_humidity_pct: float,
    solar_radiation_mj_m2_d: float,
    wind_speed_m_s: float = 0.3,
    net_radiation_mj_m2_d: float | None = None,
) -> float:
    """Daily reference ET0 in mm/day.

    This is a compact FAO-56 Penman-Monteith implementation. When net
    radiation is not supplied, 0.77 * solar radiation is used as a simple
    approximation (net shortwave radiation), documented in the API response.
    """
    es = saturation_vapor_pressure(air_temperature_c)
    ea = es * relative_humidity_pct / 100.0
    delta = 4098.0 * es / (air_temperature_c + 237.3) ** 2
    gamma = 0.000665 * 101.3  # atmospheric pressure at sea level, kPa
    rn = net_radiation_mj_m2_d
    if rn is None:
        rn = 0.77 * solar_radiation_mj_m2_d

    numerator = (
        0.408 * delta * rn
        + gamma * (900.0 / (air_temperature_c + 273.0)) * wind_speed_m_s * (es - ea)
    )
    denominator = delta + gamma * (1.0 + 0.34 * wind_speed_m_s)
    return max(0.0, numerator / denominator)
