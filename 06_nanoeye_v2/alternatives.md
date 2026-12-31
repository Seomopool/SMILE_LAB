# 4 × 6 pre-layout comparison

Keep VEMD4010X01 and CIL081 as the compact baseline until bench results justify changing the layout. No substitution approved. Verify the actual light-sensitive plane and fully assembled focus travel.

## Alternative daughterboard

[SFH 2716 A01](https://datasheet.lcsc.com/datasheet/pdf/0185a50684e1030f59ddb36b9163a9c6.pdf) and [SFH 2700 A01](https://datasheet.lcsc.com/datasheet/pdf/52df259ac849390d0a3e46bec1704ca0.pdf) use drawing OHFP2578, 3.2 × 1.25 mm pad envelope. Compare pp. 3, 6 and 7. At proposed 3.4 × 1.5 mm pitch the center span is 10.2 × 7.5 mm. Including 0.59 mm square active areas gives a nominal 13.49 mm diagonal. Check placement tolerance and routing. Preserve uniform orientation and center the die array on the lens. Do not use the Vishay land pattern.

Compare a 1-inch format [16 mm F1.4 C-mount](https://www.welectron.com/mediafiles/datasheets/raspberrypi/Raspberry-Pi-HQ-Camera-16mm-Tele-Lens-Datasheet.pdf) for distant scenes and [8 mm F1.4 LM8HC](https://www.kowa-lenses.com/LM8HC-1-8mm-5MP-C-Mount-Lens/11054) for wider coverage. Support heavy optics separately. Confirm usable illumination at radius 6.75 mm and adjust for decenter. Confirm cost before switching.

## Bench screening

Use identical 18% matte target, measured illumination, white LED spectrum and optical setup on single-pixel coupons. Record dark and lit current at 0, 10, 20 and 30 mV in the integration polarity, open-circuit voltage, total capacitance including probes, reset voltage and firing latency. Include 10, 100, 300 and 500 lux. Repeat across devices, temperature and corner angle. Use the same total capacitance and measure actual 100 ms counts. A 100 pF node needs 30 pA net for one spike per 100 ms at 30 mV swing. Do not use 5 V dark current as zero-bias leakage. Check GIGA capture with all 24 outputs before committing.
