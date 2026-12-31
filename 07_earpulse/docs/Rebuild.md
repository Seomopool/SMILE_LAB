# Reproduce the design and evidence

[Overview](../README.md) · [Existing results](Validation.md) · [Hardware procedure](Bench.md)

The unpacked archive is self-contained for reading, using the local workbench and opening the CAD. Rebuilding requires external toolchains and, for two tests, a vendor model or public data. Work in a **copy** of the project. The generators replace the corresponding CAD, plots or reports. Run commands from the folder containing this project's README. Do not run the verification scripts with Python optimization enabled.

## Setup

The checks used macOS, Python 3.12.2, native C and C++17 compilers, KiCad 10.0.9 with its standard footprint collection, ngspice 47, GNU Arm Embedded GCC 10.3.1, Blender 4.2.2, Java 23 targeting Java 11, Android SDK 33 and Chrome. The full Python dependency list covers all targets, including the optional CAD and diagram tools. For just the offline bench, open [EarPulse.html](../EarPulse.html) in a browser.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

The commands assume `kicad-cli`, `ngspice`, `arm-none-eabi-gcc`, `arm-none-eabi-objcopy`, `arm-none-eabi-objdump`, `arm-none-eabi-size`, `javac`, `java`, `keytool` and `blender` are on PATH for their respective stages. The packaged outputs do not require firmware upload or a reader. Avoid checking a local virtual environment or raw capture into version control.

## Electrical design and plots

```sh
python tools/layout.py
python tools/route.py
python tools/models.py
python tools/kicad.py
sh tools/check.sh
python tools/verify.py
sh tools/plot.sh
python tools/review.py
python tools/cam.py
python tests/artwork.py
sh tools/render.sh
```

Set `KICAD10_FOOTPRINT_DIR` to the standard footprints directory before verification for the additional 41-land Raytac comparison. The project itself uses local libraries. `layout.py` defines pads, BOM, placement and nets. `route.py` compiles a temporary C++ pathfinder, retries unsuccessful orders and writes the routed JSON. Early failed seeds are expected on Link and Sun. The final files must have empty failed lists. `sheets.py` defines circuit diagrams. `kicad.py` emits schematics, local libraries, project files, boards and the master BOM. Preserve manual edits by migrating them into the definitions before regeneration.

`check.sh` refills zones and saves the board, checks parity, exports XML and renders SVG. Use it before plotting. `verify.py` compares the saved artifacts against the ledger, component coordinates and route data. `review.py` checks plot coordinates, drill coordinates, outlines and paste flashes, then writes each fitted BOM and variant stencil. Do not send the generic Link paste file to a fabricator. See [Assembly](Assembly.md).

## Circuit response and signal tests

Download [TI SBOM496](https://www.ti.com/lit/zip/sbom496) separately and extract OPA2379.LIB under the TI terms. The model used here has SHA-256 `64ff0a3c32f2f28fec66bca276c7bc771ea64957ca9b6f65c459be26b1597a97`. Set `OPA_LIB` to its absolute path. The deck uses ordinary ngspice syntax and the TI subcircuit. The Python runners copy that file to a temporary directory for each case.

```sh
python simulation/spice.py "$OPA_LIB"
python simulation/recovery.py "$OPA_LIB"
python simulation/stress.py "$OPA_LIB"
python simulation/injection.py "$OPA_LIB"
python simulation/transfer.py
python simulation/power.py
python simulation/coil.py
python simulation/sensitivity.py
python simulation/replay.py
python tests/captures.py
python tools/check_capture.py validation/fixture/synthetic_tone.bin
python tools/check_capture.py validation/fixture/synthetic_null.bin --null
```

To include the 53 public records, choose an external cache directory and run the two commands below. The fetcher uses curl and verifies published SHA-256 values. Keep the 106 recording files outside the release. See [data attribution](Sources.md). Without an argument, replay.py only regenerates the synthetic and SPICE replay results.

```sh
python simulation/fetch_bidmc.py "$BIDMC_CACHE"
python simulation/replay.py "$BIDMC_CACHE"
```

The frequency sweep is linearized at the operating point. Time-domain cases use a bounded time step, with Gear integration for stiff cases. Some ngspice packages require a matching shared data directory. Reject failed or truncated runs. Replay uses the compiled host form of firmware/snn.c. At the bench, `python simulation/coil.py 3.32 6.8 14.2` computes a proposed new external capacitance for 3.32 µH and an observed 14.2 MHz peak with 6.8 pF already installed. Verify it experimentally.

## Firmware and receiver

Set `NRFX` to a checkout of [Nordic nrfx v3.9.0](https://github.com/NordicSemiconductor/nrfx/tree/v3.9.0) at `85c444ee0b76272d8a074b82845f04e92b3253c4`. Set `CMSIS` to the [CMSIS_5 5.9.0 Core Include directory](https://github.com/ARM-software/CMSIS_5/tree/5.9.0/CMSIS/Core/Include). The build uses a minimal bare-metal runtime. See [binary notices](../firmware/NOTICE.md).

```sh
sh firmware/build.sh > validation/firmware/build.txt
python tests/images.py > validation/firmware/arm.txt
sh tests/protocol.sh > validation/firmware/protocol.txt
sh reader/android/build.sh > validation/firmware/apk.txt
```

The test package build uses `ANDROID_HOME` with build-tools 33.0.2 and platform android-33-ext5. Set `ANDROID_BUILD_TOOLS` or `ANDROID_JAR` for other paths. The tested build sets `R8_JAR` to Google's [R8 8.7.18 JAR](https://dl.google.com/dl/android/maven2/com/android/tools/r8/8.7.18/r8-8.7.18.jar) for D8. The key is generated in a temporary directory and deleted after signing. Signatures differ between builds. [Firmware](Firmware.md) covers hardware use. These scripts neither install nor flash anything.

## Mechanical, workbench and review

```sh
mkdir -p tmp/meshes
python mechanical/fixture.py tmp/meshes
python mechanical/mass.py
blender -b --factory-startup -t 4 -P mechanical/render.py -- tmp/meshes
sh bench/build.sh
python tests/viewer.py > validation/firmware/web.txt
sh tools/book.sh
python tests/project.py
python tools/package.py
```

Omit the argument to `fixture.py` if STEP, STL and geometric tests are sufficient. Passing a directory also creates intermediate per-solid STL files for Blender. The fixture uses `tags.py` for the two integrated mockups. `bench/build.sh` uses the pinned Zig compiler to rebuild the detector as WebAssembly, then compiles one offline HTML file. For browser tests set `CHROME_BIN` to Chrome, or install the Playwright Chromium build with `python -m playwright install chromium`. An optional output folder argument to viewer.py saves screenshots.

The review book uses ReportLab, Matplotlib, KiCad schematic PDF exports and pypdf. Sources are in [tools/book.py](../tools/book.py) and [tools/figures.py](../tools/figures.py). Rerun the signal and power tests and reconcile the narrative with the outputs if values change. Temporary PDF files go under `tmp/pdfs`. `tests/project.py` checks this particular revision's deliverables. `tools/package.py` creates a single zip with an internal checksum list and validates its contents. CAD exporters, APK signing, dates and toolchain versions can change byte hashes between builds.
