# First power and validation on a bench

[Assembly](Assembly.md) · [Detector and circuit](Design.md) · [Firmware and reader](Firmware.md) · [Existing evidence](Validation.md)

**No physical tests have been completed.** These are proposed screens for an isolated fixture with an inert sample and controlled light. Do not attach this hardware to a person or an animal. Keep the wearable experiment separate from medical measurements. A pattern generator can produce a convincing pulse in an empty fixture.

## 1. Verify the optical path before spending on the radio

Test one Eye first, then the matched pair. Use a regulated 2.2 V source through 220 Ω to Eye J1 pin 1 for a standalone head. Return to J1 pin 4. When using Link, its R1 or R2 provides this resistance. Keep all other supplies disconnected. Check polarity, shorts and the idle current before adding the next stage.

| Observation | Predicted target | Investigate if different |
|---|---|---|
| Head supply | About 2.20 V at the head. Model DC current 5.67 µA per head. | Check supply return, pin 1 and bypass orientation. Separate leakage from op-amp current. |
| REF at C1 and settled PPG on J1.3 | Both near 0.88 V. Use a very high input impedance buffer. | Divider loading, flux, output saturation or amplifier offset. A 10 MΩ meter loads a 600 kΩ reference. |
| Dark LIGHT on J1.2 | Near REF after settling | Check D1 polarity and stray paths into SUM. |
| Illuminated LIGHT | About 1.28 V at the nominal point | Adjust the light and filter. More light should raise LIGHT. |
| A small drop in transmitted light | Positive transient at PPG | Check D1 and U1 pins 5 to 7, C3/C4 and R8. |

Estimate DC current in nA as **(mean LIGHT − mean PPG) / 0.047** over a settled interval. Mean PPG approximates REF. Subtract each head's dark offset for more accurate matching. A steady 1.283 V and 0.885 V imply about 8.47 nA. Use two baffled lamp paths or a stable source with a diffuser. Match the reference within 10% by changing its optical density. A calibrated 1% transmission coupon with a matching OD 2 reference filter is a useful starting point. Record currents for each spectrum.

Wait at least 10 s after a large light change. Measure clean DC and check for clipping before applying any modulation. With the 47 MΩ feedback, even tens of nA can overload the head. A brighter panel can coincide with an unusably bright sensor. Adjust the optical attenuation independently of solar exposure.

## 2. Inject a calibrated small signal

**Electrical test.** On the tissue head only, add a temporary 10 pF, low-leakage C0G capacitor to SUM at the D1 cathode or R3.1. Keep the lead very short. Connect the other end to a low-noise, isolated generator referred to GND. Set the generator to a 0.88 V offset and start at zero AC amplitude. Use the actual voltage at a high-impedance load. A generator configured for 50 Ω can deliver twice its displayed value into an open circuit. Do not connect a generator directly to SUM. Keep the probe away from SUM, INV and the optical window. Leave both heads under matched **steady** DC illumination around 8.47 nA.

For a sinusoidal voltage, injected current peak ≈ 2πfCVpeak. The model includes movement of SUM with REF. Read PPG at the harness or through the ADC. A load on PPG also interacts with its 330 kΩ output resistor.

| Hz | Nominal current peak | Generator peak | Generator peak-to-peak | Predicted PPG peak | Counts peak |
|---:|---:|---:|---:|---:|---:|
| 0.8 | 8.47 pA | 168.51 mV | 337.01 mV | 15.90 mV | 27.1 |
| 1.2 | 4.235 pA | 56.17 mV | 112.34 mV | 8.27 mV | 14.1 |
| 1.2 | 8.47 pA | **112.34 mV** | **224.67 mV** | **16.54 mV** | **28.2** |
| 2.0 | 8.47 pA | 67.40 mV | 134.80 mV | 14.74 mV | 25.2 |
| 2.4 | 8.47 pA | 56.17 mV | 112.34 mV | 13.44 mV | 22.9 |

[Simulated fixture readings](../validation/analog/injection.csv) · [Test deck generator](../simulation/injection.py)

**Optical test.** Disconnect the generator and remove the temporary capacitor. Modulate the test light on the tissue side only using an external lamp driver. Measure the fractional light variation with a separate linear detector. For 0.1% peak, use a 0.2% peak-to-peak variation about the mean. A percentage setting on a dimmer does not establish this. Test the DC point, 0.2%, 0.1%, 0.05%, 0.04%, 0.03%, then zero. Repeat with independently controlled shared and local shadows. A change common to both channels should be rejected or suppressed. A periodic change confined to one path may be reported as a pulse. Log this as an artifact.

## 3. Check Link with external power

1. Disconnect Loop, Sun, panel, storage and all source emulators. Use no reader field. For initial tests leave R5 and R6 open. Check component rotation, solder bridges, VIN-to-GND and VDD-to-GND with power removed. Capacitors can delay resistance readings.
2. Connect an isolated, current-limited supply to **TP1 VIN and TP3 GND** with output disabled. Never feed TP2 or the J3 reference. Start at zero and limit to a few mA for the shorts check. Allow for C8, C9, C10 and C14 charging. If there is no unexpected load, allow short startup bursts with a 20 mA limit and bring TP1 slowly to 3.8 V.
3. Log the VIN where TP2 rises to approximately 2.2 V, then the falling threshold. Compare with [calculated corners](../validation/power/thresholds.csv). NFC nominal is 2.915 V up and 2.444 V down. PV nominal is 3.469 V up and 2.764 V down. Stop on unexplained heating or persistent current limiting. Check C13 effective capacitance under bias.
4. Power off, connect the heads and SWD probe, then power up. Use 2.2 V-compatible target sensing. Program [BUILD_CAPTURE](../firmware/build/BUILD_CAPTURE.hex) on the intended blank module as described in [Firmware](Firmware.md). The first acquisition needs stable illumination from the beginning. It records 960 scans, stops the RTC and holds the sample buffer. Read it before removing power or resetting.
5. Open the resulting `ear-capture.bin` in [EarPulse](../EarPulse.html). For a quantitative stationary test, run the checker below with Python, NumPy, SciPy and a C compiler from the project root.

```sh
python tools/check_capture.py ear-capture.bin
python tools/check_capture.py steady.bin --null
python tools/check_capture.py low-contrast.bin --target-mv 8.27
python tools/check_capture.py fast.bin --hz 2.4 --target-mv 13.44
```

The [synthetic 72 bpm capture](../validation/fixture/synthetic_tone.bin), [steady capture](../validation/fixture/synthetic_null.bin) and [motion control](../validation/fixture/synthetic_local_motion.bin) let you practice. Run the last two with `--null`. Motion is supposed to fail the null test. Passing a known-tone screen does not establish biological specificity.

The checker uses the last 18 s, fits DC, linear drift and one sine, and runs the same C detector. Suggested nominal acceptance is PPG peak within 20%, residual RMS below 2.5 mV per PPG channel, reference tone below 1.7 mV, no clipping, matched currents and at least 15 of 18 one-second decisions within 3 bpm. Require no estimates in a steady no-pulse run. Save repeated trials even when the network abstains.

## 4. Commission the NFC build

- Fit only its BOM. On wired TP1 power with no RF field, commission the mailbox once on a new tag using the separate [factory procedure](Firmware.md). Then use BUILD_NFC. Disconnect bench power and debugger before harvesting. The sensor and processor use the tag's rectified output. ST warns that harvesting can interrupt communication in [AN4913](https://www.st.com/resource/en/application_note/an4913-energy-harvesting-delivery-impact-on-st25dvi2c-series-behaviour-during-rf-communication-stmicroelectronics.pdf).
- Check Loop continuity before installing. Estimated winding resistance is 1.49 Ω excluding vias, wires and contacts. A low resistance across J1 is expected. Check visually for bridges between neighboring turns. Measure inductance and Q where possible. Route a short insulated pair to J4. Solder with all supplies absent.
- Use a weakly coupled pickup loop and a calibrated VNA with the assembly in its final geometry. Observe the resonance with the tag attached. Avoid a direct 50 Ω connection across the installed tag. Start Link C6 at 6.8 pF with C7 absent. If the peak is high, increase capacitance. If low, reduce it. Use the [trim calculator](../EarPulse.html), remeasure and repeat under the intended load, cable routing, enclosure and sample. An isolated coil with no IC needs a different capacitance.
- With a current-limited bench source in place of the **disconnected** tag output, characterize the reservoir at the R6 input. Do not drive U1 pin 1. For example, temporarily lift the VEH end of R6 and feed the free resistor end through 100 Ω. Use common ground and no other supply. Test 3.0 V, 3.3 V and 4.0 V at limits of 100 and 500 µA. Log voltage, time to boot, reset count and report opportunities. Restore R6 after discharging the reservoir.
- Check actual capacitance of the four reservoir MLCCs at working voltage and temperature. Use measured ΔQ/ΔV in the startup model. Aim for at least 150 µF effective near turn-on. Evaluate initial charge and LDO/processor inrush on a scope. A slow, repeatedly collapsing TP1 means the field or storage cannot maintain this operating point.
- Open the Android receiver and select NFC. Keep a compatible NFC-V reader aligned for 30 s or longer. Compare TP1 and TP2 under active interrogation against the wired characterization. Confirm increasing packet sequence and stable results under the controlled tone. Repeat at offsets and after interrupting the field. A tag UID alone establishes neither delivered power nor valid sensing.

## 5. Commission the PV build

- Omit the NFC path. Use the solar R7. Start with the Link disconnected. Check Sun separately on a current-limited PV emulator with a realistic I-V curve. Verify the boost switch waveform and the sampled open-circuit fraction. The [BQ25504](https://www.ti.com/lit/ds/symlink/bq25504.pdf) needs sufficient cold-start voltage and power. Shorting the input to simulate darkness can alter behavior. Cover the panel or switch off the emulator.
- Use only two separately characterized, discharged [GA109F cells](https://www.cap-xx.com/products/ga109f) with the indicated polarization. Measure capacitance and leakage first. Select a pair within about 10% of one another and with ≤1 µA difference in settled leakage at the same voltage and temperature. The 200 kΩ bleeders are slow. Monitor **both** cell voltages throughout startup, charge and discharge. Use isolated or differential measurement to avoid shorting the midpoint to bench ground. Set a bench stop at 2.3 V on either cell. Do not approach or exceed the 2.5 V working rating. Never short a charged cell or rely on the total-stack cutoff alone.
- Check Sun J2 stack cutoff near 3.89 V and each cell for imbalance. Connect Sun J3 to Link J5 only after characterizing both subsystems with their sources disconnected and storage discharged. Install BUILD_SOLAR under wired power beforehand. The software sends open advertisements, including the warm-up state. Test one tag at a time.
- Measure panel input power, stack voltage, output current and estimated report availability on the same timeline. Test full illumination, abrupt shading, slow fading, cold start, recovery and RF bursts. A dark-room hold-up estimate only predicts electronics uptime. The optical sensor still needs photons.

## 6. Decide whether to continue

Record the actual results in a copy of [the bench log](../design/bench_log.csv). Repeat at least three cold starts per source condition. Record silence as missing data. If the first board misses the weak tone, isolate analog gain, DC headroom, humidity, RF interference and sampling faults before tuning the SNN. For clear periodic false positives, use another discriminating measurement such as an independent motion channel in a future revision. Changing the threshold alone cannot separate two identical optical waveforms.

A live-ear study would need an independently reviewed mechanical and electrical design, load and detachment tests, skin and hygiene assessment, and an appropriate approved measurement protocol. A cattle application also needs species-specific signal and motion evidence, weather sealing, secure retention with breakaway behavior and animal-welfare review. The current bench assembly is unsuitable for deployment.
