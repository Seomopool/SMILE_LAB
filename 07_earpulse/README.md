# EarPulse A1

**An ear-clip experiment for weak transmitted-light photoplethysmography.** Two identical optical heads watch a transmission path and the nearby light source. A small, fixed-point spiking neural network (SNN) runs at 32 samples/s on an nRF52832. Choose either a battery-free NFC-V reader session or a solar-powered Bluetooth LE beacon.

[Open the offline workbench](EarPulse.html) · [Read the illustrated design review and schematics](output/pdf/EarPulse-A1.pdf) · [Run the bench procedure](docs/Bench.md)

| NFC-V load modulation | Solar and Bluetooth LE |
|:---:|:---:|
| <img src="docs/mechanical/tag-nfc.png" width="306" alt="Assembled clip, NFC coil and Link board"> | <img src="docs/mechanical/tag-pv.png" width="306" alt="Assembled clip, two electronics boards, storage and panel"> |
| [5 mm CAD assembly](mechanical/assemblies/Tag_NFC.step) · 50.1 × 98.3 × 19.5 mm | [5 mm CAD assembly](mechanical/assemblies/Tag_PV.step) · 67.8 × 91.0 × 19.5 mm |
| Reader stays close and on. One mailbox write opportunity per second. | Two series supercapacitors. Public advertisements about every 2 s. |
| [NFC assembly BOM](hardware/review/assembly/NFC/BOM.csv) | [Solar assembly BOM](hardware/review/assembly/PV/BOM.csv) |

These are **CAD renders of bench prototypes**. No boards have been fabricated, programmed or measured. Use an inert optical sample. Keep the hardware off people and animals. The jaws have a hard spacer, exposed electronics and no force control. The full assemblies are large even for an ear tag. Test the [separate clip](mechanical/assemblies/Clip_5mm.step) with its controller supported on a bench first. A finger ring, live livestock deployment, medical readings, SpO₂ and long-range UHF RFID are outside this revision.

See [ear-worn and livestock design considerations](docs/Wearable.md) for the size and partial mass estimates, the differences from an active bovine ear sensor, and tests for a future revision.

## Start with a known input

1. Open [EarPulse.html](EarPulse.html) in a normal browser from this unpacked folder. It runs locally without installation. The default 0.1% peak pulse at 8.47 nA produces 72 bpm in the built-in example.
2. Select **Shared shadow**. Toggle inhibition to see the effect of the reference. Then select **Local shadow only**. There is no pulse in this case, yet the network can lock to the moving shadow. This is the main experiment to reproduce before trusting the output.
3. In **Board map**, change the build and inspect Link R7. **Power & RF** lets you vary the panel assumptions, compare NFC field failures and calculate a starting trim. **Assembly** shows the two mockups and exploded head.
4. Before building either harvester, test two Eye boards and one Link on a current-limited supply with [the 30 s capture image](firmware/build/BUILD_CAPTURE.hex). The [bench guide](docs/Bench.md) covers optical setup, signal injection, the debugger and the Android reader.

## What the tests established

| Test | Result | Boundary |
|---|---|---|
| TI op-amp model in ngspice | 8.47 pA peak at 1.2 Hz produced 16.6 mV peak, about 28 ADC counts | Assumes 8.47 nA DC and 0.1% modulation. No measured transmission through an ear. |
| Programmed sine sweep | At that DC, 0.05% modulation was within 3 bpm for all 576 evaluated seconds. At 0.03% it reported once. | Four rates and synthetic noise. This is not a physical detection limit. |
| [BIDMC replay](https://physionet.org/content/bidmc/1.0.0/) | On 43 evaluation records the SNN reported in 13,609 of 20,120 seconds. Error averaged 1.75 bpm when reporting. 363 reports missed by over 10 bpm. | Public monitor waveforms rescaled to 0.1% for the model. There were no cattle or ear-clip recordings. |
| Boards and firmware | Four native KiCad designs passed ERC, DRC and parity checks. Four ARM images ran with simulated peripherals. | Electrical rule checks, CAD and emulation cannot establish hardware operation. |
| Energy | Solar model requires 0.338 mW panel input at 3.6 V storage and 75% efficiency. The modeled NFC source at 3.3 V and 0.5 mA sustained the nominal load. | High load, depleted storage, optical shading and weak reader fields can prevent operation. |

**Build only one source path per Link.** R5 and R6 are mutually exclusive. Use the variant-specific Link stencil and change R7 for solar. The [additional parts list](design/external.csv) includes the panel, capacitors, filter, wires, mechanical parts and instruments. The [assembly guide](docs/Assembly.md) explains the differences.

## Project map

| Area | Files |
|---|---|
| Design and calculations | [Circuit and SNN](docs/Design.md) · [Validation results](docs/Validation.md) · [Sources](docs/Sources.md) |
| KiCad 10 | [Eye](hardware/Eye/Eye.kicad_pro) · [Link](hardware/Link/Link.kicad_pro) · [Loop](hardware/Loop/Loop.kicad_pro) · [Sun](hardware/Sun/Sun.kicad_pro) |
| Assembly | [Gerbers, drill and placement review files](hardware/review/) · [Master BOM](design/bom.csv) · [Cable paths](design/harness.csv) |
| Fabrication planning | [STEP assemblies](mechanical/assemblies/) · [Printable parts](mechanical/print/) · [CAD and checks](mechanical/fixture.py) |
| Firmware and reader | [Firmware](firmware/) · [Packet format](docs/Firmware.md) · [Android project and test APK](reader/android/) |
| Evidence | [Simulations](simulation/) · [Reports](validation/) · [Tests](tests/) · [Reproduce and rebuild](docs/Rebuild.md) |

The hardware here is a new analog front end. It borrows the event-based idea from NanoEye and generates spikes digitally after sampling. It uses no light emitter on the wearable board. The first prototype is deliberately modular so the circuit, detector and two power sources can be evaluated separately.
