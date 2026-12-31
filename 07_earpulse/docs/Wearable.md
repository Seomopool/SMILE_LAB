# From the bench to an ear-worn device

[Architecture](Design.md) · [Mechanical assemblies](../mechanical/assemblies/) · [First experiments](Bench.md)

A1 answers the electrical question first. A final product should minimize what the ear carries and test the optical site independently of the radio. A 5 mm hard gap is a property of this fixture. It is not a suggested anatomical fit.

## Mechanical scale

| Configuration | XY envelope | Solid plastic | Plastic and bare-board mass scenario |
|---|---|---:|---:|
| Clip at a 5 mm gap | 41.2 × 28 mm | 4.96 cm³ | 6.71 g |
| Reader-powered tag | 50.1 × 98.3 mm | 9.15 cm³ | 14.13 g |
| Solar-powered tag | 67.8 × 91.0 mm | 13.27 cm³ | 18.87 g |

[Mass calculation](../mechanical/mass.py) multiplies the [solid volumes](../validation/mechanical/print.csv) by an assumed 1.20 g/cm³ and the board rectangular envelopes by 1.85 g/cm³. The [results](../validation/mechanical/mass.csv) omit components, cells, panel, adhesive, fasteners, solder and wires. Actual materials, voids and tolerances will change the outcome. Weigh a finished prototype. The numbers provide a scale estimate only.

For a future earlobe device, keep the sensitive current input next to the photodiode. Moving a bare picoampere node over a moving wire risks picking up a signal larger than the pulse. Move the controller, power source and load-bearing structure away first. Consider a thinner rigid-flex optical pair after measuring board leakage and the aperture area required. A reflective ring would require a different optical path and its own illumination budget.

## What the livestock example establishes

A [dairy-cow ear-tag study](https://www.mdpi.com/2411-5134/11/4/67) described an active, reflective MAX30105 sensor facing the inner ear. That prototype used an LED, separate power and local storage. Its 11-cow field investigation did not compare the rate simultaneously against veterinary ECG. It supports the idea of an ear-mounted form factor, while leaving the optical amplitude of a passive transmission path unknown. See also the [review of continuous livestock heart-rate monitoring](https://pubmed.ncbi.nlm.nih.gov/32316511/).

The **solar build** is the more useful starting point for a tag away from a reader. It still needs a nearby BLE gateway, sufficient light for the panel and sensor, and a solution to false pulses during movement. A near-field tag only reads during close inspection. Neither option establishes herd-scale coverage or data collection through a dark night.

## Decision tests with a bench surrogate

1. **Light.** Use interchangeable scattering coupons and neutral-density films. Sweep the detector DC point from 1 to 35 nA. Change spectrum, angle and bypass light separately. If the usable region disappears under representative illumination, revisit the optics before spending time on the SNN. A modulated, controlled emitter would be a new design with a new energy budget.
2. **Movement.** Drive the coupon with known motion and no imposed pulse. Log false reports under flex, partial shading and periodic displacement, then repeat with both motion and a known optical tone. Test different phase delays between the two optical paths. An independent accelerometer or second spatial tissue channel is a candidate for a later revision. Neither is fitted here.
3. **Energy.** Repeat cold starts under measured panel I-V curves or reader alignment. Record the fraction of time with a valid report and the energy used per correct estimate. Measure both cell voltages and use independent protection before considering unattended tests.
4. **Reliability.** Recheck leakage after humidity exposure, flex-cycle the lead supports, inspect the window for debris and retune with the intended enclosure. Use an inert mechanical surrogate for fit, pull and release tests. Document pressure distribution, release behavior, wet mass, cleanability, strain and sharp edges.
5. **Evidence before deployment.** Live studies require qualified ethical and veterinary or human-subject review, a suitable independent reference and a validated attachment. Evaluate motion-specific false reports, missed intervals, subgroup performance, availability and energy together. A public human monitor trace cannot supply these results for a cow.
