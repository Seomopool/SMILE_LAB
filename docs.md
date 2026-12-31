# Lab notes · December 30–31, 2026

Dates follow Korean local time. The new designs are still awaiting bench tests.

## December 30

- **Lensless pose sensing.** Compared 4×4 and 8×8 fan masks and tested how the observation window affects simulated pose recognition. The [pose study](05_simulation/pose/README.md) supports starting with standing versus sitting on the existing 4×4 board. Counting spikes over 100 ms gave little support for distinguishing several poses.
- **NanoEye V2.** Documented the [4×6 design brief](06_nanoeye_v2/BRIEF.md) and [optical alternatives](06_nanoeye_v2/alternatives.md). Kept the VEMD4010X01 and CIL081 as the compact baseline pending a focus check on an assembled head.
- **Literature.** Added [three papers](paper/) on low-resolution RFID vision, spiking circuits and low-power acoustic inference.

## December 31

- **NanoEye V1.** Prepared a [printable fan and fit coupon](04_nanoeye/lensless/README.md). The first experiment is to check the fit, then record empty-room, seated and standing trials with moving shadows. The [related-work review](RELATED_WORK.md) explains how this compares with Mosaic.
- **NanoEye V2.** Compared layouts, optics and integration capacitors in the [R12 review](06_nanoeye_v2/study/README.md). Option I pairs the S16 head with sixteen 2.2 nF channels. Option H keeps the same geometry with 470 pF for comparison. Also modeled [glasses-mounted sensing](05_simulation/glasses/README.md) under different lighting conditions.
- **Pulse sensing.** Modeled [ambient-light transmission](05_simulation/ambient_ppg/README.md), compared [ear illumination options](05_simulation/ambient_ppg/ear_led.md) and tested [spiking beat detection](05_simulation/ambient_ppg/snn_beats.md) on synthetic signals. The [receiver design](05_simulation/weak_ppg/README.md) targets a 0.1% change at 8.47 nA. The assumed 1% optical transfer still needs measurement.
- **EarPulse A1.** Prepared [CAD, electronics, firmware and bench procedures](07_earpulse/README.md) for an ear clip with a second optical channel to track changes in illumination. The two designs use NFC-V or solar-powered Bluetooth LE. Neither has been validated on a wearer.

## Earlier work included in this update

The [December 29 supply sweep](04_nanoeye/analysis/vcc_20261229.md), [GIGA acquisition changes](04_nanoeye/giga_nanoeye/WIRING.txt) and [experiment guide](04_nanoeye/output/pdf/NanoEye_16_experiments.pdf) are included for reference.
