# link-budget-lab

A satellite-communications **link-budget laboratory** in pure Python:
slant-range geometry on a spherical Earth, parabolic antenna gain,
free-space path loss, thermal noise, C/N0, Eb/N0, link margin,
required transmit power, Shannon capacity, and uncoded BER for
BPSK / QPSK / 16-QAM — with illustrative LEO, GEO and CubeSat presets,
parameter sweeps, CSV export and on-demand matplotlib plots.

Every constant is a real physical value and every formula is stated
below. Where a relation is an approximation, it is labelled as one.
Atmospheric, rain and polarization losses are **explicit dB inputs**,
not invented propagation models.

## Requirements

- Python 3.12 (standard library only for the core calculations)
- `matplotlib` — only for the optional `--plot` sweep output
- `numpy` is available in the development environment but not required

## Quick start

```bash
python3 -m link_budget preset                 # list presets
python3 -m link_budget preset leo-s-band      # evaluate one preset
python3 -m link_budget budget --preset geo-ku --json
python3 -m link_budget budget --altitude-km 550 --frequency-ghz 2.2 \
    --elevation-deg 20 --tx-power-w 2 --bit-rate-mbps 20
python3 -m link_budget required-power --preset leo-s-band --margin-db 3
python3 -m link_budget sweep --preset leo-s-band --parameter elevation \
    --csv sweep.csv --plot sweep.png
python3 -m link_budget sweep --preset geo-ku --parameter frequency
python3 -m link_budget ber --modulation bpsk --ebn0-db 5
python3 -m link_budget ber --modulation 16qam --target-ber 1e-5
```

Run the tests (61 tests, standard-library `unittest`):

```bash
python3 -m unittest discover -s tests -v
```

## Example output

```text
$ python3 -m link_budget preset leo-s-band
leo-s-band: LEO 550 km, S-band 2.2 GHz downlink to a 1.2 m dish
(illustrative parameters, not a specific real satellite)
Slant range          : 992.8 km
EIRP                 : 17.59 dBW
Free-space path loss : 159.23 dB
Other losses         : 1.50 dB
Rx antenna gain      : 26.97 dBi
G/T                  : 2.34 dB/K
Received power       : -116.18 dBW
Noise power (in B)   : -130.17 dBW
C/N0                 : 87.80 dBHz
Eb/N0                : 14.79 dB
C/N (in B)           : 14.00 dB
Required Eb/N0       : 5.00 dB
Link margin          : 9.79 dB
Shannon capacity     : 112.94 Mbit/s
```

## Constants

| Constant | Value | Note |
|---|---|---|
| Speed of light `c` | 299 792 458 m/s | exact SI definition |
| Boltzmann constant `k` | 1.380649e-23 J/K | exact SI definition |
| `10*log10(k)` | ≈ −228.60 dBW/(K·Hz) | derived in code, hence the familiar +228.6 dBHz term |
| Earth mean radius `R` | 6371 km | spherical-Earth model |
| Earth `mu = G*M` | 3.986004418e14 m³/s² | circular-orbit velocity/period |

## Formulas

| Quantity | Formula | Module |
|---|---|---|
| Slant range | `d = sqrt((R+h)² − (R·cos el)²) − R·sin el` | `geometry` |
| Max central angle | `cos psi_max = R/(R+h)` | `geometry` |
| Circular-orbit speed / period | `v = sqrt(mu/(R+h))`, `T = 2π·sqrt((R+h)³/mu)` | `geometry` |
| Doppler shift | `Δf = −f·v_r/c` (v_r > 0 receding; non-relativistic) | `geometry` |
| Wavelength | `λ = c/f` | `antennas` |
| Parabolic gain | `G = η·(π·D/λ)²` | `antennas` |
| 3 dB beamwidth | `θ_3dB ≈ 70·λ/D` degrees (**approximation**, taper-dependent) | `antennas` |
| Pointing loss | `L ≈ 12·(θ_offset/θ_3dB)²` dB (**approximation**, Gaussian main lobe) | `antennas` |
| EIRP | `EIRP = P_tx + G_tx − L_feeder` (dBW) | `antennas` |
| Free-space path loss | `FSPL = 20·log10(4πd/λ)` dB | `budget` |
| Noise power | `N = k·T·B` | `budget` |
| Figure of merit | `G/T = G_rx − 10·log10(T_sys)` dB/K | `budget` |
| Received power | `P_rx = EIRP − FSPL − L + G_rx` (dBW) | `budget` |
| Carrier/noise density | `C/N0 = EIRP − FSPL − L + G/T − 10·log10(k)` dBHz | `budget` |
| Energy per bit | `Eb/N0 = C/N0 − 10·log10(R_b)` | `budget` |
| Required TX power | budget inverted for a target Eb/N0 + margin | `budget` |
| Shannon capacity | `C = B·log2(1 + SNR)` | `budget` |
| BPSK / Gray QPSK BER | `Pb = Q(sqrt(2·Eb/N0))`, `Q(x) = 0.5·erfc(x/sqrt(2))` (exact, AWGN) | `modulation` |
| 16-QAM BER | `Pb ≈ 0.75·Q(sqrt(0.8·Eb/N0))` (**approximation**, Gray, AWGN) | `modulation` |
| Required Eb/N0 for BER | bisection on the BER relation | `modulation` |

## Presets (illustrative)

Parameter sets assembled from typical published figures for each link
class. They do **not** describe any specific real satellite; replace
the loss figures for real design work.

| Preset | Alt | Freq | P_tx | G_tx | G_rx | T_sys | Bit rate | Elev | Losses | Margin |
|---|---|---|---|---|---|---|---|---|---|---|
| `leo-s-band` | 550 km | 2.2 GHz | 2 W | 14.58 dBi (0.30 m dish) | 26.97 dBi (1.2 m dish) | 290 K | 20 Mbit/s | 30° | 1.5 dB | **9.79 dB** |
| `geo-ku` | 35 786 km | 12 GHz | 30 W | 40.12 dBi (1.0 m dish) | 39.20 dBi (0.9 m dish) | 200 K | 60 Mbit/s | 35° | 3.0 dB | **7.23 dB** |
| `cubesat-uhf` | 500 km | 437 MHz | 0.5 W | 2.00 dBi (omni) | 12.00 dBi (Yagi) | 290 K | 115.2 kbit/s | 30° | 1.8 dB | **10.12 dB** |

Dish gains use aperture efficiency η = 0.60–0.65 (see `presets.py`).

## Project layout

```text
link_budget/
  constants.py    physical constants (exact SI where applicable)
  geometry.py     slant range, visibility, orbit, Doppler
  antennas.py     dish gain, beamwidth, pointing loss, EIRP
  budget.py       FSPL, noise, C/N0, Eb/N0, margin, required power, Shannon
  modulation.py   BPSK/QPSK/16-QAM BER and required Eb/N0
  presets.py      illustrative LEO / GEO / CubeSat parameter sets
  sweep.py        margin vs elevation/frequency, CSV + plot export
  cli.py          argparse CLI (budget/required-power/sweep/preset/ber)
tests/            61 unittest tests with known-case checks
```

## Limitations

- **Spherical Earth** (mean radius 6371 km): no oblateness, terrain,
  refraction or orbit propagation (no TLE/SGP4).
- **Losses are inputs**: atmospheric absorption, rain fade and
  polarization mismatch must be supplied in dB by the caller; no
  ITU-R propagation model is implemented.
- **Approximations are named**: beamwidth `70·λ/D`, pointing loss
  `12·(θ/θ_3dB)²`, 16-QAM BER, and the non-relativistic Doppler
  formula (error ~ (v/c)², negligible for Earth satellites).
- Frequency sweeps hold antenna gains fixed to isolate FSPL; a real
  retune of a fixed dish also changes gain as `G ∝ f²`.
- BER relations assume uncoded transmission on an AWGN channel with
  coherent detection; coding gain must be folded into the required
  Eb/N0 by the caller.
- Plots are generated only on demand to a caller-supplied path; no
  binary artifacts are part of the project.

## License

MIT — see [LICENSE](LICENSE).
