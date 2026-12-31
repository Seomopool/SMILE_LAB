# LED-free pulse sensing with one NanoEye pixel

This is a sensitivity study for a stationary finger in transmission. It estimates whether a periodic change in blood volume can be recovered from inter-spike intervals. No device, RF link or participant was tested. The rates are synthetic pulse-detection results, not clinical accuracy or predictions of absolute blood flow.

![Simulated optical current and pulse recovery](feasibility.png)

## Decision

Try the existing 100 nF board first in steady daylight. At 5,000 lux the central model predicts 65 nA through tissue, 21.6 spikes/s, and about 1.37 µW on VCC for one active pixel and 15 covered. The rate estimate passed at all three timestamp resolutions. At 500 lux from the modeled white LED the 0.83 nA tissue signal adds only about 0.21 spikes/s over covered. Even a narrower decoder failed in the 48 flickering-light trials at both integration resolutions.

| Test at 5,000 lux with solar spectrum, 100 nF | Correct out of 64 | False detections in 64 no-pulse trials |
|---|---:|---:|
| Bare detector, stationary | 64 | 0 |
| Ideal 800–1000 nm band | 64 | 0 |
| Ideal 930–950 nm band | 0 | 0 |
| Bare, one tenth of nominal coupling | 13 | 0 |
| Bare, 0.1% peak pulse | 5 | 0 |
| Bare, 1% periodic movement artifact | 5 | 64 |

The model cannot distinguish rhythmic shadows from a heartbeat. Do not use a recovered frequency as proof of pulse sensing. A 100 pF swap with unchanged background makes reset occupy about 85% of the cycle under the 500 lux white LED and gives 0/64 recoveries. At 1 nF in that scene with background removed, 64/64 pulses were recovered, but 120 Hz flicker also caused 45/64 false positives. Changing C alone is a poor basis for a wearable design.

### First experiment

1. Use the unmodified SFH 2704, 1.0 V VCC and externally forced 35 mV VTH. Record rising edges for 30 s under opaque cover, then with a stationary diffuser and steady daylight. Shield side light and record the incident lux. Use the lab reader separately from the wireless power budget.
2. Test optical modulation at a known frequency (for example 1.2 Hz) with a reference photodiode, plus an unmodulated run at the same average light. A 5,000 lux nominal equivalent at the chip is 65 nA DC and 0.33 nA peak. Compare against the observed interval spread. Repeat with ambient flicker.
3. For a subsequent fingertip comparison use electrically isolated hardware, fingertip stationary, nail side facing daylight, pad facing the diode. Compare with an independent pulse reference. Record another pixel facing the illumination through an attenuator. Reject any peak also present in that channel. Repeat after shifting the finger and in weaker light.
4. If illumination is insufficient, characterize the dark rate under a verified light seal before testing 10 nF on a single pixel. Confirm reset, reference stability and power anew. Measure the entire tag on harvested DC before claiming 50 µW.

## What went into the model

- **Board measurements.** The [1.0 V descent](../../04_nanoeye/analysis/vcc_20261229.csv) gives 3.83 covered and 134.17 lit spikes/s per pixel. The board drew 1.31 and 7.42 µW respectively. Source lux was unknown. OUT high time of 1.872 ms is a proxy for dead time. The [V1 circuit](../../04_nanoeye/handoff/NanoEye_Claude_Handoff.md) used 100 nF and the experiment forced VTH to 35 mV. A standalone tag needs a suitable reference. The original divider alone would set about 227 mV at 1 V.
- **Optical inputs.** [SFH 2704 datasheet](https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf#page=5) gives 1.51 mm², 13.4 pF and 0.34 A/W at 535 nm. [optics.csv](optics.csv) uses the project's [V(λ) and LED-B3 data](../../06_nanoeye_v2/study/data/spectra.csv) and [approximate responsivity](../../06_nanoeye_v2/study/scripts/model.py), plus the global tilt column of [ASTM G173 via pvlib](https://github.com/pvlib/pvlib-python/blob/main/pvlib/data/ASTMG173.csv) averaged over 5 nm bins. Solar is the same spectrum scaled to different lux. A particular window, shade, lamp or phone lux meter can give different results. The model stops at 1000 nm. LED-B3 ends at 780 nm, so the LED simulation has **no modeled NIR above 780 nm**. This is not a measurement of the infrared output of any lamp.
- **Finger transmission.** [finger.csv](finger.csv) is a rough low, middle and high set of spectral curves sketched from [Fig. 6a, Determination of Finger Optical Properties Using an Integrating Sphere](https://www.mdpi.com/1424-8220/26/7/2173#fig_body_display_sensors-26-02173-f006). This study measured five male participants with Fitzpatrick type I skin, little fingers 12.25–13.8 mm thick, between nail and first joint. Signal below 650 nm was uncertain. The middle trace is illustrative, not a population median. The sphere collected diffuse light. A chip at a particular spot can receive a different irradiance. An **assumed** factor of 0.25 converts transmission to local irradiance for the main case. We also test 0.025 and 1. It includes placement, angular acceptance, gaps and shading. There is no universal factor for this geometry.
- **Current.** For incident illuminance L at the finger, estimate I = L × area × coupling × integral(S × T × responsivity × filter) / [683 × integral(S × V)]. S is the spectral irradiance shape and T is finger transmittance. The full band uses the bare diode. IR spans 800–1000 nm and 940 uses an ideal 930–950 nm passband, both normalized to original broadband incident lux. A reference sensor outside the finger would help identify changes in incident light.
- **Circuit.** Integrate C dV/dt = Iphoto + Ibackground − Iloss − V/R, with a floor at zero. Add 20 pF stray and 13.4 pF diode capacitance. Nominal R is 1 GΩ, loss 50 pA. Reaching 35 mV from zero requires over 85 pA total positive drive under these assumptions. Smaller C cannot fix an unreachable threshold. [thresholds.csv](thresholds.csv) varies loss and shunt resistance. The 0 Hz row means onset and the threshold must be exceeded. Other targets are spike rates, not pulse detection limits. Effective charge swing, shunt resistance, comparator offset and [hysteresis](https://www.ti.com/lit/ds/symlink/tlv3691.pdf), reset injection, temperature and rail ripple require measurement. The smallest capacitors are especially sensitive to reset charge and layout.
- **Background ambiguity.** A 100 nF × 35 mV swing at 3.83 Hz implies 13.51 nA equivalent drive after removing reset time. This could include stray light, leakage, reset behavior or threshold error. It is not a measured diode dark current. We separately model the full equivalent current persisting as capacitance changes and its complete removal. The covered 1 V [raw trace](../../04_nanoeye/runs/vcc_down_20261229_144141_covered.npz) sampled every 500 µs gives median channel interval SD 400 µs and CV 0.152% over only 3 s. It cannot establish jitter at other currents or capacitances. A separate [noise calculation](covered.csv) records each channel's results.
- **Power.** From the two V1 measurements use P = 1.135 µW + 2.926 nJ × total events/s, including a 16-channel fixed load. The exact intercept is calculated in model.py. Computed columns assume either 15 unmodified covered pixels or 16 identical pixels. Values for new capacitances or rates outside the measured range extrapolate. This omits the external reference generator, reader, tag logic, RF switching, regulation, storage and harvesting losses. 50 µW is assumed usable DC power on the tag. The GIGA is external lab equipment. There is no basis here to claim a complete 50 µW wireless system.

## Pulse recovery experiment

[simulate.py](simulate.py) uses exact exponential charging for each 1 ms block, solves the crossing time inside that block and holds reset before the next integration. Each of 104 cases has 64 pulse trials and 64 no-pulse controls lasting 20 s. Draw rates uniformly between 55 and 115 bpm, keep each constant, and randomize phase. No-pulse controls independently randomize all nuisance sources. Default modulation is sinusoidal at 0.5% of transmitted current **peak** (1% peak-to-peak). The weak and strong cases use 0.1% and 1% peak. These are hypotheses, not measured PPG. See [PPG dynamic range review](https://www.mdpi.com/2079-9292/12/12/2676).

Noise assumptions include 0.2% RMS independent cycle threshold variation, 5 µs RMS dead-time uncertainty, approximate kT/C and electron-counting noise on integrated charge, and 0.2% RMS optical variation at 10 Hz knots with linear interpolation. LED scenes also have 5% peak 120 Hz flicker unless disabled. The motion stress adds 1% periodic optical disturbance at a random 0.85–2.2 Hz. A real pulse changes shape and frequency, lighting may contain multiple harmonics, and RF-powered thresholds may drift. No packet loss or RF timing jitter is included beyond the selected timestamp step.

The decoder observes only event times quantized to 10, 100 or 500 µs. Estimate cumulative phase on a 20 Hz grid, difference to obtain rate, remove the mean, apply a Hann window and search a zero-padded spectrum from 45 to 150 bpm. With ≤5 events/s the full-band decoder abstains. A peak must be at least 20× median in-band power. This heuristic has no clinical calibration. Score correct within ±3 bpm and count abstentions as failures. A false detection is any accepted rate in a no-pulse control. The [narrower check](check.csv) repeats selected trials with a 45–108 bpm search, 55–105 bpm input and two integration resolutions. It uses 48 fresh trials per condition and resolution. High spike rates alone do not imply high pulse sensitivity.

## Reproduce

From this directory with NumPy 2 and Matplotlib installed, run the three scripts in order. With uv, use

```sh
uv run --with 'numpy>=2' python simulate.py
uv run --with 'numpy>=2' python check.py
uv run --with 'numpy>=2' --with matplotlib python plot.py
```

The scripts read the two linked local V1 files. Optical inputs are included. [sensitivity.csv](sensitivity.csv) has currents, static spike rates, reset occupancy, approximate single-cycle peak timing shift and power estimates. [recovery.csv](recovery.csv) has the simulated outcomes. In the CSV files, tissue indices 0, 1, 2 mean low, middle, high. The amplitude and coupling are fractions. A blank timing shift indicates no firing. The steady-state timing shift neglects variation within a single integration interval.
