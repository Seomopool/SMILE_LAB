# GIGA R1 bench capture

Use the [bench plan](../docs/Bench_Plan.md) and [wiring table](../data/end_to_end.csv). The M7 sketch was compiled for Arduino mbed_giga 4.6.0. It was never flashed or tested on a live signal. Do not connect 1.2 V directly as GIGA logic. READ24 is the separately powered 1.2 to 3.3 V translator.

Run these offline commands from the study directory with Python 3.10 or newer. The first test needs a C++ compiler. The optional tree models need the numerical packages in requirements.txt.

    python acquisition/test_decode.py
    python acquisition/test_qualify.py
    python acquisition/decode.py --input acquisition/synthetic_24.ne2 --code C
    python acquisition/pose_estimate.py --demo wide
    python acquisition/pose_estimate.py --demo stand --method augmented

The example traces are synthetic. The compact integer model has different accuracy from the main tree results. A wrong prediction is possible even in a bundled example. Treat all classifications as exploratory.

## When qualified hardware exists

1. Use NE2_GIGA/NE2_GIGA.ino on the GIGA M7. D22–D45 correspond to channels 1–24. Follow the map for interleaved headers. Resolve unused inputs first. The firmware polls five GPIO ports sequentially and stores up to 12,288 changes before USB transmission. Commands 1, 2 and 5 select 100, 250 and 500 ms. There is a gap between bursts.
2. With pyserial installed, replace PORT with the verified board port and use a fresh output directory for every burst. Keep a copy of the raw trace. The parser returns the scene in Hz. A c means fewer than two rises and count fallback.

       python acquisition/decode.py --port PORT --ms 500 --code I --out runs/inj500/01

3. For TEST24 collect at least four 500 ms bursts at one injection setting in separate subfolders. The checker assumes the option's specified channel count and capacitor, plus the fixture's 75 pF. For a partially populated single lane, check the first lane against fixture.csv manually.

       python acquisition/qualify.py runs/inj500 --code I --mv 500 --shunt DNP --out runs/test500.csv

4. After validation, use separate dark and empty-wall folders each containing at least two seconds of accepted bursts, and a single sample file. Recalibrate after a lighting, optics or population change.

       python acquisition/pose_estimate.py --code I --dark runs/dark --flat runs/flat --sample runs/person/burst.ne2 --method augmented

The NE2 header records duration in µs, initial 24-bit mask in hex, changes, polls, maximum gap in µs and overflow. Rows are time in µs and new hex mask, followed by END. Bit zero is M01. The decoder saves raw data, edges, rates and quality flags. Check both pulse states and lost edges independently. A clean digital stream cannot show pulses that never reached the GPIO.
