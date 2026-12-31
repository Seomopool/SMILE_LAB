# NanoEye V2 • R12 design review

Start with [the illustrated options](Decision_Guide.pdf), then open [the circuit atlas](Circuit_Atlas.pdf), [assembly drawings](Assembly_Drawings.pdf) and [calculation review](Engineering_Review.pdf). These are unbuilt engineering prototypes. No orders, factory release, firmware upload or lab operations were performed.

**First choice I** uses S16, cap_H and sixteen 2.2 nF lanes. H uses the same head, mask and layout with 470 pF for shorter windows. The [option BOMs](parts/) override the generic CORE24 population. For I and H omit all parts for lanes 17–24. A 16-channel head ties spare contacts to ground. Use the board names with the designators. R1 on TEST24 is separate from R1 on CORE24.

| Option | Detector PCB | Optical part | Integrator | First window |
|---|---|---|---|---|
| I | S16 SFH 2704 | cap_H | 2.2 nF | 500 ms |
| H | S16 | cap_H | 470 pF | 100 ms |
| A | S16 | cap_A | 1 nF | 100 ms |
| B | S16 | CIL081 | 1 nF | 100 ms |
| C | S24 SFH 2704 | cap_C | 1 nF | 100 ms |
| D | V24 VEMD4010X01 | CIL081 | 470 pF | 500 ms |
| E | P16 PIN-4X4D | cap_E | 1 nF | 500 ms |
| F | P16 | CIL060 | 1 nF | 500 ms |
| G | P16 | CIL081 | 1 nF | 500 ms |

## Files

- Open a copy of [the local EasyEDA Pro project](electronics/NE2_Review_r12.eprj2) or import the [combined archive](electronics/NE2_Review_r12.epro2) into a fresh project. The seven subfolders each contain a separate archive, design data, pad assignment and routes. The combined project was read in Pro 4.1.148. [Native and independent comparisons](checks/archives.csv) describe the archived design. Inspect the P16 open-pin warnings. The imported project is the reference. Preserve this copy before editing or rebuilding.
- [Stack models](mechanical/assemblies/) and [individual parts](mechanical/print/) use mm. Lens and holder solids represent fit envelopes. Obtain the measured lens drawing and actual thread engagement before selecting a shim. Optical die heights, alignment, focus and mask opacity need a dry fit.
- [Estimated costs](parts/option_costs.csv) separate reusable bench materials. Use Option_X.csv for assembly and Buy_X.csv for purchasing quantities. [Shortlist](parts/Buy_shortlist.csv) shares a reworkable core across I, H and A. Unpriced items including bare PCBs, assembly, shipping, taxes and the RFID subsystem are outside the estimates. Prices and stock are snapshots.
- [Bring-up gates](docs/Bench_Plan.md) start on one lane with TEST24. Check negative switch excursion, dark drift and reset before any detector. Reconcile SFH split paste against [stencil review](data/stencil_review.csv) before tooling. P16 contact geometry, substrate handling and shunt conflict are unresolved. Hold lens fit and V24 placement checks. [Acquisition](acquisition/README.md) and [channel map](data/end_to_end.csv) cover the external lab reader.
- 49 µW applies at harvested DC before conversion. The tag, processing and communication share an assumed 30 µW regulated allowance. No tag, rectifier, antenna or regulator PCB is included. Bench equipment is separately powered. [DC estimates](data/rf_requirements.csv) include cases over budget.

## Calculation inputs and replay

The paired [V1 logs](data/v1/) are measurements. R12 results are models. Files are relative to this directory. Use a scratch copy since generators rewrite outputs. Python 3.12 was used with [package versions](requirements.txt). See scripts/model.py for values and units. Run each script with python from this folder.

1. scripts/model.py then scripts/sweep.py compute the spectral, geometric, light and circuit tables. scripts/dynamic.py uses a C++ compiler for flicker and steps. scripts/qualify.py and scripts/rail.py give receiver, sensitivity and power screens. The decks under spice/ use behavioral approximations. scripts/transient.py used libngspice 47.
2. scripts/pose.py, scripts/robust.py and scripts/augment.py use the supplied masks for image-grouped and transfer studies. scripts/choose_cap.py explores aperture candidates. Use [pose](data/pose.csv) for the exact distance, lux, window, decoder and scenario. Predictions are simulated using calibrated single-person scenes. Read transfer.csv and augmentation.csv before applying them to other scenes.
3. scripts/verify.py and scripts/audit.py compare saved board data and archives against captured readbacks. Fresh native DRC/ERC requires reopening in EasyEDA Pro. Do not regenerate the archives over the originals. scripts/boards.py, routing.py, lane.py, core_route.py, drawing.py and easy.py contain the CAD definitions. scripts/mechanics.py builds the mechanical models. scripts/guide.py, circuitbook.py, assembly.py and review.py generate the reports using the included figures.
4. The final gate is a physical test. No script independently confirms footprint fit, absolute power, pulse capture, human pose accuracy or the optical stack.

## Attribution and evidence

COCO Consortium [2017 annotations](https://cocodataset.org/#download) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) per [COCO terms](https://cocodataset.org/dataset/termsofuse.htm). scripts/people.py filters, labels, scales and rasterizes polygons. data/people.csv retains source IDs. No source photographs are included. To re-extract use the official [annotation archive](https://s3.amazonaws.com/images.cocodataset.org/annotations/annotations_trainval2017.zip) as the first argument. Spectral tables use CIE photopic, LED-B3 and D65 values via [Colour](https://www.colour-science.org/) with the bundled [license](docs/Colour-LICENSE.txt). Detector response curves are approximate readings.

- [TLV3691](https://www.ti.com/lit/ds/symlink/tlv3691.pdf), [TMUX1101](https://www.ti.com/lit/ds/symlink/tmux1101.pdf), [SN74LXC8T245](https://www.ti.com/lit/ds/symlink/sn74lxc8t245.pdf), [STM32H747](https://www.st.com/resource/en/datasheet/stm32h747xi.pdf) and [GIGA pin definitions](https://github.com/arduino/ArduinoCore-mbed/blob/main/variants/GIGA/variant.cpp).
- [SFH 2704](https://look.ams-osram.com/asset/28f3c7c8-8154-42c8-954a-9238199f9517/SFH-2704.pdf), [VEMD4010X01](https://www.vishay.com/docs/80134/vemd4010x01.pdf), [OSI drawing](https://osioptoelectronics.com/media/pages/products/photodetectors/two-dimensional-photodiode-arrays/pin-4x4d/3f554007df-1675100405/4x4-silicon-arrays.pdf) and [OSI catalog](https://osioptoelectronics.com/products/photodetectors/two-dimensional-photodiode-arrays).
- [CIL081](https://commonlands.com/products/8mm-m12-lens), [CIL060](https://commonlands.com/products/portrait-6mm-m12-lens), [CLA024](https://commonlands.com/products/m12-lens-holder-cla024), [M8 CIL829](https://commonlands.com/products/3mm-m8-lens-cil829), [Samtec pair](https://suddendocs.samtec.com/productspecs/tsw-ssw.pdf).
