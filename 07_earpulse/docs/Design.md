# EarPulse A1 design rationale

[Overview](../README.md) · [Sheets and assembly](Assembly.md) · [Test evidence](Validation.md) · [Primary references](Sources.md)

The experiment asks how small a fractional change in transmitted light can survive an optical front end, event encoding and a battery-free radio link. These are three separately testable questions. A successful result from one stage does not establish the next.

## What goes on the clip

A single-channel integrate-and-fire pixel principally encodes total incident light. A small periodic modulation rides on a much larger mean. At 0.1% modulation there is one part of desired variation for every 1,000 parts of DC. A low baseline event rate can make tiny timing changes difficult to resolve. A1 moves the DC measurement and AC gain ahead of event generation.

Two identical [Eye circuits](sheets/Eye.svg) sit in a transmission fixture. One measures light after an inert coupon. A second, attenuated, looks directly at the same ambient light beside the sample. Local edge baffling limits bypass light. Both photodiodes face +Z. The reference is offset so that the sample cannot cover it. No on-board LED consumes harvested power. The cost of that choice is complete loss of measurement in darkness.

```text
                 External light
                      |
             +--------+----------+
             |                   |
          sample              ND filter
             |                   |
          Eye T               Eye A
       LIGHT   PPG         LIGHT   PPG
          |     |             |     |
         AIN4  AIN5          AIN6  AIN7
             +---------+---------+
                       |
                nRF52832 at 32 Hz
             spike encoding and LIF
                       |
               one 13-byte report
          +------------+-------------+
     NFC-V mailbox           BLE advertisements
      reader field           PV and supercapacitors
```

### Operating point

Use photocurrent at the photodiode as the design input. At 8.47 nA average and 0.1% **peak** fractional change the signal peak is 8.47 pA. The illustrative current comes from a previous SFH 2704 spectral model in the parent workspace, `05_simulation/ambient_ppg/ear.csv`. In that example, 500 lx white LED illumination at an assumed 1% effective transfer gives 8.47 nA. Another example with sunlight at 5,000 lx and the same assumed transfer gives 193 nA, far beyond the circuit's headroom. Neither example measures an ear. Angle, spectrum, cover, gap, pigmentation, hair, dirt and bypass light can all change the result.

For comparable tissue and reference currents the first approximation to the reference optical density is −log10(effective transfer). This is OD 2 for 1%. If the tissue channel would produce 193 nA, attenuating both paths by another factor of 22.8 would need roughly OD 1.36 additional attenuation on each path. In practice measure both currents, use appropriate filters over the sensor's spectral range and reject clipped inputs. Use the [SFH 2704 datasheet](https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf) for the actual chip area, spectral sensitivity and polarity.

### One head, 2.2 V rail

| Stage | Components | Approximate relation |
|---|---|---|
| Bias | R1 1.5 MΩ, R2 1 MΩ, C1 1 µF | REF ≈ 0.4 VDD. Source resistance 600 kΩ. |
| TIA | D1 cathode at SUM, anode at REF. U1A, R3 47 MΩ and C2 680 pF | LIGHT ≈ REF + 47 MΩ × Iphoto. Pole 4.98 Hz. R7 4.7 kΩ isolates the cable. |
| DC removal | C3 and C4 parallel 100 nF C0G each. R4 2.2 MΩ, R8 4.7 MΩ to REF | High-pass time constant ≈ 0.300 s. Corner 0.531 Hz. |
| AC gain | U1B, R5 100 MΩ, C5 330 pF | Midband inverting gain 45.45, pole 4.82 Hz. |
| Output | R6 330 kΩ, C6 100 nF C0G to REF | Another pole at 4.82 Hz. PPG rises with increasing absorption. |

Including the current returned to the unbuffered REF node, the analytical gain at 1.2 Hz is 1.959 GΩ. Holding REF fixed would give 1.789 GΩ. The [TI OPA2379 model](https://www.ti.com/lit/zip/sbom496) gives 1.956 GΩ. The 12-bit, 2.4 V ADC scale is 0.586 mV per count. The predicted 16.6 mV peak occupies 28 counts. The nominal current produces a DC rise of 398 mV, leaving room for brighter light. The 0.1% signal before AC gain is only 398 µV peak, below one ADC count at that scale.

R8 provides a defined path for the coupling capacitance while U1B is saturated. Without it, a change from darkness to the nominal light level takes 9.11 s to return within 3 mV in the macromodel. R8 reduces this to 4.28 s while reducing 1.2 Hz gain by 4.3%. A resistor from INV to REF also improved recovery but raised the noise gain at DC and amplified input offset. The chosen HP-to-REF resistor preserves unity DC noise gain for an ideal capacitor. The reference is filtered and unbuffered. C6 returns AC current to it, so REF and LIGHT have ripple. A 1 GΩ contamination path to a rail already alters the transfer function. Control humidity, motion of high-value components, cable pickup and board cleanliness.

## What the SNN does

The [detector](../firmware/snn.c) is a hand-set, causal, signed spiking network on a conventional MCU. It contains an ON/OFF encoder pair per PPG channel and a leaky integrate-and-fire output. It has no training phase. The ADC and digital clock run periodically, so total energy includes sampling and processing even when no spike fires.

1. A 1/24 exponential mean tracks each PPG baseline and a 1/48 mean tracks each LIGHT input. A bounded ratio of the estimated tissue/reference photocurrents provides the inhibitory weight. Reject either channel that is too dark, too bright or mismatched.
2. For each signed residual, leak the encoder membrane by 1/8, add at most ±192 counts, emit a signed spike count by truncating membrane/4 and subtract the charge represented by those spikes. The sign identifies the ON or OFF population.
3. The output retains 3/4 of its previous voltage and adds 256 times the tissue spike count minus the weighted reference count. The threshold scales with a smoothed drive envelope. A negative excursion must rearm the neuron. It can fire again after 11 ticks, about 344 ms.
4. Blank the first 6 s. Clipping, poor light or strong interference clears interval history and forces a 2 s hold after recovery. Timing faults restart the state. Compute an interval estimate only when at least three intervals are consistent to within 20% of the median, using at most five. Additional amplitude, quality, recency and 40 to 165 bpm limits apply.
5. The network only observes the two optical paths. A moving sample can generate the same waveform as a pulse. A high score reflects regularity and amplitude, not proof of origin.

The first useful number generally needs several beats after settling. The time to the first RF packet is a different measurement. The firmware still reports warm-up and poor-quality states when powered.

## Two sources for one controller

[Link](sheets/Link.svg) uses a TLV3012B comparator with its 1.242 V reference and positive feedback to enable the TPS7A02 2.2 V regulator. This separates energy collection from startup. R8 is 1.62 MΩ and R9 10 MΩ **on Link**. R7 sets the build. With small output error and comparator hysteresis H, let G = 1/R7 + 1/R8 + 1/R9. The rising threshold is about (Vref + H/2) × G × R7. Falling is (Vref − H/2) × G / (1/R7 + 1/R9). The [corner sweep](../simulation/power.py) includes divider tolerance, reference variation, offset and hysteresis. It omits board leakage, pulse response and comparator output accuracy.

**NFC-V.** [Loop](sheets/Loop.svg) is a separate square 9-turn PCB winding. Link uses an [ST25DV04KC](https://www.st.com/resource/en/datasheet/st25dv04kc.pdf) for ISO 15693 near-field load modulation, a form of passive RFID. A close reader must keep its 13.56 MHz field active. The MCU writes volatile mailbox records over I²C. No continuous EEPROM log is needed. The V_EH output feeds R6 and a series Schottky into the VIN reservoir. R6 limits inrush seen by the tag. D1 impedes reverse flow. The nominal gate is 2.915/2.444 V. The rectified source depends on antenna, load, reader and alignment. ST's [harvesting note](https://www.st.com/resource/en/application_note/an4913-energy-harvesting-delivery-impact-on-st25dvi2c-series-behaviour-during-rf-communication-stmicroelectronics.pdf) discusses the tradeoff with communication. This scheme needs a reader session and has no UHF or pasture-range telemetry.

**Solar.** [Sun](sheets/Sun.svg) uses a [BQ25504](https://www.ti.com/lit/ds/symlink/bq25504.pdf) with 22 µH and a sampled fraction 8.06/(8.06+2) ≈ 80.1% of panel open-circuit voltage. The UV setting is 1.25 × (1+4.99/4.87) ≈ 2.53 V. OV is 1.25 × 1.5 × (1+5.11/4.75) ≈ 3.89 V. Two [GA109F](https://www.cap-xx.com/products/ga109f) devices in series provide nominally 85 mF. Each has its own 200 kΩ balancing resistor. The Link threshold pair is 3.469/2.764 V. Solar input feeds the regulated system only after enough charge accumulates. This build uses the radio actively, so data can be received away from the charger. Range, charging and reliability remain open measurements.

The [power plan](../validation/power/budget.csv) includes analog heads, processor wake time, RTC sleep, radio or mailbox, regulator, comparator, bleeders and leakage. The PV path requires roughly **0.34 mW** of panel input at 3.6 V storage with the nominal assumptions. A tiny panel's rated sunlight power does not guarantee the same result at indoor illumination. Optimize wake time, transmitter cadence and source impedance only after tracing actual current.
