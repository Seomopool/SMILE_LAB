# NanoEye 4×4 | Instructions for Claude at the bench

## Goal

Build and run a small local acquisition program that turns light-dependent pulse trains from **NanoEye4x4_VthDiv** into a **4×4 grayscale image**. Two four-channel oscilloscopes and a SourceMeter are connected to this computer. Discover their actual models, interfaces and current configurations. One scope used previously was a Keysight DSOX1204G. Do not assume both are identical or that the SourceMeter has two source channels.

Aim for a recognizable static pattern first. Show the raw frequency matrix in Hz and the reconstructed image. Keep the raw data so results can be checked offline. Use real captures for the final result. Clearly label any simulated tests.

**Eight analog inputs cover half of the array.** Use two passes with a fixed, stationary target. The operator must move the eight signal tips between passes unless a physical switch or additional inputs are available. Software alone cannot switch unconnected pins. For live previews, show the eight connected pixels as a 2×4 image. Never present two successive passes as a simultaneous exposure.

## Board and signal

The EasyEDA project is nanoeye_single_neuron, board NanoEye4x4_VthDiv, schematic Schematic_4x4, layout PCB_4x4. The exported schematic and PCB matched on all 524 component pins. This was a design check. Physical behavior at 1.8 V remains to be verified.

Each of 16 independent SFH 2704 photodiodes charges a 100 nF capacitor Cm. When VMEM crosses shared VTH, a TLV3691 comparator drives OUT high. Rd (8.2 MΩ) charges Cd (120 pF). A SN74AUP1G17 Schmitt buffer then turns on Qr to discharge Cm. OUT falls and the SN74AUP1G14 inverter drives Qd to clear Cd. Both FETs are KUU DMN26D0UFB4-KUU. The nominal timing RC is 0.984 ms. Actual pulse width depends on switching thresholds, leakage and reset behavior.

**Brightness is encoded in rising-edge rate.** More light usually gives more pulses per second until saturation. Peak voltage is primarily set by VCC. Do not use peak amplitude as brightness or assume a fixed pulse width. A stuck-high channel is a fault candidate. There is no pixel-select bus, frame clock or digital image interface.

## Wiring reference

Look at the photodiode side with J1 along the bottom edge. This is the physical sensor orientation for the saved matrix. The first row is farthest from J1. Pixel pitch is approximately 3.30 mm. PD1 is upper left.

```text
        PD01  PD02  PD03  PD04
        PD05  PD06  PD07  PD08
        PD09  PD10  PD11  PD12
        PD13  PD14  PD15  PD16

J1      1   3   5   7   9  11  13  15  17  19   inner row
        2   4   6   8  10  12  14  16  18  20   board edge
```

J1 is mounted on the underside. With the header edge still down, left and right reverse when viewed from the back. Locate square pad 1. Check continuity between grounds 2 and 20 with power off.

| J1 pin | Function |
|---|---|
| 1 | VCC, positive supply |
| 2 and 20 | Common GND, supply return and probe grounds |
| 3 through 18 | OUT1 through OUT16, push-pull outputs. OUT number = pin number − 2 |
| 19 | VTH, shared analog threshold. Leave open for the internal divider |

Label the scopes A and B by serial number and keep those roles throughout the session. Each entry below is **pixel / J1 pin**.

| Pass | Scope | CH1 | CH2 | CH3 | CH4 |
|---|---|---|---|---|---|
| 1 | A | PD1 / 3 | PD2 / 4 | PD3 / 5 | PD4 / 6 |
| 1 | B | PD5 / 7 | PD6 / 8 | PD7 / 9 | PD8 / 10 |
| 2 | A | PD9 / 11 | PD10 / 12 | PD11 / 13 | PD12 / 14 |
| 2 | B | PD13 / 15 | PD14 / 16 | PD15 / 17 | PD16 / 18 |

For pass 2, move every probe tip **eight J1 pins forward**. Leave ground connections unchanged. Use insulated leads or a breakout. Keep the target, light and board fixed.

## Establish the bench state first

1. Inspect existing instrument software and drivers. Use the available VISA backend or vendor API. For SCPI-compatible devices, identify them with `*IDN?` and save model, serial, resource and firmware. Use the actual model's programming manual for waveform transfer and SourceMeter control. Do not issue a global reset. Start with read-only queries and save settings before changes.
2. Confirm physical wiring with the operator before sourcing. Determine whether the SourceMeter is wired to VCC, VTH, or only measuring. Never parallel two voltage sources or repurpose a live output. Check whether another supply already powers the board. Scope ground clips are generally common and earth-referenced. Connect them only to board GND. Check compatibility with the SourceMeter LO connection. Never connect a ground clip to VTH or OUT.
3. For a fresh setup using one available voltage source, power VCC at **1.80 V with 5 mA initial current compliance**, return to GND. This limit is a protective starting setting, not expected operating current. Never apply 5 V. If wiring is uncertain, ask before enabling. Stop on sustained compliance or voltage collapse. Record actual voltage and current. If the script enabled the supply, disable it on failure and before manual rewiring. Do not blindly change an existing operator-controlled setup.
4. With only one source, leave pin 19 open. The 7.5 MΩ upper and 2.2 MΩ lower divider sets VTH to 0.2268 × VCC, about **0.408 V at 1.80 V**. A 10 MΩ meter lowers this to about 0.349 V. Disconnect the meter and wait at least one second before capture. Keep VTH identical for all passes and calibration runs.
5. If the operator already has a separate reference source on pin 19, **0.250 V** is a useful starting point at 1.8 V. Verify the source holds this voltage against the divider and shares ground. Enable VCC before VTH and disable VTH before VCC. Never drive an unpowered board or set VTH above VCC. With one supply, an optional passive alternative is a **2.7 MΩ resistor** from 19 to 20, installed with power off, giving about **0.250 V** at 1.8 V. Do not combine these alternatives by default.
6. The MOSFET's on-resistance is specified at 2.5 V and 4.5 V gate drive. If the reset fails at 1.8 V, first verify wiring. A separate diagnostic configuration is **3.00 V VCC with a temporary 1 MΩ resistor across 19–20**, yielding about 0.252 V. Change wiring only with power off and verify connected equipment tolerates the new level. At 3 V without the shunt the 0.680 V threshold may prevent firing. Recalibrate after any change.

## Prove the signal before imaging

- Test OUT1 on J1 pin 3. Use a 10× passive probe with matching scope attenuation, DC coupling and high-impedance input. No 50 Ω termination or pull-ups. Avoid probing DLY or VMEM during imaging. A 10 MΩ probe on DLY can stop reset.
- At 1.80 V, start at 500 mV/div, 20 ms/div, rising edge at 0.90 V, Auto mode. Put 0 V near the bottom of the screen. Zoom to 0.5 ms/div to inspect a pulse. After changing supply voltage, adjust vertical range and trigger accordingly.
- Compare fully covered, dim and steady bright light. Check low and high levels and pulse widths. Confirm OUT returns low and rate usually rises with illumination. A working pixel need not fire in darkness. Test a second pixel before assuming a board-wide failure.
- If all channels are quiet, verify VCC, probe ratio, J1 orientation, illumination and VTH. If a channel stays high, check the reset path and Ubuf pin 4 (GQR). If pulses appear only when probing VTH, the meter is lowering the threshold.
- A bare array does not focus a scene. For the first image, use an opaque mask with a large **L** opening directly over the sensor array and a diffuse, steady light. Block side light. For a distant scene, add imaging optics focused onto the array. Avoid flickering or PWM lighting when possible.

## Acquisition program

Prefer Python with the available instrument library, NumPy and Matplotlib. Adapt to the installed environment. Provide commands for discovery, a one-channel check, two-pass capture, and offline reconstruction. Include an explicit operator pause for rewiring. Do not silently continue when a scope, channel or pass is missing.

1. Enable all four channels on each scope. Use ordinary sample acquisition with a time-based or Auto trigger that completes even in darkness. Avoid averaging and trigger waits that require a pulse on CH1. For a static scene the scopes need not share a trigger. Start them close together. Record actual start times and window lengths.
2. Aim for **1–2 s of continuous data per channel at ≥100 kSa/s** initially. Check what four-channel mode actually provides. Aim for at least 20 samples per narrowest observed pulse. If memory is limited, use several shorter records. Stop or freeze each acquisition before reading its four channels so they share the same record. Verify that successive records are fresh.
3. Transfer raw waveform samples and each channel's preamble. Decode byte order, signedness, time increment, offset, reference and vertical scaling according to its model. Confirm a known voltage on screen agrees with decoded volts. Check transferred point count and duration. Screen-decimated traces can miss narrow pulses. Avoid relying solely on automatic frequency measurements.
4. Count rising edges offline with hysteresis. Start armed only after observing a sample ≤0.3 × VCC. Count once when the signal reaches ≥0.7 × VCC, then require a return below the low threshold to rearm. At 1.8 V those thresholds are 0.54 and 1.26 V. Check observed levels before adjusting. Record high-time fraction, min/max, pulse width and interval statistics. Flag clipping, invalid data, stuck-high and suspiciously short transitions. Do not count a window starting high as a new edge.
5. Estimate Hz as total accepted edges divided by actual captured seconds. Exclude gaps between records and reset edge state for each discontinuous record. Extend the capture to 5–10 s for slow pixels. Zero events only places a limit on the detectable rate. A quiet pixel under bright flat illumination needs investigation.
6. For each pass record **dark**, **uniform bright flat field**, then **masked scene**, without moving the board. Keep exposures, distance, illumination and reference settings repeatable across both passes. Use a fixed mask holder or guides. If exact repositioning is impossible, first obtain the two scene passes with the mask untouched and collect calibration separately. Note any lighting drift between rows 2 and 3.

## Make the image

For each pixel i calculate the following using rates in Hz.

```text
span[i] = flat[i] - dark[i]
brightness[i] = clip((scene[i] - dark[i]) / span[i], 0, 1)
image[row, col] = brightness[4*row + col]     # zero-based row-major order
```

Reject nonpositive or noise-sized spans, stuck outputs and missing channels. Mark those pixels invalid in a separate mask and visibly distinguish them in the preview. Do not paint missing channels black or interpolate them silently. If there is no flat field yet, show the raw Hz heatmap with one shared scale across both passes. Avoid separately normalizing each half. This gives relative brightness, not calibrated optical power.

Save a timestamped folder containing raw samples and preambles, instrument settings, supply readings, probe map, timestamps, a 16-row CSV with rates and flags, a 4×4 Hz matrix, a native 4×4 grayscale PNG, a validity mask and an enlarged nearest-neighbor preview with pixel numbers and Hz. Preserve the physical orientation. If optics invert the scene, save a separately labelled corrected view.

## Acceptance test and report

- Test the software offline with synthetic pulse trains, constant high/low, noisy edges and missing channels. Confirm all 16 pixel positions and the transition from PD8 to PD9.
- Show an actual waveform and measured frequency for PD1. Then demonstrate the L pattern with bright pixels **1, 5, 9, 13, 14, 15, 16**. This catches mirroring, channel swaps and pass-order errors.
- Report actual instrument IDs, capture settings, measured supply and threshold conditions, invalid pixels and repeatability. State whether a result is a two-pass static image or a live eight-pixel preview. Give the operator one command to repeat the capture.
- If hardware access fails, complete the offline pipeline and identify the precise connection, driver or operator action still needed. Do not claim an acquired image without measurements.

## References

The handoff is self-contained. The accompanying NanoEye4x4_VthDiv.pdf shows the circuit, connector and PCB views. NanoEye4x4_Bench.html is a manual test log configured for the **3 V diagnostic setup** and does not control instruments.

- [SFH 2704 photodiode, page 5](https://look.ams-osram.com/asset/28f3c7c8-8154-42c8-954a-9238199f9517/SFH-2704.pdf#page=5)
- [TLV3691 comparator](https://www.ti.com/lit/ds/symlink/tlv3691.pdf)
- [SN74AUP1G14 inverter](https://www.ti.com/lit/ds/symlink/sn74aup1g14.pdf) and [SN74AUP1G17 buffer](https://www.ti.com/lit/ds/symlink/sn74aup1g17.pdf)
- [KUU DMN26D0UFB4-KUU](https://datasheet.lcsc.com/datasheet/pdf/ba6ffce03572d906f16c477bc78268c4.pdf?productCode=C53671067)
- [Keysight X-Series front-panel setup](https://www.keysight.com/content/dam/keysight/en/doc/gate/posters/5990-8694.pdf). Obtain programming references for the exact discovered models before writing instrument commands.
