# V1 lensless fan

Print fit.stl first, then V1_fan.stl. Both are in mm, flat PCB face down. Use opaque matte black PLA, 0.4 mm nozzle, 0.16 mm layers including first layer, variable line width, 3 perimeters and solid infill. Disable supports and raft. Inspect the first layer for inward squish and check slicer preview for continuous narrow dividers. Remove strings inside all channels.

With power off, gently lower the 42.164 × 42.164 × 0.8 mm coupon over all packages. It should sit flat on the PCB without force. Check the packages are below its top with a straightedge. If tight, measure printed holes and adjust pocket in build.py, then run python3 build.py. Keep at least 0.6 mm between pockets. Recheck after printing the full plate.

Face the photodiodes with J1 down. Align the flange flush with the top and both side edges. The short uncovered strip goes at J1. Check for solder protrusions and rocking. Check all four screws slide through freely before fastening. Use four M2 pan-head screws and nuts, preferably nylon, with heads on the printed side. Check backside component clearance first. Choose length for 1.2 mm flange plus measured PCB thickness, washers, nut and one or two threads. Tighten lightly in diagonal order. Stop if the plate rocks, bows or presses on a detector. Use the thin coupon for alignment only. Compare bare and masked counts with unchanged lighting and thresholds. Sweep a small bright source across the field and check that peak response moves between columns. A centered source is between four axes. Expect much lower rates with the mask.

## Geometry and limits

EasyEDA nanoeye_single_neuron export, PCB 84563e7bf5f76a81. Outline 1660 × 1970 mil (42.164 × 50.038 mm). PD1–16 are the only top-side component origins. Center (0, −630) mil is 830 mil from top and sides. Pitch 130 mil, outer center span 9.906 mm. J1 center is 25.146 mm below array center, 4.064 mm beyond flange. Verify actual connector clearance.

[SFH 2704](https://ams-osram.com/products/photodetectors/photodiodes/osram-chip-led-sfh-2704) nominal body 2 × 1.8 × 0.6 mm. Square 2.6 mm recesses allow solder and placement variation. The 0.8 mm seat plane approximates mounted detector height. Actual active plane and refraction are unmeasured.

[Pose study](../../05_simulation/pose/README.md) with n=4. Square 2.4 mm channels fan from 3.302 to 5.702 mm pitch over 8 mm. Outer axes reach ±24.2° per coordinate. Top is 23.2 mm square. Overall height 8.8 mm. Minimum nominal web 0.702 mm. The script checks paired directed edges and positive volume. Physical fit, opacity and optical performance require bench tests.

MH1–MH4 are 86.61 mil (2.20 mm) PCB holes at ±708.66 mil on the upper row and ±708.70 mil on the lower row relative to the optical center in X, with Y offsets +708.66 and −708.70 mil respectively. Both prints use Ø2.50 mm clearance holes centered at (±18, ±18) mm. Nominal center error below 0.002 mm.
