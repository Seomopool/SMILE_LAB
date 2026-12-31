# NanoEye temporal pose study

For a fast prototype, try 10 nF with rising-edge timestamps. At 1 nF, the current V1 reset occupies much of the cycle. At 100 nF a longer hold is viable. These are scenario calculations, not measured pose accuracies.

![Temporal comparison](comparison.png)

## Reading the experiment

The [optics study](../README.md) supplies the 8 mm depth, 2.4 mm opening and 3.3 mm pitch. This run uses 512 detector-to-opening rays per channel, 1 cm distance bins, and 2,520 synthetic one-second clips per array. A random initial class (possibly the same) moves to a balanced target class over 250–450 ms, ending 430–500 ms into the clip. Body dimensions persist. Hip height, lateral displacement and joint angles interpolate with a smooth cubic. Frames change every 50 ms. The final pose is held for 500 ms. Stand, arms out, both up, image-left up, image-right up, seated and crouch have 120 held-out targets each. Training has 240 each. Four classes use stand, arms out, both up and seated. Binary uses stand and seated. Subsets train separately.

The classifier knows when to read the endpoint. At t = 600 ms, count100 uses edges from 500–600 ms, endpoint uses first-to-last edge timing in that window, and trajectory adds three previous 100 ms changes and a pooled 300 ms timing feature. At t = 1 s, hold500 uses 500–1000 ms. There is no anticipatory prediction, automatic motion segmentation or empty class. With 100 nF no nominal pixel supplied two edges in the first 100 ms, so endpoint and trajectory are omitted from learned.csv for that capacitance. A streaming reader could also retain the last edge from before the window, which risks mixing poses.

[learned.csv](learned.csv) uses a quadratic kernel ridge classifier trained only in the nominal condition. For the other conditions the calibration assumes the correct local empty and covered levels except for imposed drift and loss. [results.csv](results.csv) runs the original cosine nearest-neighbor baseline retrained for each condition. Its history400 simply concatenates weighted bins. Scores with no valid timing are tie breaks. The two files use different models. Confusion matrices have true classes in rows, predicted in columns, with header order for both. Differences below a few points should not drive design. The exact same simulated trials underlie the comparisons.

## Pixel model and checks

Using the [V1 sweep](../../../04_nanoeye/analysis/vcc_20261229.md), assume 1.2 V, 35 mV, 1.85 ms refractory time, 134.75 Hz lit and 3.75 Hz covered at 100 nF. As in the earlier study, D(f) = f/(1 − 0.00185 f). Scale the optical difference in D by aperture throughput and visible scene contrast. Tile the 16 covered pixel estimates across the array. Treat the entire covered rate as current-driven, so total drive scales by 100/Cm in nF. At constant drive d, observed rate is d/(1 + d × refractory time). Integrate until firing and carry the remaining charge fraction or remaining reset time into the next block. Compute exact first and last edges and number of complete cycles in each constant-drive block. Round edge times up to 100 µs ticks. Invert dead time on the mean rate and subtract from the calibrated empty drive, normalized by the empty-to-covered span. Counts use the same inverse with clipping. check.py verifies constant-field timing and count bounds.

Nominal errors are independent Gaussian per-channel offsets of 2% of empty optical drive per clip, plus 2% total drive fluctuations per 50 ms block. The stable and drifting cases set both to 0.5% and 5%. Reset tests independently perturb dead time per channel per block while the decoder keeps its original calibration. This is correlated error across several spikes, not independent jitter per spike. Dim reduces optical drive fivefold. Low contrast divides the 40–80% nominal contrast by three. Loss subtracts 1 nA after calibration assuming 35 mV swing. This is a sensitivity test, not a voltage-dependent leakage model.

Effective dead time, covered-rate scaling, drive noise and timestamp fidelity are unverified for the new capacitors. No package reflections, flicker, missed pulses, reset feedthrough, actual chairs, varied backgrounds or subject occlusions are modeled. A constant fractional error per 50 ms limits how much extra spikes can help. Independent per-spike noise could favor 1 nF more. Validate all three values on one pixel first.

## Reproduce

Run python3 run.py, python3 learned.py, python3 check.py and python3 plot.py from this directory. Requires NumPy, Pillow, the parent simulate.py and original covered trace. The chart uses macOS Arial. The nominal scores are from learned.csv. The prior static simulation used a different noise model and different subjects. Compare capacitors within this study.

## Distance and radial motion

Run python3 distance.py and python3 distance_plot.py. See [distance.csv](distance.csv) and [distance.png](distance.png). This controlled experiment changes only depth while holding the target pose. It reuses the nominal 8×8, 10 nF timing model, sensor height 1 m, 512 rays per channel and uniform scene radiance. The 1,680 training examples use a uniform 1.8–2.6 m or 1–5 m distribution. Both classifiers train on stationary poses without a distance input. These are fresh fits. At every test depth the same independent set of 840 synthetic examples and noise realizations is repeated for paired comparisons. Four-class and binary results use 480 and 240 trials. No extra inverse-square factor is applied to surface radiance. Projected coverage already falls as a person subtends a smaller angle.

The moving trial translates the silhouette along the depth axis every 50 ms, with 1 cm range rounding, no gait or rotation. The listed distance is at t = 550 ms, the midpoint of the 500–600 ms readout. Negative speed approaches. For the 500–1000 ms readout the mean range shifts by ±0.2 m at ±1 m/s. This comparison includes changed distance as well as within-window motion. Results are conditional on the assumed contrast, noise and calibration.
