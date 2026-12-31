# NanoEye and EarPulse | What others have built

**The closest system is SMILE Lab’s Mosaic.** It already demonstrated battery-free action recognition with very few pixels. NanoEye has a narrower question worth testing. Can one fixed, lensless 4×4 head distinguish standing, sitting and an empty room from the timing of optical pulses, even when shadows cross the room? The existing hardware can test much of that question.

This review draws on 13 earlier SMILE_LAB chats, the linked V1 schematic discussion, the files below, and published work. I also checked the 2023 Mosaic PDF in the local Git snapshot of `origin/main` at `84ca1c7` under `paper/`. The search covered passive visible-light sensing, compound eyes, integrate-and-fire imagers, battery-free cameras, glasses and ambient-light PPG. It is a targeted literature review. It cannot establish priority or patent novelty.

## The comparison to make with Mosaic

[Shim et al., IPSN 2023](https://doi.org/10.1145/3583120.3586968) and the [SMILE Lab project page](https://smile.kaist.ac.kr/research/battery-free-ai-of-things) describe a working RFID vision system. The original paper’s §§3–4, 6 and Fig. 13 give the following context.

| Item | Mosaic experiment | Closest NanoEye evidence |
|---|---|---|
| Optics and sampling | MAX25405, 6×10 near-infrared samples per tag. Ten frames over 5 s at 2 fps. | 16 independent V1 pulse outputs. A [fixed fan of opaque channels](04_nanoeye/lensless/README.md) is designed for the board. Angular response still needs measurement. |
| Task | Ten actions, seven volunteers, eight orientations, 17,280 five-second clips, three-fold cross-validation. | V2 uses four proxy poses derived from 308 COCO silhouettes. Nine simulated views per silhouette, grouped by source image. A different study uses synthetic motion. |
| Accuracy | Single tag at location A **93.19%**, at B **86.04%** with occlusions. Three tags with voting across the two locations **98.16%**. | No measured pose accuracy found. V2 H predicts **72.08%** at 100 ms in its nominal simulation. The scores answer different questions. |
| Power and light | Original paper reports **1.81 mW** per tag at 2 fps, four solar cells and RFID communication. The reader is externally powered and recognition runs off-tag. Operation at 50 lux was demonstrated. Zero visible lux still calls for IR illumination. | V1 measured **7.42 µW** on the board supply at 1 V in one lit sweep. The reader and reference instrument are excluded. Scene lux and masked accuracy were not established. |

The [journal follow-up](https://doi.org/10.1145/3715697) reports streaming down to **30 lux** in its abstract. Keep that figure separate from the conference paper’s 50 lux. Neither figure establishes classification performance at that light level for a different spectrum or sensor. The paper describes three-fold validation without establishing a person-disjoint split in the evaluation passage. For NanoEye, keep people and recording sessions disjoint and report single-head results first.

## Which parts already have precedents?

| Closest work | What was demonstrated | What to borrow or test |
|---|---|---|
| [Lichtensteiger & Eggenberger, Eurobot 1999](https://www.cs.cmu.edu/~motionplanning/papers/sbp_papers/integrated2/lichtensteiger_compound_eye.pdf) | A robot used 16 individually aimed, opaque tubes with light sensors and about 2° acceptance to judge obstacle distance by motion parallax. The array sampled one dimension. | This is the closest mechanical precedent. Check the 2D printed fan’s angular width and overlap. A tube per detector is an established idea. |
| [Culurciello, Etienne-Cummings & Boahen, JSSC 2003](https://web.stanford.edu/group/brainsinsilicon/documents/03_journ_JSSC_Biomorph.pdf) | An 80×60 CMOS imager encoded intensity in inter-spike intervals. It drew 3.4 mW at 200,000 events/s under uniform indoor illumination. | Search for *integrate-and-fire imager* or *spike camera*. A steady bright scene drives repeated pulses in NanoEye. An ordinary contrast-event camera mainly signals changes. |
| [Fast luminance measurement for asynchronous pixels](https://doi.org/10.1049/el.2017.3834) and [SpikeCV](https://github.com/spikecv/spikecv) | The former experimentally addressed slow updates in dim pixels. The latter provides open spike-stream loaders, simulators, reconstruction and tracking algorithms. | Start with counts, inverse intervals and a fallback for windows with fewer than two edges. Measure reset dead time before converting frequency to intensity. SpikeCV needs an adapter for the GIGA data. |
| [StarLight, MobiSys 2016](https://www.cse.msu.edu/~litianx2/paper/sys116-liA.pdf) | Twenty distributed photodiodes and 20 customized ceiling LED panels reconstructed five joint angles at 40 fps with 13.6° mean error. | Twenty diodes can recover detailed pose when many light paths are identified separately. That geometry carries more information than one compact head. |
| [Watchers on the Wall](https://www.natfaulk.com/static/pdf/WatchersOnTheWall.pdf) | Wall-mounted light sensors and unmodified lighting produced 7 cm median localization error on a 2 × 3.6 m testbed and 12 cm median tracking error. | Compare against a simple nearest-neighbor classifier trained on room-specific light patterns. Test a second room separately. |
| [Passive Visible Light Detection of Humans](https://www.mdpi.com/1424-8220/20/7/1902) | The team detected all 19 corridor pass-bys in its small experiment and examined clothing, direction and layout effects. | Passage detection is a useful lower-complexity task. Include empty-room time to measure false alarms. |
| [LPSNet, CVPR 2024](https://cic.tju.edu.cn/faculty/likun/projects/LPSNet/index.html) | An encoded optical mask, an image sensor and a learned decoder estimated 3D body pose and shape. The project links code and data. | Lensless pose estimation has precedent. A coded image and 16 angular samples have very different information content. Low resolution alone also cannot prove anonymity. |

## What the power numbers include

| Work | Reported result | Boundary |
|---|---|---|
| [Michigan millimeter-scale imager](https://web.eecs.umich.edu/~prabal/pubs/papers/kim14motion.pdf) | 304 nW with 5×5 motion detection | Standby with motion detection enabled. The separate 160×160 imaging mode costs more. |
| [CEA-Leti wake-up imager](https://www.cea.fr/cea-tech/leti/Documents/Rapport%20scientifique/RS_D%C3%A9partements/Rapport-CEA-Leti-OPTICS%20and-PHOTONICS-2020.pdf#page=27) | 3.0–5.7 µW at 5 fps, QQVGA | Custom CMOS with on-chip processing. Useful benchmark for the sensor, with no wearable radio budget. |
| [Varshney et al., Battery-free Visible Light Sensing](https://mottola.neslab.it/wp-content/uploads/2023/06/varshney17battery.pdf) | 0.5 µW sensing, 20 µW peak with backscatter | A solar-cell shadow detector communicating events. This is a useful simpler alternative for presence sensing. |
| [Li et al., UIST 2018](https://www.cs.columbia.edu/~xia/publication/uist18-selfpower/uist18-selfpower.pdf) | Glasses recognized five nearby finger gestures at 34.6 µW with 99.7% precision and 98.3% recall | Photovoltaic sensing and MCU recognition. Adaptive thresholds and spatial locality helped reject global light changes. A shadow moving across only part of the array remains a harder test. |
| [Battery-Free Eye Tracker on Glasses](https://www.cs.columbia.edu/~xia/publication/mobicom18-eye/mobicom18-eye.pdf) | 395 µW mean, 0.8 mm mean pupil-position error | Active near-IR illumination directed at the eye. Useful for packaging and adaptive sampling. |
| [WISPCam](https://sensorfiles.cs.washington.edu/pubs/rfid/naderiparizi2016batteryfree.pdf) and [UW video backscatter](https://www.usenix.org/conference/nsdi18/presentation/naderiparizi) | RF-powered camera prototype and, separately, a 720p 10 fps analog backscatter prototype | UW’s 321 µW at 720p 60 fps was an ASIC simulation. The discrete prototype demonstrated a different operating point. |

For a practical open hardware comparison, [digiOBSCURA](https://github.com/lachlanchen/CustomSensor) publishes a 32×32 phototransistor PCB, SAMD21 controller, firmware and enclosure. Its scanned matrix is useful for studying wiring and assembly. It offers no evidence that the same density meets NanoEye’s 30 µW goal.

Two other papers in the cached project folder suggest **how to process the signals**. [Resistive crossbar spiking computation](https://scholars.duke.edu/publication/1169354) addresses analog weighting and neuron outputs. [Nanowatt acoustic inference](https://ieeexplore.ieee.org/document/9429864/) demonstrated 50 nW nonlinear feature extraction in a custom audio chip. The transferable idea is to classify using repeatable sensor nonlinearities directly. Neither study measures a discrete visual front end.

## What the saved NanoEye data change

**V1 has a real electrical result.** In the [paired sweep](04_nanoeye/analysis/vcc_20261229.md) at 35 mV threshold, increasing VCC from 1.0 to 1.5 V raised lit power from 7.42 to 85.11 µW while average rate moved only from 134.17 to 135.38 Hz/pixel. The cause has yet to be isolated. Verify capture reliability and reset timing at the lower voltage.

**V2 gives a useful controlled comparison.** All rows below are simulations from [pose.csv](06_nanoeye_v2/study/data/pose.csv). The four classes were standing, arms out, arms up and seated. Timing uses a count fallback if a complete interval is unavailable. Power covers the modeled sensor. [Design key](06_nanoeye_v2/study/README.md) · [Decoder](06_nanoeye_v2/study/scripts/pose.py) · [Paired comparisons](06_nanoeye_v2/study/data/paired.csv)

| Design | Window | Counts | Timing | Mean power |
|---|---:|---:|---:|---:|
| A · 16 SFH 2704, mask A, 1 nF | 100 ms | 53.32% | 66.59% | 1.97 µW |
| B · same detector and capacitance, CIL081 lens | 100 ms | 58.41% | 66.23% | 2.03 µW |
| C · 24 SFH 2704, mask C, 1 nF | 100 ms | 54.51% | 68.29% | 2.80 µW |
| H · 16 SFH 2704, mask H, 470 pF | 100 ms | 60.39% | 72.08% | 2.03 µW |
| I · same optics as H, 2.2 nF | 500 ms | 63.02% | 73.16% | 1.77 µW |
| G · PIN-4X4D, CIL081 lens, 1 nF | 500 ms | 73.23% | 74.10% | 2.05 µW |

The paired A–B timing difference was **+0.36 percentage points** with a 95% bootstrap interval of **−1.50 to +2.27**. The simulation gives no clear winner for those optics. H gained **11.69 points** from timestamps at 100 ms. Extending H to 500 ms yielded 71.97%, essentially unchanged. These intervals describe variation among the selected silhouettes and omit hardware uncertainty.

**H and I answer different power questions.** I has lower modeled continuous sensor power. For one isolated observation, multiplying power by window length gives **0.203 µJ for H** versus **0.887 µJ for I**. The paired accuracy difference H minus I was −1.08 points (95% interval −2.27 to +0.11). Compare both capacitor values on the same optical head. Include wake-up, settling, capture and inference before projecting savings for a duty-cycled system.

**Shadows are the most useful failure to reproduce.** H fell from 72.08% to 42.17% under the [shadow stress test](06_nanoeye_v2/study/data/transfer.csv). The [model](06_nanoeye_v2/study/scripts/robust.py) darkens one side of a random line by 24% while keeping stale calibration. It does not simulate a whole moving video. [Augmented training](06_nanoeye_v2/study/data/augmentation.csv) reached 48.77% on this test. With a 0.60 class-probability threshold it still accepted **26.95% of empty shadow scenes** and only 1.48% of plain empty scenes. This is a fraction of simulated scenes, not alarms per hour.

**Glasses need a low-light timing check.** At 10 lux, 22 pF and 17.5 mV bias, the [4×4 screening model](05_simulation/glasses/lowlight.csv) gives 0.79 Hz at the corner for PD20HP1/M4 and 4.00 Hz for PD32HP1/M6. Even the latter averages only 0.40 events in 100 ms at that corner. A new two-edge interval every window is unlikely. Measure total capacitance, leakage, edge coverage and actual field of view before choosing density. [Model assumptions](05_simulation/glasses/README.md)

## EarPulse is a separate research question

The [ambient-light ring and bracelet](https://doi.org/10.1109/JSEN.2026.3671134) reported **262.5 µW** continuous readout in LED-free mode. The [UW PPG Earring](https://ubicomplab.cs.washington.edu/pdfs/ppg_earring.pdf) used active illumination and reported **2.2 mW** while sensing and transmitting. [Spiking-PhysFormer](https://arxiv.org/abs/2402.04798) processes facial video with a spiking model. These are different optical paths and computation costs.

[EarPulse A1](07_earpulse/README.md) uses two analog heads, sampled at 32 Hz, and a software spiking network. The [nominal VDD budget](07_earpulse/validation/power/budget.csv) is **121 µW** for solar/BLE and **294 µW** for NFC, both above the original 50 µW whole-device goal. The [43-record replay](07_earpulse/validation/signal/bidmc_summary.csv) gave 1.75 bpm mean absolute error **only during the 67.64% of evaluated seconds with an estimate**. These were rescaled recordings. In the [synthetic local-shadow control](07_earpulse/docs/Validation.md), every scored second had a false estimate. The next useful test is a pulse-free optical phantom with independent disturbances on each path. Keep this unbuilt bench design off people and animals.

## First experiment for NanoEye

1. **Characterize the existing board.** Use the [V1 fit coupon and screw-mounted fan](04_nanoeye/lensless/README.md). Record covered, bare and masked responses under the same source. Sweep a spot horizontally and vertically to measure peak angle, overlap and leakage. Log lux and lamp type. Verify timestamp resolution and lost pulses against a scope.
2. **Capture once, decode several ways.** Start with the installed 100 nF and 1 s decisions. Compare counts, timing with fallback, and a simple total-light baseline on identical traces. Include 100 ms and 500 ms windows. Report the fraction of channels with two edges. The [temporal simulation](05_simulation/pose/temporal/README.md) motivates testing 10 nF on one channel after that baseline.
3. **Separate pose from brightness.** Randomize empty, seated and standing trials. Include a chair alone, moving shadows without a person, changing room light, dark and light clothing and multiple distances. Hold out people and sessions. Score balanced accuracy, empty-room false alarms/hour, decision coverage, latency and sensor plus reader energy separately.
4. **Choose the next build from the failure.** Compare H and I if sparse edges dominate. Test local versus global changes if shadows dominate. Try a second viewpoint if occlusion dominates. For comparison with Mosaic, add a separate 5 s, multi-view action test with matched classes before making any accuracy or energy ranking.
