"""Antenna gain, beamwidth, pointing loss and EIRP.

The parabolic-dish formulas are standard textbook relations; the
beamwidth and pointing-loss relations are documented approximations
(see README.md), not exact pattern calculations.
"""

import math

from .constants import SPEED_OF_LIGHT_M_S


def wavelength_m(frequency_hz: float) -> float:
    """Free-space wavelength lambda = c / f."""
    if frequency_hz <= 0:
        raise ValueError("frequency_hz must be positive")
    return SPEED_OF_LIGHT_M_S / frequency_hz


def parabolic_gain_linear(diameter_m: float, frequency_hz: float,
                          efficiency: float = 0.65) -> float:
    """Parabolic reflector gain (linear): G = eta * (pi*D/lambda)^2.

    eta is the aperture efficiency (typically 0.5-0.75 for a good dish).
    """
    if diameter_m <= 0:
        raise ValueError("diameter_m must be positive")
    if not 0.0 < efficiency <= 1.0:
        raise ValueError("efficiency must be in (0, 1]")
    lam = wavelength_m(frequency_hz)
    return efficiency * (math.pi * diameter_m / lam) ** 2


def parabolic_gain_dbi(diameter_m: float, frequency_hz: float,
                       efficiency: float = 0.65) -> float:
    """Parabolic reflector gain in dBi."""
    return 10.0 * math.log10(
        parabolic_gain_linear(diameter_m, frequency_hz, efficiency))


def beamwidth_deg(diameter_m: float, frequency_hz: float) -> float:
    """Approximate 3 dB beamwidth: theta_3dB ~= 70 * lambda / D (degrees).

    Approximation for a uniformly illuminated circular aperture; the
    constant varies roughly 65-75 with illumination taper.
    """
    if diameter_m <= 0:
        raise ValueError("diameter_m must be positive")
    return 70.0 * wavelength_m(frequency_hz) / diameter_m


def pointing_loss_db(offset_deg: float, beamwidth_3db_deg: float) -> float:
    """Approximate pointing loss: L ~= 12 * (theta_offset/theta_3dB)^2 dB.

    Gaussian main-lobe approximation, reasonable for offsets up to about
    half the 3 dB beamwidth.
    """
    if beamwidth_3db_deg <= 0:
        raise ValueError("beamwidth_3db_deg must be positive")
    return 12.0 * (offset_deg / beamwidth_3db_deg) ** 2


def dbw_from_w(power_w: float) -> float:
    """Power in watts to dBW."""
    if power_w <= 0:
        raise ValueError("power_w must be positive")
    return 10.0 * math.log10(power_w)


def w_from_dbw(power_dbw: float) -> float:
    """Power in dBW to watts."""
    return 10.0 ** (power_dbw / 10.0)


def dbm_from_w(power_w: float) -> float:
    """Power in watts to dBm."""
    return dbw_from_w(power_w) + 30.0


def eirp_dbw(tx_power_w: float, tx_gain_dbi: float,
             feeder_loss_db: float = 0.0) -> float:
    """Effective isotropic radiated power: EIRP = P_tx + G_tx - L_feeder."""
    if feeder_loss_db < 0:
        raise ValueError("feeder_loss_db must be non-negative")
    return dbw_from_w(tx_power_w) + tx_gain_dbi - feeder_loss_db
