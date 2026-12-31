# Design references and attribution

[Overview](../README.md) · [Validation](Validation.md) · [Rebuild](Rebuild.md)

Use the linked manufacturer drawings to verify the land patterns against the actual parts before releasing artwork. Device specifications, project assumptions and simulated results are separate kinds of evidence. None of these publications validates the assembled tag.

## Optics and analog chain

- The [ams OSRAM SFH 2704 data sheet](https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf) gives the detector area, capacitance, spectral response, recommended pattern and package marking. The model assumes a 13.4 pF junction, 1 GΩ shunt and another 10 pF stray capacitance. The high-resistance shunt is a modeling choice.
- [TI OPA2379](https://www.ti.com/lit/ds/symlink/opa2379.pdf) and the [SBOM496 model archive](https://www.ti.com/lit/zip/sbom496) inform the DCN8 front end and SPICE tests. The library is obtained from TI separately.
- The [100 MΩ Stackpole HVCB0805 example](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/HVCB0805FTD100M/6269114) and a [100 nF Murata C0G example](https://search.murata.co.jp/Ceramy/image/img/A01X/GRM31C5C1H104JA01_QMC-GR1-0035.pdf) are sourcing leads. Verify the exact tolerance, noise, size and operating conditions. The BOM specifies electrical requirements where a particular part is optional.
- The 8.47 nA design point is an illustrative photocurrent scenario from the project's earlier ambient-light modeling. A1 takes the current as an input rather than claiming a universal conversion from lux. The [UW PPG Earring paper](https://ubicomplab.cs.washington.edu/pdfs/ppg_earring.pdf) provides ear-worn sensing context with different optics.

## Power, antenna and wireless

- [Raytac module drawings, revision P](https://www.raytac.com/upload/download_files/38a8a4a0aff945d8484507d60058109b.pdf) cover module variant, pads, antenna clearances, clocks and connections. [Abracon ABS07](https://abracon.com/Resonators/ABS07.pdf) covers the optional-load crystal family. The fitted crystal is the 7 pF version.
- [Nordic SAADC](https://docs.nordicsemi.com/r/bundle/ps_nrf52832/page/saadc.html) and [RADIO](https://docs.nordicsemi.com/r/bundle/ps_nrf52832/page/radio.html) specify the sample and radio peripherals. The [nrfx 3.9.0 source](https://github.com/NordicSemiconductor/nrfx/tree/v3.9.0) supplies the MDK startup, part definitions and a calibration reference. See [notices](../firmware/NOTICE.md).
- [ST25DV04KC data sheet](https://www.st.com/resource/en/datasheet/st25dv04kc.pdf), [ST energy harvesting application note AN4913](https://www.st.com/resource/en/application_note/an4913-energy-harvesting-delivery-impact-on-st25dvi2c-series-behaviour-during-rf-communication-stmicroelectronics.pdf), [ES0617 device limitations](https://www.st.com/resource/en/errata_sheet/es0617-st25dv04kc-st25dv16kc-and-st25dv64kc-device-limitations-stmicroelectronics.pdf) and [Android NfcV](https://developer.android.com/reference/android/nfc/tech/NfcV) inform the near-field interface. See [ST BAT54](https://www.st.com/resource/en/datasheet/bat54.pdf) for the diode. Verify BAT54ZFILM and its exact footprint.
- The [Mohan et al. planar spiral expressions](https://web.stanford.edu/~boyd/papers/pdf/inductance_expressions.pdf) are used as a first-order approximation in [coil.py](../simulation/coil.py). The separate numerical estimate uses trace geometry. Neither includes the complete RF environment.
- [TLV3012B](https://www.ti.com/lit/ds/symlink/tlv3012b.pdf), [TPS7A02](https://www.ti.com/lit/ds/symlink/tps7a02.pdf) and [TDK C3216X5R1A107M160AC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X5R1A107M160AC) inform the power gate and reservoir. The working capacitance must be verified under DC bias.
- [BQ25504](https://www.ti.com/lit/ds/symlink/bq25504.pdf), [Coilcraft XFL3012-223](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xfl/xfl3012/xfl3012-223/), [AnySolar KXOB25-05X3F-TB](https://www.digikey.com/en/products/detail/anysolar-ltd/KXOB25-05X3F-TB/9990459), [CAP-XX GA109F](https://www.cap-xx.com/products/ga109f) and the [GA109 and GA209 data sheet](https://www.cap-xx.com/wp-content/uploads/datasheets/CAP-XX-GA109-GA209-Datasheet.pdf) inform the charging, storage and mechanical choices. Assumed converter efficiency and usable light levels need measurements.

## Waveform data

The replay metrics contain information from the [BIDMC PPG and Respiration Dataset v1.0.0](https://physionet.org/content/bidmc/1.0.0/) by Marco Pimentel, Alistair Johnson, Peter Charlton and David Clifton. The data are available under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). The project includes aggregate results and per-record statistics. The example binary captures are synthesized using electrical simulations. No patient waveforms are included.

- Pimentel MAF et al. [Toward a Robust Estimation of Respiratory Rate From Pulse Oximeters](https://doi.org/10.1109/TBME.2016.2613124). IEEE Transactions on Biomedical Engineering 64(8), 1914-1923.
- Pollard T et al. [PhysioNet as a global platform for biomedical research](https://doi.org/10.1038/s44360-026-00096-z). Nature Health, 2026.

For replay, the project uses PLETH as input and ECG-derived monitor HR as the target. The measured waveform amplitude has been replaced with a hypothetical optical modulation. Per-second estimates are correlated. These results should never be interpreted as validated accuracy of an ear sensor or as veterinary evidence.
