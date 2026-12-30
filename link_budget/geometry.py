"""Spherical-Earth satellite geometry and Doppler shift.

All distances are metres, angles are degrees at the API boundary, and
frequencies are hertz unless a name says otherwise.
"""

import math

from .constants import EARTH_MEAN_RADIUS_M, EARTH_MU_M3_PER_S2, SPEED_OF_LIGHT_M_S


def _check_altitude(altitude_m: float) -> None:
    if altitude_m <= 0:
        raise ValueError("altitude_m must be positive")


def slant_range_m(altitude_m: float, elevation_deg: float,
                  earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Ground-station-to-satellite distance for a spherical Earth.

    With Earth radius R, altitude h and elevation angle el (above the
    local horizon):

        d = sqrt((R+h)^2 - (R*cos(el))^2) - R*sin(el)

    At el = 90 deg this reduces to d = h; at el = 0 it is the horizon
    (tangent) range sqrt((R+h)^2 - R^2).
    """
    _check_altitude(altitude_m)
    if not 0.0 <= elevation_deg <= 90.0:
        raise ValueError("elevation_deg must be between 0 and 90")
    el = math.radians(elevation_deg)
    r_sat = earth_radius_m + altitude_m
    return math.sqrt(r_sat ** 2 - (earth_radius_m * math.cos(el)) ** 2) \
        - earth_radius_m * math.sin(el)


def horizon_slant_range_m(altitude_m: float,
                          earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Slant range at zero elevation (satellite on the geometric horizon)."""
    return slant_range_m(altitude_m, 0.0, earth_radius_m)


def max_central_angle_deg(altitude_m: float,
                          earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Largest Earth-centred angle at which the satellite is above horizon.

    cos(psi_max) = R / (R + h). A ground station farther than psi_max
    (central angle) from the sub-satellite point cannot see the satellite
    at any elevation >= 0.
    """
    _check_altitude(altitude_m)
    return math.degrees(math.acos(earth_radius_m / (earth_radius_m + altitude_m)))


def central_angle_deg(altitude_m: float, elevation_deg: float,
                      earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Earth-centred angle between ground station and sub-satellite point.

    From the station/satellite/Earth-centre triangle, by the law of sines
    applied to the slant range d:

        sin(psi) = d * cos(el) / (R + h)
    """
    d = slant_range_m(altitude_m, elevation_deg, earth_radius_m)
    el = math.radians(elevation_deg)
    ratio = d * math.cos(el) / (earth_radius_m + altitude_m)
    return math.degrees(math.asin(max(-1.0, min(1.0, ratio))))


def footprint_radius_m(altitude_m: float, min_elevation_deg: float = 0.0,
                       earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Surface (great-circle) radius of the visible footprint.

    The arc length R * psi where psi is the central angle at the minimum
    usable elevation.
    """
    psi = math.radians(central_angle_deg(altitude_m, min_elevation_deg,
                                         earth_radius_m))
    return earth_radius_m * psi


def is_visible(elevation_deg: float, min_elevation_deg: float = 0.0) -> bool:
    """True when the elevation meets the station's minimum-elevation mask."""
    return elevation_deg >= min_elevation_deg


def max_elevation_deg(altitude_m: float, central_angle: float,
                      earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Elevation of a satellite at a given Earth-centred angle (degrees).

    tan(el) = (cos(psi) - R/(R+h)) / sin(psi). Returns a negative angle
    when the satellite is below the horizon (psi beyond the horizon).
    """
    _check_altitude(altitude_m)
    if central_angle < 0:
        raise ValueError("central_angle must be non-negative")
    if central_angle == 0:
        return 90.0
    psi = math.radians(central_angle)
    ratio = earth_radius_m / (earth_radius_m + altitude_m)
    return math.degrees(math.atan2(math.cos(psi) - ratio, math.sin(psi)))


def circular_orbit_velocity_m_s(altitude_m: float,
                                earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Circular-orbit speed v = sqrt(mu / (R + h))."""
    _check_altitude(altitude_m)
    return math.sqrt(EARTH_MU_M3_PER_S2 / (earth_radius_m + altitude_m))


def circular_orbit_period_s(altitude_m: float,
                            earth_radius_m: float = EARTH_MEAN_RADIUS_M) -> float:
    """Circular-orbit period T = 2*pi*sqrt((R+h)^3 / mu)."""
    _check_altitude(altitude_m)
    r = earth_radius_m + altitude_m
    return 2.0 * math.pi * math.sqrt(r ** 3 / EARTH_MU_M3_PER_S2)


def doppler_shift_hz(carrier_hz: float, radial_velocity_m_s: float) -> float:
    """Non-relativistic Doppler shift, delta_f = -f * v_r / c.

    Sign convention: radial velocity is POSITIVE when the satellite is
    receding (range increasing), so a receding satellite shifts the
    received carrier DOWN (negative shift); an approaching satellite
    (negative v_r) shifts it up. |v_r| << c for Earth satellites, so the
    first-order formula is accurate to ~ (v/c)^2 ~ 1e-9 relative.
    """
    if carrier_hz <= 0:
        raise ValueError("carrier_hz must be positive")
    return -carrier_hz * radial_velocity_m_s / SPEED_OF_LIGHT_M_S


def doppler_received_frequency_hz(carrier_hz: float,
                                  radial_velocity_m_s: float) -> float:
    """Received carrier frequency including the Doppler shift."""
    return carrier_hz + doppler_shift_hz(carrier_hz, radial_velocity_m_s)
