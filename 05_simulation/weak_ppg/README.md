# NanoEye weak PPG receiver • Rev A

A single-channel bench prototype for an LED-free earlobe clip. Target a **0.1% peak change in 8.47 nA** at 1.2 Hz (72 cycles/min). This is the illustrative 500 lux, 1% effective optical transfer point in the [ear model](../ambient_ppg/ear_led.md). Neither transfer nor pulse contrast has been measured on a wearer. The unfiltered photodiode receives visible and near-infrared light.

[Full-size schematic](schematic.svg) · [Parts and wiring](bom.csv) · [ngspice deck](weak_ppg.cir) · [Simulation checks](results/checks.txt)

![Schematic](schematic.png)

## Why this circuit

The [previous SNN test](../ambient_ppg/snn_beats.md) missed most beats at 0.1% modulation. Here the photodiode feeds a continuous transimpedance amplifier (TIA). The second amplifier rejects the large steady voltage and amplifies the much smaller changing component. Use a fresh diode or isolate both pads completely from the old pixel and its reset circuitry. This design replaces one pixel. It needs a clean 2.0 V rail.

1. **U1A** holds the SFH 2704 at nearly zero bias. Photocurrent flows from SUM to REF. Expect TIA ≈ REF + 47 MΩ × photocurrent. R1 and R2 have a 600 kΩ Thevenin resistance, so the diode return raises REF by about 5.1 mV at 8.47 nA. TIA measures approximately 1.203 V. C2 sets a 4.98 Hz feedback pole.
2. **U1B** inverts with a midband gain of 100. C3 and R4 set a 0.339 Hz high-pass corner. R5 and C4 add a second 4.98 Hz pole. Decreasing transmitted light makes GAIN rise. DC leakage through C3 can consume headroom. At 0.4 V across C3, 10 GΩ leakage gives about 1.9 mV output shift. Screen film capacitors before miniaturizing.
3. **R6 and C5** add a nominal 4.82 Hz pole. **R7 and C6** form a 0.47 s moving baseline. The loaded transfer from current to PPG minus BASE peaks around 1 Hz. The separate pole frequencies do not describe a flat passband. The [response table](results/response.csv) includes loading.
4. **U2** compares PPG with BASE. The nominal 17 mV window gives ±8.5 mV thresholds before offset. At 25 °C allow ±15 mV offset, so a centered sine needs roughly 23.5 mV peak for both crossings at either offset extreme, assuming typical hysteresis. Characterize each unit. At 3 Hz the target signal is only 19.9 mV peak. The comparator may miss pulses even with a visible analog waveform.

EDGE is a 0–2 V push-pull level. Timestamp rising edges as candidates. It carries neither a fixed pulse width nor the original pixel spike train. Check receiver logic thresholds or use a compatible level translator. An SNN expecting 56 events/s per pixel will need a new encoder or new weights. Keep PPG and BASE accessible for validation. To compare with a software detector, record the differential waveform using a high-impedance buffer and a synchronized reference.

## What the simulation found

![Simulated inputs and comparator logic](results/signal.png)

The TI op-amp model with a 1 GΩ assumed diode shunt, 13.4 pF junction capacitance, 10 pF stray capacitance and ideal 2 V supply predicts **3.76 GΩ** differential gain at 1.2 Hz. The 8.47 pA peak stimulus produces 31.8 mV peak. A 5% peak 120 Hz disturbance alone contributes about 0.137 mV peak in steady state. Dynamic runs start from a DC operating point and use a five-second scoring window after two seconds. They do not simulate power-up.

| Light input at the diode, plus 5% flicker | Rising edges in 5 s |
|---|---:|
| 0.1% pulse, 1.2 Hz | 6 |
| Steady light | 0 |
| 1% periodic shadow, 1.4 Hz, no pulse | 7 |

Changing C6 from 470 nF to 100 nF reduced the last excursion beyond ±8.5 mV after a 5% upward light step from 9.70 s to 3.90 s. U1B still clipped. Exclude intervals after clipping until the baseline and pulse waveform have recovered. A shadow within the pulse band can fully mimic a beat. Baffle the sides and stabilize clip pressure. Test a separate outward-facing reference channel before moving to a wearable. Attenuate that path to a comparable photocurrent. Direct room light can saturate this TIA.

- **Sensitivity.** At 1.2 Hz the nominal 8.5 mV half-window corresponds to 2.26 pA peak, or 6.25 pA at 23.5 mV. These are crossing estimates, not guaranteed limits. At 2 nA and 0.1%, only 7.51 mV reaches U2. See [current and contrast sweep](results/sensitivity.csv). All linear extrapolations require both op amps to remain in range. At about 23 nA the TIA approaches 1.9 V. For brighter conditions try R3 = 10 MΩ with C2 = 3.3 nF and recheck gain. 
- **Noise.** ngspice predicts 0.125 mV RMS electronics noise from 0.05 Hz to 1 kHz. Integrating 2qI times the squared transfer adds 0.326 mV RMS shot noise in quadrature, for about 0.35 mV RMS combined. This estimate excludes motion, excess resistor noise, humidity, supply ripple, variable leakage and comparator noise. No random noise was injected into the edge counts. These sinusoidal trials do not measure real beat accuracy.
- **Power.** Budget 2 V × (2 × 2.9 µA + 0.8 µA divider + 0.075 µA comparator) ≈ 13.35 µW typical before output loads. The TI model reports 11.29 µW at its DC operating point. Use the larger budget for planning and measure over supply and temperature. Neither includes RF harvesting, regulation, reader, SNN or backscatter. Only the analog receiver and comparator are budgeted.
- **Model limits.** The TLV3691 is represented by bias and supply currents plus a Python hysteresis rule. Delay, hysteresis spread, kickback and digital loading are omitted. No PCB parasitic extraction, production tolerance validation or hardware tests were performed.

## Bench bring-up

1. Use a clean PCB with a short SUM trace surrounded by a REF guard. Keep EDGE and radio lines away from SUM, INV and the diode. Remove flux. Avoid a solderless breadboard. Bypass each IC at its supply pins. Use high-impedance instrumentation. A 10 MΩ probe on BASE would strongly shift the threshold. Use an electrometer-grade buffer there, preferably ≥10 GΩ and low picoamp bias.
2. With no person connected, apply 2.0 V and allow the circuit to settle. Cover the photodiode and verify REF near 0.8 V, TIA near REF and GAIN clear of both rails. Check for oscillation at TIA and GAIN. Do not probe SUM directly. Illuminate steadily until TIA − REF is about 398 mV.
3. For an electrical test without a person, couple a **1.2 Hz, 112.3 mV peak** sine through a calibrated **10 pF C0G** capacitor to SUM. The generator and board share ground only on this bench fixture. The injected peak current is 2πfCV = 8.47 pA. Check actual amplitude at high impedance. Minimize stray feedthrough and compare with an injection-off control. Expect about 64 mV peak-to-peak between PPG and BASE and around six rising edges in five seconds once settled. Calibrate the actual coupling capacitor and parasitics.
4. Remove injection hardware. Repeat optically with a fixed diffuser, constant light, controlled light modulation and a moving shadow. Check the DC headroom before believing an edge count. Only consider on-body experiments with appropriately isolated equipment and independent optical pulse timing. Do not connect an ear-worn prototype to mains-referenced test equipment. This is an unvalidated research design.

## Reproduction

Use ngspice 47, Python 3.12, NumPy 2 and Matplotlib. Run in this folder. Download [TI SBOM496](https://www.ti.com/lit/zip/sbom496) and extract OPA2379.LIB separately for the vendor run. The model is not redistributed.

```sh
python3 run.py --ti /path/to/OPA2379.LIB
python3 draw.py
```

The [runner](run.py) writes results/ including [subsampled scope data](results/trace.csv). Without --ti it uses a simple single-pole linear amplifier and writes approx/ instead. That fallback omits rail limiting, amplifier noise and realistic saturation recovery. Ignore its large-step result. To repeat the slower baseline comparison change C6 to 470n in a copy of the deck and rerun there.

Sources for pinouts and electrical assumptions are the [SFH 2704 datasheet](https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf), [OPA2379 datasheet](https://www.ti.com/lit/ds/symlink/opa2379.pdf) and [TLV3691 datasheet](https://www.ti.com/lit/ds/symlink/tlv3691.pdf).
