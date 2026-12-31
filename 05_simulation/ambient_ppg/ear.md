# Ambient-light earlobe clip

A 10 nF pixel is worth testing indoors if the light reaching it through the lobe produces about 8.5 nA or more and the heartbeat modulates this by about 0.5% peak. These values describe one successful simulation point. The ear's actual optical transfer and pulse amplitude are unknown.

Use the SFH 2704 facing the back of the lower lobe, leave the outside of the lobe exposed and shield the edges around the sensor. Keep pressure low and stable. A second outward-facing attenuated channel can flag changes in lighting. An in-ear package would shade the light path.

## What was simulated

Run `python3 ear.py` with NumPy 2 from this directory to regenerate [ear.csv](ear.csv). [Model and assumptions](README.md) apply except for the optical transfer. The ear simulation bypasses the finger spectrum. For each light source the assumed transfer is the ratio of photocurrent through the lobe to direct photocurrent with the same illumination at the clip. It includes geometry and spectral weighting. No light bypassing the lobe is included. Transfer may differ between light sources. White LED results use the unfiltered diode's visible response and do not establish IR-only operation.

The [earlobe study](https://www.mdpi.com/2079-6374/15/7/406) measured 2.7–4.8 mm thickness in 16 adults, with spectroscopy starting at 900 nm. That does not establish visible-light transfer to this chip. The [UW PPG Earring](https://ubicomplab.cs.washington.edu/pdfs/ppg_earring.pdf) used active reflective sensing and discusses placement and pressure.

At 500 lux from a white LED, a bare diode would generate about 847 nA. Results below assume 10 µs timestamps, 120 Hz flicker and 0.5% peak modulation. Each condition had 48 independent 20 s trials with pulses and 48 controls without pulses. Success requires an accepted estimate within 3 bpm.

| Assumed transfer | Light current | Stock 100 nF rate | Correct at 100 nF | Correct at 10 nF | False alarms at 10 nF |
|---|---:|---:|---:|---:|---:|
| 0.1% | 0.85 nA | 4.05 Hz | 0 | 0 | 0 |
| 0.3% | 2.54 nA | 4.53 Hz | 0 | 33 | 0 |
| 1% | 8.47 nA | 6.19 Hz | 29 | 48 | 0 |
| 3% | 25.41 nA | 10.87 Hz | 48 | 48 | 0 |

At 1% transfer with 10 nF, the estimate fell to 26/48 at 0.2% peak modulation and 1/48 at 0.1%. Adding a periodic 1% shadow produced 48/48 false alarms in controls. At 5,000 lux under the solar spectrum the stock board recovered 48/48 at 0.1% transfer and 0.5% modulation. These results are specific to the assumed noise and illumination. Board power estimates exclude the reference source, processing and RF system.

## Quick screening on stock V1

Use a battery-isolated setup. Compare a light-tight cover, the lobe with the outer face illuminated, and the same placement with the outer face shaded. Record the same pixel for 30 seconds per condition with an independent pulse reference. At 1.0 V and externally forced 35 mV, 8.47 nA corresponds to roughly 2.4 spikes/s above the modeled covered level on the 100 nF board. Verify that the extra light has passed through tissue and that the modulation tracks the independent pulse. This test checks sensitivity before changing capacitors. Reject peaks that follow head motion or the ambient reference.
