# Is 1% effective earlobe transfer plausible indoors?

**Use 1% as a test point.** The evidence supports testing the idea. It does not establish a typical earlobe value. The target means that the lobe passes enough light to produce 1% of the bare photodiode's background-subtracted photocurrent at the same position and orientation. The pulse amplitude is an independent variable.

## Which data are available?

- [Marchesini et al., SPIE, 1993](https://doi.org/10.1117/12.148350) describe measurements on thin tissues including the earlobe at 633 and 800 nm. I could verify the abstract only, which gives no absolute transmission values.
- [Mamilov et al., IEEE ELNANO, 2020, Figs. 1–3](https://doi.org/10.1109/ELNANO50318.2020.9088873) report active 660 and 940 nm transmission through the lobe. I could not establish the required no-tissue reference for an absolute percentage.
- [Kim et al., Biosensors, 2025, §2 and Fig. 2](https://www.mdpi.com/2079-6374/15/7/406) measured earlobe thickness of 2.7–4.8 mm in 16 participants. The spectrum for a 4.8 mm lobe gives approximately 28–29 cm⁻¹ extinction near 940 nm. Their compensation factor, instrument geometry and wavelengths preclude reading this as a white LED transfer.
- [Merrick and Hayes, HP Journal, October 1976, pp. 4–7](https://vtda.org/pubs/HP_Journal/HP_Journal_1976-10.pdf#page=6) show normalized human ear transmission. **This probe used the antihelix**, with tissue warmed to 41 °C, a fixed gap and optical diffusers. I used the two solid curves in Fig. 4 as examples, not percentiles. At 650, 700 and 800 nm, the approximate readings are 6%, 9.5%, 13% for B and 27%, 30.5%, 28.5% for A. Geometry and anatomy can shift the ratios in either direction.

## Spectral calculation

Use [CIE LED-B1 through B5](https://cie.co.at/datatable/relative-spectral-power-distributions-illuminants-representing-typical-led-lamps) at 5 nm spacing and the existing [SFH 2704](https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf#page=5) approximate spectral responsivity. Weight the spectrum by responsivity before integrating. Divide the current through the proxy tissue at 650–780 nm by the full bare current at 380–780 nm. Ignore transmitted power below 650 nm because the paper gives no data there. This limits the analysis to one spectral contribution. It does not establish a lower bound for a real lobe. No 940 nm illumination is assumed.

| CIE source | Bare current from 650–780 nm | Contribution with HP optics, B to A | At one-quarter relative collection, B to A |
|---|---:|---:|---:|
| B1 | 22.4% | 1.86–6.48% | 0.46–1.62% |
| B2 | 21.2% | 1.77–6.12% | 0.44–1.53% |
| B3 | 15.1% | 1.24–4.36% | 0.31–1.09% |
| B4 | 13.1% | 1.10–3.80% | 0.27–0.95% |
| B5 | 10.3% | 0.85–2.96% | 0.21–0.74% |

One-quarter relative collection is an illustrative penalty on the *ratio* from HP. It is not a measured efficiency or an additional correction to the previous ear simulation. At B3, the required 650–780 nm weighted transmission is 1% / 0.151 ≈ 6.6% if that band is the only contributor. To reach 1% on that band alone requires preserving 81% of B's ratio or 23% of A's. At 500 lux **on the outside of the ear**, the target is about 8.47 nA. At 100 lux the same 1% delivers 1.69 nA. The illumination facing a vertical ear may differ strongly from a desk reading.

## Detector choice

| SMD photodiode | Active area | Zero-bias capacitance | Transfer for 8.47 nA at 500 lx B3 by area alone |
|---|---:|---:|---:|
| [SFH 2704](https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf) | 1.51 mm² | 13.4 pF | 1.00% |
| [SFH 2705](https://look.ams-osram.com/m/ef48deefe1e90e3/original/SFH-2705.pdf) | 3.40 mm² | 22.8 pF | 0.44% |
| [VEMD8082](https://www.vishay.com/docs/80381/vemd8082.pdf) | 6.00 mm² | 46 pF | 0.25% |

This comparison assumes the same current per area, a fully illuminated aperture and an unchanged background. The SFH 2705 specifies 1.40 µA vs 0.51 µA for the SFH 2704 at 535 nm, 0.1 mW/cm² and 10 mV reverse bias. At the time of review [OSRAM lists it as pre-production](https://ams-osram.com/products/photodetectors/photodiodes/osram-chip-led-sfh-2705/). The Vishay photoresponse values use 5 V reverse bias. Characterize the intended charging polarity and leakage near 0–35 mV. A larger diode can collect extra ambient leakage and change the covered rate. It does not guarantee greater pulse contrast. Both require new footprints.

## How to test a particular clip

Use an isolated setup, one unmodified 100 nF pixel and a fixed light field. Hold the exterior opening, diode position, orientation, 1.0 V supply and forced 35 mV reference fixed. Measure the opaque, open and lobe states. Baffle the diode. With the lobe in place, covering just the entrance should return the reading close to opaque. Otherwise check for stray light. If the open measurement saturates, use a calibrated neutral-density attenuator and scale the dark-subtracted reference by its measured attenuation.

For f in spikes/s estimate D(f) = f / (1 − 0.001872 f). Estimate transfer from [D(lobe) − D(opaque)] / [D(open) − D(opaque)]. This assumes linear integration and constant effective dead time. Exclude stuck or reset-limited traces. The nominal 500 lux B3 calculation predicts 3.81, 168.3 and 6.19 spikes/s for opaque, open and 1% respectively. Use the ratios from actual measurements. For a pulse claim, compare timing independently against a pulse reference and an ambient reference. The [previous model](ear.md) demonstrates how periodic shadows can fool a single channel.

## Reproduce

Run `python3 ear_led.py` with NumPy 2 from this directory to generate [ear_led.csv](ear_led.csv). Supply a downloaded CIE CSV as an optional argument to run offline. [Source code](ear_led.py). The calculated spectral table uses CIE 2018, DOI [10.25039/CIE.DS.vgssnyfg](https://doi.org/10.25039/CIE.DS.vgssnyfg), weighted and integrated as above, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
