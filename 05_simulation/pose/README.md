# NanoEye lensless pose experiment

**Build the 4×4 stand/sit test first.** The 8×8 fan merits a prototype if timing is repeatable. These simulations give little support for 100 ms multiclass counting on V1. This is a separate design study using V1 pitch and detectors, independent of the 4×6 V2 lens design.

![Optical readings and example spike counts](poses.png)

## Optical design

For index i measured from the array center, the detector is at 3.3i mm and the opening at (3.3 + 8 × 1.2/n)i mm along each axis. Each black square tube fans outward, so left stays left as seen from behind the sensor looking toward the scene. With n = 8 the front pitch is 4.5 mm. The outer axes point ±27.7° horizontally and vertically. At 2.2 m the center spacing on the target is 333 mm. The nominal sampled width including half a spacing on each side is 2.67 m. The field has soft edges.

The 2.4 mm opening and 1.23 mm detector produce an approximately trapezoidal one-axis response in slope. Near normal incidence the full width at half maximum is about 2 atan(1.2/8) = 17.1°, or 0.66 m at 2.2 m. Adjacent views overlap substantially. An arm changes a fraction of several pixels. For the centered examples at 60% contrast, using a common 3.75 Hz covered rate, the largest single-channel difference between both hands up and only the image-left hand up is 0.36 Hz. A one-second counter has 1 Hz steps.

Each ray joins a sampled detector point to a sampled front opening point. Its slope vector s determines the projected location. The normalized differential contribution for uniform radiance is dA / [π L² (1 + |s|²)²], from the two projected areas and inverse square distance. Compare against a bare cosine detector viewing a full uniform hemisphere. Summing gives 2.71% near center and 1.19% at a corner. This assumes opaque absorbing walls, no clipping by the package, no gap leakage, and ignores epoxy refraction and reflections. The [SFH 2704 datasheet](https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf#page=5) gives 1.23 mm square active area and 65° half angle, so the cosine model is approximate.

## From light to spikes

The [V1 sweep](../../04_nanoeye/analysis/vcc_20261229.md) at 1.2 V and 35 mV gave 134.75 Hz lit and 3.75 Hz covered. The actual bench angular radiance and lux are unknown. For a scenario with the same bare rate under diffuse uniform illumination, approximate the 1.85 ms output high time as fixed dead time τ. Convert observed rate f to drive D(f) = f/(1−τf). The optical drive difference is 175.7 Hz, equivalent to about 615 nA if each cycle uses 100 nF × 35 mV. At center that leaves about 16.6 nA or 4.66 Hz added above covered. A wall can easily give a different result. The 5× scenario scales optical drive alone.

For each channel use the [300 s covered trace](../../04_nanoeye/runs/live_20261229_144401.csv) mean, tiled for 8×8. Treat it as a fixed additive drive, although some covered signal could itself be light leakage. Add scaled optical drive times (1 − contrast × weighted silhouette coverage + Gaussian perturbation with σ = 0.02), then recover rate D/(1+τD). Subtract from a perfectly known empty reference and divide by each channel's empty-minus-covered rate. The ideal case uses coverage alone.

- Count mode takes floor(rate × time + uniform random phase). Poisson is a separate pessimistic stress test. The covered counts look regular, but masked timing has not been measured.
- Period mode requires two edges in the window, then assumes 2% RMS relative rate error. Missing intervals use the empty reference. Precise mode assumes 0.5%. There is no benefit to extra intervals in this simplified estimator. The 0.5 and 1 s results therefore coincide when all channels have two edges. Low contrast divides subject contrast by three.
- No moving limbs within windows, changing shadows, chair, textured clutter, clothing pattern, mixed contrast signs, subject tracking or unknown background. Generalization to real people remains open.

## Benchmark

Procedural front-facing silhouettes at 1.8–2.6 m, sensor height 1 m, height 1.54–1.90 m, lateral offset ±0.32 m, randomized proportions, lean and limb angles, 40–80% darker than background. Left and right refer to image side. Train 240 examples per class, test 120 per class from the same generator, cosine 9-nearest-neighbor classifier. Each subset is trained separately. No empty class. Seven-way chance is 14.3%. The 840 test examples give about ±3 percentage points of sampling uncertainty near 60%, excluding model error.

| 8×8, depth 8 mm, opening 2.4 mm | Stand / seat | Stand / arms out / both up / seat | All seven |
|---|---:|---:|---:|
| Ideal optical | 100% | 98% | 98% |
| 100 ms counts | 55% | 28% | 16% |
| 1 s counts | 82% | 44% | 32% |
| 5 s counts | 100% | 85% | 73% |
| 1 s period | 99% | 76% | 63% |
| 1 s period, reduced contrast | 86% | 46% | 33% |
| 1 s precise period | 100% | 92% | 83% |

The candidate balances throughput and spatial selectivity. A 10 mm depth also deserves a test for interval decoding. Differences of a few points are inconclusive. See sweep.csv for six geometries per array. The selected geometry uses 1,024 rays per pixel, others 128. With 128 rays the selected 8×8 gave 64.4% versus 63.1% for period and 35.5% versus 32.1% for 1 s counts. Confusion CSVs are for the selected 8×8, rows true in header order and columns predicted, 1 s except ideal.

## Print and measure

The STL files have closed, consistently paired edges and checked volume. Units are mm. The 4×4 block is 21.5 mm square and the 8×8 is 35.9 mm square. Both are 7.5 mm thick. Place the tightly spaced face toward the sensors with a nominal 0.5 mm gap **from the active plane**, giving 8 mm total. Measure the package before setting this gap. The files omit mounts and component clearances. Center on the photodiodes, check connector clearance and block side light. Use matte opaque material and inspect every bore for strings and light leaks. The block has no locating pins. OpenSCAD source is editable. The STL files were generated directly by mesh.py.

1. On V1, record raw rising-edge timestamps for 30 s each with the assembled mask covered, facing a plain bright wall, then facing a person at 2.2 m. Keep illumination fixed. Check that the central wall signal rises by roughly 4 Hz over covered or adjust the scenario to match the actual rate.
2. Scan a small light horizontally and vertically. Confirm ordered peaks and compare with slopes ±0.15 and ±0.45 on 4×4. Check for stray responses when the intended channel is taped closed.
3. Measure relative standard deviation of inverse periods under constant light. If it exceeds 2%, do not rely on the period row. Repeat stand and sit with different people and offsets. Train and score on different people and separate recording sessions. A practical prototype gate would be at least 90% balanced stand/sit accuracy in 1 s on held-out sessions before building 64 channels.

Run python3 simulate.py with NumPy and Pillow on the project Mac. Run python3 mesh.py to rebuild both meshes. The 128-ray comparison is archived in convergence128.csv and can be regenerated by setting the test function's ray count to 128 throughout.
