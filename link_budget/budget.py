"""Link-budget core: path loss, noise, C/N0, Eb/N0, margin, capacity.

Atmospheric, rain and polarization losses are explicit dB *inputs* to
this module. No ITU-R propagation model is implemented or implied; the
caller supplies loss figures appropriate to their link and climate.
"""

import math
from dataclasses import dataclass, field

from .antennas import dbw_from_w, eirp_dbw, w_from_dbw
from .constants import BOLTZMANN_DBW_PER_K_HZ, BOLTZMANN_J_PER_K
from .geometry import slant_range_m


def fspl_db(distance_m: float, frequency_hz: float) -> float:
    """Free-space path loss: FSPL = 20*log10(4*pi*d/lambda) dB."""
    if distance_m <= 0 or frequency_hz <= 0:
        raise ValueError("distance_m and frequency_hz must be positive")
    from .antennas import wavelength_m
    return 20.0 * math.log10(4.0 * math.pi * distance_m
                             / wavelength_m(frequency_hz))


def noise_power_w(system_temp_k: float, bandwidth_hz: float) -> float:
    """Thermal noise power N = k*T*B (watts)."""
    if system_temp_k <= 0 or bandwidth_hz <= 0:
        raise ValueError("system_temp_k and bandwidth_hz must be positive")
    return BOLTZMANN_J_PER_K * system_temp_k * bandwidth_hz


def noise_power_dbw(system_temp_k: float, bandwidth_hz: float) -> float:
    """Thermal noise power in dBW: 10*log10(k) + 10*log10(T) + 10*log10(B)."""
    if system_temp_k <= 0 or bandwidth_hz <= 0:
        raise ValueError("system_temp_k and bandwidth_hz must be positive")
    return (BOLTZMANN_DBW_PER_K_HZ + 10.0 * math.log10(system_temp_k)
            + 10.0 * math.log10(bandwidth_hz))


def gt_db_per_k(rx_gain_dbi: float, system_temp_k: float) -> float:
    """Receiver figure of merit G/T = G_rx - 10*log10(T_sys) in dB/K."""
    if system_temp_k <= 0:
        raise ValueError("system_temp_k must be positive")
    return rx_gain_dbi - 10.0 * math.log10(system_temp_k)


def received_power_dbw(eirp: float, fspl: float, losses_db: float,
                       rx_gain_dbi: float) -> float:
    """Received carrier power: P_rx = EIRP - FSPL - L + G_rx (dBW)."""
    return eirp - fspl - losses_db + rx_gain_dbi


def cn0_dbhz(eirp: float, fspl: float, losses_db: float,
             gt: float) -> float:
    """Carrier-to-noise-density ratio:

        C/N0 = EIRP - FSPL - L + G/T - 10*log10(k)

    Since 10*log10(k) ~= -228.60 dBW/(K*Hz), the last term contributes
    the familiar +228.6 dBHz; it is derived from k here, not hardcoded.
    """
    return eirp - fspl - losses_db + gt - BOLTZMANN_DBW_PER_K_HZ


def ebn0_from_cn0(cn0: float, bit_rate_bps: float) -> float:
    """Eb/N0 = C/N0 - 10*log10(R_b)."""
    if bit_rate_bps <= 0:
        raise ValueError("bit_rate_bps must be positive")
    return cn0 - 10.0 * math.log10(bit_rate_bps)


def cn0_from_ebn0(ebn0_db: float, bit_rate_bps: float) -> float:
    """C/N0 = Eb/N0 + 10*log10(R_b)."""
    if bit_rate_bps <= 0:
        raise ValueError("bit_rate_bps must be positive")
    return ebn0_db + 10.0 * math.log10(bit_rate_bps)


def snr_from_cn0(cn0: float, bandwidth_hz: float) -> float:
    """C/N in a noise bandwidth B: C/N = C/N0 - 10*log10(B)."""
    if bandwidth_hz <= 0:
        raise ValueError("bandwidth_hz must be positive")
    return cn0 - 10.0 * math.log10(bandwidth_hz)


def link_margin_db(ebn0_db: float, required_ebn0_db: float) -> float:
    """Link margin = achieved Eb/N0 - required Eb/N0 (dB)."""
    return ebn0_db - required_ebn0_db


def required_eirp_dbw(required_ebn0_db: float, bit_rate_bps: float,
                      fspl: float, losses_db: float, gt: float,
                      margin_db: float = 0.0) -> float:
    """Invert the budget: EIRP needed for a target Eb/N0 plus margin.

        EIRP_req = (Eb/N0_req + margin) + 10*log10(R_b)
                   + FSPL + L - G/T + 10*log10(k)
    """
    cn0_req = cn0_from_ebn0(required_ebn0_db + margin_db, bit_rate_bps)
    return cn0_req + fspl + losses_db - gt + BOLTZMANN_DBW_PER_K_HZ


def required_tx_power_w(required_ebn0_db: float, bit_rate_bps: float,
                        distance_m: float, frequency_hz: float,
                        tx_gain_dbi: float, gt: float,
                        losses_db: float = 0.0, margin_db: float = 0.0,
                        feeder_loss_db: float = 0.0) -> float:
    """Transmit power (W) needed to close the link at the target Eb/N0."""
    eirp_req = required_eirp_dbw(required_ebn0_db, bit_rate_bps,
                                 fspl_db(distance_m, frequency_hz),
                                 losses_db, gt, margin_db)
    return w_from_dbw(eirp_req - tx_gain_dbi + feeder_loss_db)


def shannon_capacity_bps(bandwidth_hz: float, snr_db: float) -> float:
    """Shannon-Hartley capacity C = B*log2(1 + SNR) in bit/s."""
    if bandwidth_hz <= 0:
        raise ValueError("bandwidth_hz must be positive")
    snr_linear = 10.0 ** (snr_db / 10.0)
    return bandwidth_hz * math.log2(1.0 + snr_linear)


@dataclass
class Losses:
    """Explicit loss inputs (dB). All default to zero; none are modelled."""
    atmospheric_db: float = 0.0
    rain_db: float = 0.0
    polarization_db: float = 0.0
    pointing_db: float = 0.0
    other_db: float = 0.0

    @property
    def total_db(self) -> float:
        return (self.atmospheric_db + self.rain_db + self.polarization_db
                + self.pointing_db + self.other_db)


@dataclass
class LinkResult:
    """Full result of one link-budget evaluation (dB/dBW units as named)."""
    slant_range_m: float
    eirp_dbw: float
    fspl_db: float
    losses_db: float
    rx_gain_dbi: float
    gt_db_per_k: float
    received_power_dbw: float
    noise_power_dbw: float
    cn0_dbhz: float
    ebn0_db: float
    snr_db: float
    required_ebn0_db: float
    margin_db: float
    shannon_capacity_bps: float
    inputs: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


def compute_link_budget(*, altitude_m: float, elevation_deg: float,
                        frequency_hz: float, tx_power_w: float,
                        tx_gain_dbi: float, rx_gain_dbi: float,
                        system_temp_k: float, bit_rate_bps: float,
                        bandwidth_hz: float,
                        required_ebn0_db: float = 5.0,
                        losses: Losses | None = None,
                        feeder_loss_db: float = 0.0) -> LinkResult:
    """Evaluate a complete downlink (or uplink) budget end to end."""
    losses = losses or Losses()
    distance = slant_range_m(altitude_m, elevation_deg)
    eirp = eirp_dbw(tx_power_w, tx_gain_dbi, feeder_loss_db)
    fspl = fspl_db(distance, frequency_hz)
    gt = gt_db_per_k(rx_gain_dbi, system_temp_k)
    cn0 = cn0_dbhz(eirp, fspl, losses.total_db, gt)
    ebn0 = ebn0_from_cn0(cn0, bit_rate_bps)
    snr = snr_from_cn0(cn0, bandwidth_hz)
    return LinkResult(
        slant_range_m=distance,
        eirp_dbw=eirp,
        fspl_db=fspl,
        losses_db=losses.total_db,
        rx_gain_dbi=rx_gain_dbi,
        gt_db_per_k=gt,
        received_power_dbw=received_power_dbw(eirp, fspl, losses.total_db,
                                              rx_gain_dbi),
        noise_power_dbw=noise_power_dbw(system_temp_k, bandwidth_hz),
        cn0_dbhz=cn0,
        ebn0_db=ebn0,
        snr_db=snr,
        required_ebn0_db=required_ebn0_db,
        margin_db=link_margin_db(ebn0, required_ebn0_db),
        shannon_capacity_bps=shannon_capacity_bps(bandwidth_hz, snr),
        inputs={
            "altitude_m": altitude_m, "elevation_deg": elevation_deg,
            "frequency_hz": frequency_hz, "tx_power_w": tx_power_w,
            "tx_gain_dbi": tx_gain_dbi, "system_temp_k": system_temp_k,
            "bit_rate_bps": bit_rate_bps, "bandwidth_hz": bandwidth_hz,
            "feeder_loss_db": feeder_loss_db,
        },
    )
