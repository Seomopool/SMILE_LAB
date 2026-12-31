# Can NanoEye spikes mark individual pulse beats?

A small fixed-weight spiking neural network (SNN) can mark peaks of a simulated optical pulse in the [earlobe model](ear.md). It misses most weak pulses and can fire without a pulse. The results below concern individual timestamps. The [earlier experiment](ear.csv) scored one average rate per 20 seconds.

## Reader design

1. Timestamp each pixel's rising edges. A pixel produces about 56 spikes/s at this design point. A decrease in transmitted light lengthens the interval. The modeled peak shift is about 31 µs at 0.5% modulation.
2. On each edge, compare the interval with that pixel's preceding 0.8 s exponential baseline. Accumulate fractional deviations in parts per thousand over 10 ms steps.
3. Each pixel drives a bipolar leaky integrate-and-fire neuron with an 80 ms time constant, thresholds ±2 and subtractive reset. The output neuron receives the mean signed tissue spikes minus the mean signed reference spikes. Its time constant is 100 ms, threshold 2.8 and reset voltage zero. There is a 340 ms output lockout.
4. The linear baseline uses the same interval deviations, two exponential filters, an output threshold and the same lockout. It skips hidden spike generation. The filters have nominally matched gain, but the thresholds were not optimized separately or matched for false alarms. This comparison cannot establish an advantage over conventional detection.

## Simulation

Run `python3 snn_beats.py` here with NumPy 2 to regenerate [the table](snn_beats.csv). The script uses [the existing pixel simulator](simulate.py) with optional shared phases and independent jitter. Default single-channel behavior is unchanged. After an exploratory run, the detector threshold was raised and a new random seed was used for this comparison.

- 48 synthetic recordings per condition, 20 s each. Score seconds 2–20. Each recording has a constant random rate in 55–115 bpm and a sinusoidal pulse with random phase. No real PPG waveform, beat variability or RF errors are included.
- 500 lux white LED room illumination, unfiltered SFH 2704 model, assumed 1% effective transfer, 10 nF, 35 mV, 5% flicker at 120 Hz. The covered V1 equivalent drive is assumed unchanged. The stock board has 100 nF. See [optical and noise assumptions](README.md).
- All channels share flicker and any periodic 1% shadow. Four tissue pixels share the same pulse. Four outward-facing reference pixels receive no pulse and are attenuated to match the tissue pixels' mean current exactly. This is optimistic. Real shadows can affect the two paths differently and pressure changes can affect the tissue path alone.
- Match each output to a single modeled peak of pulse absorption within ±150 ms, without shifting the detections. This scoring window follows the scale of [Charlton et al.](https://doi.org/10.1088/1361-6579/ac826d). Here the reference is synthetic. Precision is the fraction of outputs matched, recall the fraction of true beats found. The median error only includes matched beats.

### Results at 10 µs timestamp resolution

| Detector | F1 at 0.5% | F1 at 0.5% with shadow | False beats/min without pulse | False beats/min with shadow alone |
|---|---:|---:|---:|---:|
| One tissue pixel | 0.868 | 0.601 | 36.81 | 103.96 |
| Four tissue pixels | 0.904 | 0.599 | 0.14 | 102.92 |
| Four tissue pixels and one reference | 0.841 | 0.837 | 48.68 | 42.78 |
| Four tissue pixels and four references | 0.892 | 0.825 | 8.75 | 6.25 |
| Linear filter with four of each | 0.738 | 0.749 | 2.01 | 2.15 |

Four reference pixels reduced false beats from common shadows but added noise under steady light. With four of each channel, recall dropped from 82.5% to 10.9% when modulation fell from 0.5% to 0.1%. At 500 µs resolution the same network produced 28.82 false beats/min with shadow alone.

## Next measurement

Capture tissue and reference timestamps alongside a synchronized independent pulse waveform. Include a nonpulsatile optical target with moving shadows and deliberately mismatched lighting. Measure timing jitter, modulation depth, missed beats and false detections before choosing a decoder. Test a quality gate that suppresses output when the optical signal is unreliable. Keep inference on the reader for the first prototype. The 50 µW tag budget and the timing fidelity of the RF link have not been validated.
