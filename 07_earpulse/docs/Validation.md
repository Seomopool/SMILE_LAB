# Verification record

[Main project](../README.md) · [Methods and code](Rebuild.md) · [Physical test plan](Bench.md) · [Sources](Sources.md)

**Scope.** This record covers integrated circuit simulations, signal replay, processor emulation, circuit-board checks and mechanical fit in CAD. No device was manufactured, flashed or measured. No hardware RF session, human measurement or animal study took place. The output is a bench design for review.

## Analog path

![Modeled gain and recovery after darkness](plots/analog.png)

The [one-head deck](../simulation/eye.cir) uses the TI OPA2379 macromodel, 220 Ω supply feed, 13.4 pF junction, 1 GΩ shunt, 10 pF extra input capacitance and 25 pF per output wire. The nominal supply is 2.2 V. The nominal test superimposes 8.47 pA peak at 1.2 Hz and 5% peak flicker at 120 Hz on 8.47 nA DC. The output rises when the transmitted light falls. Current sources represent the photodiode and illumination.

| Check | Result | Implication |
|---|---|---|
| [Operating point, gain and tone](../validation/analog/summary.csv) | LIGHT 1.283 V, REF 0.885 V, 1.956 GΩ at 1.2 Hz, PPG 16.607 mV peak. Model current 5.67 µA per head. | 28.34 counts peak on the nominal ADC scale. |
| Noise calculation | Model 0.070 mV RMS over 0.05 Hz to 1 kHz. Added photocurrent shot term 0.178 mV RMS. Quadrature combination 0.191 mV RMS. | Idealized. The extra ADC noise in replay is 0.60 mV RMS. The silicon, cable and environment are unmeasured. |
| Dim and stronger tones | At 1.694 nA, 0.1% gives 3.32 mV peak. At 8.47 nA, 0.5% gives 82.83 mV peak. | Analog visibility alone does not meet the reporting criteria. |
| [Flicker and supply stress](../validation/analog/stress.csv) | 120 Hz ripple about 0.066 mV peak in the nominal run. A 10 mV peak rail tone at 1.2 Hz generates 0.83 mV peak at PPG. | Test multiple lighting spectra and aliased frequencies. RF effects were not modeled. |
| Contamination | In the clean sine test, 16.57 mV peak fell to 14.12 mV with 1 GΩ rail-to-SUM leakage and 6.06 mV with 100 MΩ. A 1 GΩ coupling leakage shifted DC by about 27 mV. | Clean, dry, guard and measure. A 10 pA electrical pickup alone produced 19.56 mV peak. |
| [Recovery](../validation/analog/recovery.csv) | With R8 at 4.7 MΩ, the 0 to 8.47 nA step recovered to within 3 mV in 4.28 s. A 0 to 24 nA step took 5.18 s, and 35 to 8.47 nA took 4.88 s. | Tested nominal light steps after power is stable. Firmware blanking is 6 s plus fault hold and interval gathering. |
| [10 pF injection](../validation/analog/injection.csv) | A 112.337 mV peak 1.2 Hz stimulus under steady light gave 16.54 mV peak. | A reproducible target for the first board. |
| Overload | At 35 nA the TIA runs into the rail and AC gain collapses. | Reject this condition. Clipped behavior of a macromodel is approximate. |

Reported mV amplitudes are **peak**. [Gain](../validation/analog/gain.csv) is V/A. [Noise](../validation/analog/noise.csv) is V/√Hz. The shot term integrates 2qI times squared transimpedance from the AC sweep. The transient files are decimated viewing traces. Their saved time grid is not a precision 120 Hz spectrum. The primary tone measurements use full solver output. Electronic noise, shot noise and digitizer noise do not appear randomly in the SPICE transients.

The faster model includes the unbuffered REF motion caused by C6, R8 and photocurrent return. [Transfer comparison](../validation/analog/transfer.csv) against the manufacturer model shows a 0.14% gain difference at 1.2 Hz and at most 2.59% at the tested frequencies from 40 through 165 bpm. The analytical model uses linear filters and clipping. It lacks rail recovery, PCB leakage and ADC kickback. Reference movement accounts for roughly 9% gain relative to a fixed reference at 1.2 Hz.

## Network sensitivity and artifacts

![Synthetic weak-signal sweep](plots/sensitivity.png)

The [sweep](../validation/signal/sensitivity.csv) uses 12 DC values, 13 contrasts, 48, 72, 120 and 150 bpm, eight randomized trials per rate and 18 scored one-second decisions per trial. The figure shows selected grid points. At 8.47 nA the 0.05% test (4.235 pA peak) gave 576/576 estimates within 3 bpm. At 0.04% it gave 483/576 and at 0.03% only 1/576. These are controlled sinusoids. This is a grid result, not a guaranteed detection limit.

The [random-rate experiments](../validation/signal/synthetic.csv) use 64 runs per condition, 45 s each, 50 to 146 bpm and 33 scored decisions per run. Each case has 2,112 one-second checks. Component draws use ±1% for selected resistors, ±5% for signal capacitors and ±10% for the bias capacitor. Residual flicker, reference mismatch, a 0.20 mV RMS noise term at PPG and 0.60 mV independent ADC noise are assumptions. The same ADC frames are passed with the inhibitory synapse enabled and disabled. Both versions keep the reference fault gates.

| Synthetic case | Reports | All checks within 3 bpm | Without inhibition, within 3 bpm |
|---|---:|---:|---:|
| Stationary 0.1% | 100% | 100% | 100% |
| Pulse plus matched 0.1% shadow | 100% | 99.95% | 16.38% |
| Shadow amplitude mismatch of 20% | 97.35% | 94.03% | 18.37% |
| Large 1% shadow | 0% | 0% | 3.12% |

Steady light, shared periodic shadow without a pulse, and overbright conditions generated no rate in this synthetic set with inhibition. **Local motion with no pulse generated false estimates at every evaluated second.** If the tissue waveform alone resembles a cardiac pulse, two optical channels cannot uniquely establish its origin. The quality number does not address that ambiguity. The [SPICE replay](../validation/signal/spice_replay.csv) separately repeats five-second segments, with 30 events per 25 scored seconds at a median 72 bpm in the nominal case and 0 events for flicker alone.

## Recorded waveform replay

![Coverage and conditional error for each evaluation record](plots/replay.png)

The [PhysioNet BIDMC dataset](https://physionet.org/content/bidmc/1.0.0/) contains 53 monitor recordings. The script checks all 106 source CSV files against the published hashes during download. Each PLETH trace is centered and divided by half its 5th to 95th percentile span across the whole record, assigned 0.1% peak-scale light modulation, filtered at 125 Hz, resampled to 32 Hz and quantized. The reference has synthetic light and noise. This offline amplitude normalization uses future samples. The SNN itself is causal. It has hand-set weights and no learned model.

One score per second is compared at timestamps 12 through 479 to the monitor HR derived from ECG, with no shift optimization. The output used is the firmware state at the corresponding sample. This measures estimates independently of packet cadence. Record 23 starts its numeric stream at −1 s. Timestamp joins account for that. Four unavailable HR labels are omitted from record 27. Consecutive scores overlap. They are not independent trials.

| Records | Eligible s | Reporting s | Coverage | Mean absolute error when reporting | Within 3 bpm, all seconds | Errors >10 bpm |
|---|---:|---:|---:|---:|---:|---:|
| Development 1–10 | 4,680 | 3,987 | 85.19% | 0.678 bpm | 83.55% | 4 |
| Evaluation 11–53 | 20,120 | 13,609 | 67.64% | 1.747 bpm | 61.23% | 363 |
| All 53 | 24,800 | 17,596 | 70.95% | 1.505 bpm | 65.44% | 367 |

See [per-record results](../validation/signal/bidmc_records.csv), [aggregate results](../validation/signal/bidmc_summary.csv) and [without inhibition](../validation/signal/bidmc_no_reference.csv). Record 28 had 14.1% coverage. Record 41 had 12.41 bpm conditional error. Removing inhibition on records 11–53 gave 67.25% coverage and 1.737 bpm conditional error, close to the main result. These recordings provide no measured second channel, so they cannot test real ambient cancellation. The evaluation subset was replayed as electrical model errors were corrected. Treat it as an engineering comparison, not a blinded prospective study.

## Harvested power and communication

![NFC reservoir behavior and solar power requirement](plots/power.png)

The [budget](../validation/power/budget.csv) gives scenario estimates, not component guarantees. It assumes 4.5 mA for 180 µs per 32 Hz wake in the nominal case. Additional NFC traffic uses 5 mA for 3 ms per second, or BLE uses 12 mA for 2.1 ms per 2.005 s. The higher-load scenario increases current, active duration and leakage. The gate, linear regulator, bleeders and converter are included in upstream current.

| Mode | 2.2 V load, nominal / high | Upstream at 3.6 V, nominal / high |
|---|---|---|
| NFC | 133.48 / 227.03 µA | 137.28 / 232.63 µA before R6 and diode losses |
| Solar | 55.05 / 108.84 µA | 70.45 / 128.84 µA at storage |

NFC uses 150 µF **effective**, a 0.27 V diode, 100 Ω assumed source resistance plus R6 and piecewise current limits. From 3.3 V limited to 500 µA the rail crossed threshold at 1.58 s and stayed on for the rest of the 24 s run. At 100 µA there were ten stops. At 3.0 V the board never started. A 750 ms field loss caused a reset. With a higher start threshold and 0.32 V diode, even 3.3 V at 500 µA failed to start. At 4.0 V and 500 µA the tested higher load sustained operation. This models the source at V_EH, not electromagnetic coupling or phone behavior. See [NFC cases](../validation/power/nfc.csv), [sensitivity](../validation/power/nfc_stress.csv) and [startup margin](../validation/power/startup.csv).

[Loop estimates](../validation/rf/coil.json) give 3.319 µH by the square spiral expression and 3.238 µH by a strip integration. At the first value 13.56 MHz needs 41.51 pF total. Allowing 28.5 pF tag capacitance and 6.21 pF assumed parasitics gives 6.8 pF to start. [Trim cases](../validation/rf/trim.csv) illustrate sensitivity. The tag capacitance, Q, cable, loading, environment, field distribution and resonance need actual measurements. Range has not been estimated.

At 75% assumed efficiency the panel must supply 0.338 mW nominal or 0.618 mW at higher load to maintain 3.6 V. Nominal support at the upper cutoff requires about 0.369 mW. Two nominal cells store about 0.319 J between 3.892 and 2.764 V. The [storage model](../validation/power/solar.csv) gives about 22.9 min nominal or 12.5 min at higher load without panel input. The [cold-start scenario](../validation/power/solar_charge.csv) assumes 5% efficiency to 1.77 V and 75% thereafter. A source delivering 1 mW at each operating point takes roughly 67 min from empty. Leakage, actual startup behavior and changing illumination may prevent startup entirely.

The [stack check](../validation/power/stack_screen.csv) shows why total voltage alone is unsafe. Combining the published 106 and 204 mF endpoints could put about 2.63 V on the smaller cell during a fast rise to 4.0 V. Even a steady-state leakage mismatch can defeat the 200 kΩ shunts. Bench-screen and individually monitor both cells. A deployed design needs independent cell protection.

## Digital, CAD and fabrication checks

- [Image checks](../validation/firmware/arm.txt) independently parsed HEX checksums, compared every programmed byte against the ELF and ran all four Thumb images from reset in a Cortex-M4 emulator. Clock, GPIO/I²C, SAADC, RTC and radio events were mocked. A 72 bpm input ended at 72 bpm on both links. Short DMA and missing ticks were rejected in capture mode. This does not establish event latency, sleep current, revision errata or actual RF packet reception.
- [Protocol tests](../validation/firmware/protocol.txt) exercised 230,400 stress frames under sanitizers, mocked mailbox cases and C-to-Java parsing including 104 single-bit corruptions. [Browser tests](../validation/firmware/web.txt) compared 6,720 ADC frames with native C and checked export, import, views, tuning and mobile widths. [APK signature](../validation/firmware/apk.txt) verifies the test package only.
- [KiCad reports](../validation/kicad/audit.json) gave zero reported ERC and DRC violations, unconnected pads or parity errors on four unique designs. Standard ignored checks are listed in each report. Independent scripts compare the pin ledger, physical pads, traces, vias, filled planes, keepout and same-net spiral continuity and spacing. [Gerber audit](../validation/plots/audit.json) matched 230 copper pads and 72 plated drill coordinates across one of each design. [Copper connectivity reconstruction](../validation/plots/connectivity.json) ignored net labels and joined the plotted shapes through the drill annuli. All 46 nets and 28 intentionally unconnected pads matched, with a 0.1675 mm minimum gap between different nets. Two [negative controls](../tests/artwork.py) added a short or removed part of the winding in temporary copies. Both were detected. This reader supports the specific Gerber subset exported here. No fabricator DFM or solderability review has been performed.
- [Eight assemblies](../validation/mechanical/interference.json) passed solid intersection tests. [Tag routing](../validation/mechanical/tags.csv) checked 26 nominal wire paths against component envelopes and other paths, excluding the shared midpoint junction. The fixture also checks coupon and lead space. Real cable bends, assembly tolerance, force, handling, RF clearance under bending and weather resistance remain untested.
