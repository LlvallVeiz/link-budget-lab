"""Illustrative link presets.

These are *illustrative* parameter sets for learning and sanity
checks, assembled from typical published figures for each class of
link (LEO S-band TT&C/payload downlink, GEO Ku-band broadcast-style
downlink, CubeSat UHF downlink). They do not describe any specific
real satellite; losses in particular depend on site, season and
availability target and must be replaced for real design work.
"""

from dataclasses import dataclass, replace

from .antennas import parabolic_gain_dbi
from .budget import LinkResult, Losses, compute_link_budget


@dataclass(frozen=True)
class Preset:
    name: str
    description: str
    altitude_m: float
    elevation_deg: float
    frequency_hz: float
    tx_power_w: float
    tx_gain_dbi: float
    rx_gain_dbi: float
    system_temp_k: float
    bit_rate_bps: float
    bandwidth_hz: float
    required_ebn0_db: float
    losses: Losses

    def evaluate(self, **overrides) -> LinkResult:
        """Evaluate this preset, optionally overriding compute inputs."""
        params = dict(
            altitude_m=self.altitude_m, elevation_deg=self.elevation_deg,
            frequency_hz=self.frequency_hz, tx_power_w=self.tx_power_w,
            tx_gain_dbi=self.tx_gain_dbi, rx_gain_dbi=self.rx_gain_dbi,
            system_temp_k=self.system_temp_k, bit_rate_bps=self.bit_rate_bps,
            bandwidth_hz=self.bandwidth_hz,
            required_ebn0_db=self.required_ebn0_db, losses=self.losses,
        )
        params.update(overrides)
        return compute_link_budget(**params)

    def with_changes(self, **changes) -> "Preset":
        return replace(self, **changes)


def _leo_s_band() -> Preset:
    freq = 2.2e9
    return Preset(
        name="leo-s-band",
        description="LEO 550 km, S-band 2.2 GHz downlink to a 1.2 m dish",
        altitude_m=550e3, elevation_deg=30.0, frequency_hz=freq,
        tx_power_w=2.0,
        tx_gain_dbi=parabolic_gain_dbi(0.30, freq, efficiency=0.60),
        rx_gain_dbi=parabolic_gain_dbi(1.20, freq, efficiency=0.65),
        system_temp_k=290.0, bit_rate_bps=20e6, bandwidth_hz=24e6,
        required_ebn0_db=5.0,
        losses=Losses(atmospheric_db=0.5, rain_db=0.5,
                      polarization_db=0.3, pointing_db=0.2),
    )


def _geo_ku() -> Preset:
    freq = 12e9
    return Preset(
        name="geo-ku",
        description="GEO 35786 km, Ku-band 12 GHz downlink to a 0.9 m dish",
        altitude_m=35_786e3, elevation_deg=35.0, frequency_hz=freq,
        tx_power_w=30.0,
        tx_gain_dbi=parabolic_gain_dbi(1.00, freq, efficiency=0.65),
        rx_gain_dbi=parabolic_gain_dbi(0.90, freq, efficiency=0.65),
        system_temp_k=200.0, bit_rate_bps=60e6, bandwidth_hz=72e6,
        required_ebn0_db=6.0,
        losses=Losses(atmospheric_db=0.5, rain_db=2.0,
                      polarization_db=0.3, pointing_db=0.2),
    )


def _cubesat_uhf() -> Preset:
    # Omni/dipole-class antennas: gains given directly, not from a dish.
    return Preset(
        name="cubesat-uhf",
        description="CubeSat 500 km, UHF 437 MHz downlink to a Yagi",
        altitude_m=500e3, elevation_deg=30.0, frequency_hz=437e6,
        tx_power_w=0.5, tx_gain_dbi=2.0, rx_gain_dbi=12.0,
        system_temp_k=290.0, bit_rate_bps=115200.0, bandwidth_hz=200e3,
        required_ebn0_db=8.0,
        losses=Losses(atmospheric_db=0.3, rain_db=0.0,
                      polarization_db=1.0, pointing_db=0.5),
    )


PRESETS = {p.name: p for p in (_leo_s_band(), _geo_ku(), _cubesat_uhf())}


def list_presets() -> list[Preset]:
    return list(PRESETS.values())


def get_preset(name: str) -> Preset:
    key = name.lower()
    if key not in PRESETS:
        raise ValueError(f"unknown preset {name!r}; "
                         f"choose from {sorted(PRESETS)}")
    return PRESETS[key]
