"""Command-line interface: budget, required-power, sweep, preset, ber.

Run as ``python3 -m link_budget <subcommand> ...``.
"""

import argparse
import json
import sys

from .budget import Losses, compute_link_budget, gt_db_per_k, required_tx_power_w
from .geometry import slant_range_m
from .modulation import MODULATIONS, ber, required_ebn0_db
from .presets import PRESETS, get_preset, list_presets
from .sweep import margin_vs_elevation, margin_vs_frequency, plot_sweep, write_csv


def _add_link_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--preset", choices=sorted(PRESETS),
                        help="start from an illustrative preset")
    parser.add_argument("--altitude-km", type=float)
    parser.add_argument("--elevation-deg", type=float)
    parser.add_argument("--frequency-ghz", type=float)
    parser.add_argument("--tx-power-w", type=float)
    parser.add_argument("--tx-gain-dbi", type=float)
    parser.add_argument("--rx-gain-dbi", type=float)
    parser.add_argument("--system-temp-k", type=float)
    parser.add_argument("--bit-rate-mbps", type=float)
    parser.add_argument("--bandwidth-mhz", type=float)
    parser.add_argument("--losses-db", type=float,
                        help="total extra losses (atmospheric+rain+...) in dB")
    parser.add_argument("--required-ebn0-db", type=float)


def _link_params(args) -> dict:
    """Merge preset (or LEO-like defaults) with explicit CLI overrides."""
    if getattr(args, "preset", None):
        p = get_preset(args.preset)
        params = dict(
            altitude_m=p.altitude_m, elevation_deg=p.elevation_deg,
            frequency_hz=p.frequency_hz, tx_power_w=p.tx_power_w,
            tx_gain_dbi=p.tx_gain_dbi, rx_gain_dbi=p.rx_gain_dbi,
            system_temp_k=p.system_temp_k, bit_rate_bps=p.bit_rate_bps,
            bandwidth_hz=p.bandwidth_hz,
            required_ebn0_db=p.required_ebn0_db, losses=p.losses,
        )
    else:
        params = dict(
            altitude_m=550e3, elevation_deg=30.0, frequency_hz=2.2e9,
            tx_power_w=10.0, tx_gain_dbi=15.0, rx_gain_dbi=27.0,
            system_temp_k=290.0, bit_rate_bps=10e6, bandwidth_hz=12e6,
            required_ebn0_db=5.0, losses=Losses(other_db=1.5),
        )
    overrides = {
        "altitude_m": (args.altitude_km, 1e3),
        "elevation_deg": (args.elevation_deg, 1.0),
        "frequency_hz": (args.frequency_ghz, 1e9),
        "tx_power_w": (args.tx_power_w, 1.0),
        "tx_gain_dbi": (args.tx_gain_dbi, 1.0),
        "rx_gain_dbi": (args.rx_gain_dbi, 1.0),
        "system_temp_k": (args.system_temp_k, 1.0),
        "bit_rate_bps": (args.bit_rate_mbps, 1e6),
        "bandwidth_hz": (args.bandwidth_mhz, 1e6),
        "required_ebn0_db": (args.required_ebn0_db, 1.0),
    }
    for key, (value, scale) in overrides.items():
        if value is not None:
            params[key] = value * scale
    if args.losses_db is not None:
        params["losses"] = Losses(other_db=args.losses_db)
    return params


def _print_budget(result, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result.as_dict(), indent=2))
        return
    rows = [
        ("Slant range", f"{result.slant_range_m / 1000:,.1f} km"),
        ("EIRP", f"{result.eirp_dbw:.2f} dBW"),
        ("Free-space path loss", f"{result.fspl_db:.2f} dB"),
        ("Other losses", f"{result.losses_db:.2f} dB"),
        ("Rx antenna gain", f"{result.rx_gain_dbi:.2f} dBi"),
        ("G/T", f"{result.gt_db_per_k:.2f} dB/K"),
        ("Received power", f"{result.received_power_dbw:.2f} dBW"),
        ("Noise power (in B)", f"{result.noise_power_dbw:.2f} dBW"),
        ("C/N0", f"{result.cn0_dbhz:.2f} dBHz"),
        ("Eb/N0", f"{result.ebn0_db:.2f} dB"),
        ("C/N (in B)", f"{result.snr_db:.2f} dB"),
        ("Required Eb/N0", f"{result.required_ebn0_db:.2f} dB"),
        ("Link margin", f"{result.margin_db:.2f} dB"),
        ("Shannon capacity", f"{result.shannon_capacity_bps / 1e6:.2f} Mbit/s"),
    ]
    width = max(len(name) for name, _ in rows)
    for name, value in rows:
        print(f"{name:<{width}} : {value}")


def cmd_budget(args) -> int:
    result = compute_link_budget(**_link_params(args))
    _print_budget(result, args.json)
    return 0


def cmd_required_power(args) -> int:
    params = _link_params(args)
    distance = slant_range_m(params["altitude_m"], params["elevation_deg"])
    gt = gt_db_per_k(params["rx_gain_dbi"], params["system_temp_k"])
    power_w = required_tx_power_w(
        required_ebn0_db=params["required_ebn0_db"],
        bit_rate_bps=params["bit_rate_bps"],
        distance_m=distance, frequency_hz=params["frequency_hz"],
        tx_gain_dbi=params["tx_gain_dbi"], gt=gt,
        losses_db=params["losses"].total_db, margin_db=args.margin_db)
    if args.json:
        print(json.dumps({
            "required_tx_power_w": power_w,
            "slant_range_km": distance / 1000.0,
            "gt_db_per_k": gt,
            "target_ebn0_db": params["required_ebn0_db"],
            "margin_db": args.margin_db,
        }, indent=2))
    else:
        print(f"Slant range        : {distance / 1000:,.1f} km")
        print(f"G/T                : {gt:.2f} dB/K")
        print(f"Target Eb/N0       : {params['required_ebn0_db']:.2f} dB"
              f" (+ {args.margin_db:.2f} dB margin)")
        print(f"Required TX power  : {power_w:.4g} W")
    return 0


def cmd_sweep(args) -> int:
    preset = get_preset(args.preset)
    if args.parameter == "elevation":
        start = 5.0 if args.start is None else args.start
        stop = 90.0 if args.stop is None else args.stop
        values = [start + (stop - start) * i / (args.steps - 1)
                  for i in range(args.steps)]
        rows = margin_vs_elevation(preset, values)
        x_key = "elevation_deg"
    else:
        centre_ghz = preset.frequency_hz / 1e9
        start = 0.5 * centre_ghz if args.start is None else args.start
        stop = 1.5 * centre_ghz if args.stop is None else args.stop
        values = [(start + (stop - start) * i / (args.steps - 1)) * 1e9
                  for i in range(args.steps)]
        rows = margin_vs_frequency(preset, values)
        x_key = "frequency_ghz"
    if args.csv:
        write_csv(rows, args.csv)
        print(f"Wrote {len(rows)} rows to {args.csv}")
    if args.plot:
        plot_sweep(rows, x_key, "margin_db", args.plot,
                   title=f"{preset.name}: margin vs {args.parameter}")
        print(f"Wrote plot to {args.plot}")
    header = list(rows[0].keys())
    print("  ".join(f"{h:>16}" for h in header))
    for row in rows:
        print("  ".join(f"{row[h]:16.3f}" for h in header))
    return 0


def cmd_preset(args) -> int:
    if args.name is None:
        if args.json:
            print(json.dumps(
                [{"name": p.name, "description": p.description}
                 for p in list_presets()], indent=2))
        else:
            for p in list_presets():
                print(f"{p.name:<14} {p.description}")
        return 0
    preset = get_preset(args.name)
    result = preset.evaluate()
    if args.json:
        payload = {"preset": preset.name, "description": preset.description}
        payload.update(result.as_dict())
        print(json.dumps(payload, indent=2))
    else:
        print(f"{preset.name}: {preset.description}")
        print("(illustrative parameters, not a specific real satellite)")
        _print_budget(result, as_json=False)
    return 0


def cmd_ber(args) -> int:
    if args.target_ber is not None:
        needed = required_ebn0_db(args.modulation, args.target_ber)
        payload = {"modulation": args.modulation,
                   "target_ber": args.target_ber,
                   "required_ebn0_db": needed}
        text = (f"{args.modulation.upper()} needs Eb/N0 = {needed:.2f} dB "
                f"for BER = {args.target_ber:g}")
    else:
        value = ber(args.modulation, args.ebn0_db)
        payload = {"modulation": args.modulation, "ebn0_db": args.ebn0_db,
                   "ber": value}
        text = (f"{args.modulation.upper()} BER at Eb/N0 = "
                f"{args.ebn0_db:.2f} dB: {value:.4g}")
    print(json.dumps(payload, indent=2) if args.json else text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="link_budget",
        description="Satellite communications link-budget lab")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("budget", help="evaluate one link budget")
    _add_link_args(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_budget)

    p = sub.add_parser("required-power",
                       help="TX power needed for a target Eb/N0")
    _add_link_args(p)
    p.add_argument("--margin-db", type=float, default=0.0)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_required_power)

    p = sub.add_parser("sweep", help="margin vs elevation or frequency")
    p.add_argument("--preset", choices=sorted(PRESETS), default="leo-s-band")
    p.add_argument("--parameter", choices=("elevation", "frequency"),
                   default="elevation")
    p.add_argument("--start", type=float,
                   help="degrees (elevation) or GHz (frequency)")
    p.add_argument("--stop", type=float)
    p.add_argument("--steps", type=int, default=10)
    p.add_argument("--csv", help="write sweep rows to this CSV path")
    p.add_argument("--plot", help="write a matplotlib plot to this path")
    p.set_defaults(func=cmd_sweep)

    p = sub.add_parser("preset", help="list presets or evaluate one")
    p.add_argument("name", nargs="?", choices=sorted(PRESETS))
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_preset)

    p = sub.add_parser("ber", help="BER vs Eb/N0 for a modulation")
    p.add_argument("--modulation", choices=MODULATIONS, default="bpsk")
    p.add_argument("--ebn0-db", type=float, default=5.0)
    p.add_argument("--target-ber", type=float,
                   help="instead solve for the required Eb/N0")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_ber)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
