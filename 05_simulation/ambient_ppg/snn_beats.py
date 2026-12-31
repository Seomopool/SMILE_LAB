"""Reader-side NanoEye beat detector. Run with python3 snn_beats.py (NumPy 2).
Synthetic earlobe study only. No fitting, reference beats or BPM supplied to the decoder.
"""
import numpy as np
from model import PAR, save, state
from simulate import events

N, CH, T, WARM, TOL = 48, 8, 20., 2., .15
CASES = [('pulse', .005, 0.), ('weak', .001, 0.), ('pulse+shadow', .005, .01),
         ('no pulse', 0., 0.), ('shadow only', 0., .01)]


def recordings(seed):
    # Four identical tissue paths and four attenuated, pulse-free ambient paths.
    # Matching the DC photocurrents and shadow phases is an optimistic assumption.
    bpm = np.tile(np.random.default_rng(seed).uniform(55, 115, N), len(CASES))
    peak, shadow = np.repeat(np.array([c[1:] for c in CASES]), N*CH, axis=0).T
    peak.reshape(-1, CH)[:,4:] = 0
    one = np.ones(len(peak))
    phase = np.empty_like(one)
    photo = state(500, 'LED', 10, .01, None)['photo_nA']*1e-9
    series = events(photo*one, one*(10e-9+PAR), one, peak, .05*one, shadow,
                    np.repeat(bpm, CH), one, seed=seed+1, T=T, channels=CH, phase_out=phase)
    for i, rate in enumerate(bpm):
        name, amp, _ = CASES[i//N]
        # Maximum modeled blood absorption = minimum pulse component of transmitted light.
        truth = ((.25-phase[i*CH]/(2*np.pi)+np.arange(-1, 45))*60/rate
                 if amp else np.empty(0))
        yield name, truth, series[i*CH:(i+1)*CH]


def detect(series, tick_us=10):
    """Causal 10 ms updates. Report beat times for tissue, reference-corrected and linear models.
    Each edge contributes its fractional interval change relative to a 0.8 s baseline.
    The reader processes all recordings in a batch. No interpolation of missing events.
    """
    step = .01
    drive = np.zeros((int(T/step)+1, len(series), CH))
    for i, group in enumerate(series):
        for j, times in enumerate(group):
            t = np.rint(times*1e6/tick_us)*tick_us*1e-6
            dt = np.diff(t)
            if not len(dt):
                continue
            base = dt[0]
            for k, d in zip(np.ceil(t[1:]/step).astype(int), dt):
                drive[k,i,j] += (d/base-1)*1000
                base += (d-base)*min(1., d/.8)
    # A bipolar LIF encoder per pixel. Signed spikes feed four
    # alternative output cells. Each spike adds or removes a fixed synaptic weight.
    v = np.zeros((len(series), CH))
    out = np.zeros((len(series), 5))
    last = np.full_like(out, -1.)
    linear = np.zeros(len(series))
    firing = []
    for k, x in enumerate(drive):
        v = np.exp(-step/.08)*v+x
        spikes = (v >= 2.).astype(int) - (v <= -2.).astype(int)
        v -= 2.*spikes
        tissue = spikes[:,:4].mean(axis=1)
        corrected = tissue-spikes[:,4:].mean(axis=1)
        # Conventional comparator with matched linear smoothing and no hidden spikes.
        # The first filter has unity DC gain. Division by two matches the encoder threshold.
        alpha = np.exp(-step/.08)
        linear = alpha*linear+(1-alpha)*(x[:,:4].mean(axis=1)-x[:,4:].mean(axis=1))/2
        inputs = np.column_stack((spikes[:,0], tissue, tissue-spikes[:,4], corrected, linear))
        out = np.exp(-step/.10)*out+inputs
        fires = (out >= 2.8) & (k*step-last >= .34)
        last[fires] = k*step
        out[fires] = 0
        firing.append(fires)
    return np.array(firing).T, step


def score(truth, predicted):
    # One-to-one matches. Disjoint tolerance windows for 55–115 bpm and 340 ms lockout.
    a, b = [x[(x >= WARM) & (x < T)] for x in (truth, predicted)]
    diff = b[:,None]-a
    errors = diff[abs(diff) <= TOL+1e-10]
    assert len(errors) <= min(len(a),len(b))
    return len(a), len(b), errors


def run(seed=32101):
    data = list(recordings(seed))
    for tick in (10, 500):
        firing, step = detect([r[2] for r in data], tick)
        for net, traces in zip(('one', 'four', 'four-ref', 'four-four', 'linear-four-four'), firing):
            for case, _, _ in CASES:
                results = [score(truth, np.flatnonzero(trace)*step)
                           for (name, truth, _), trace in zip(data, traces) if name == case]
                assert len(results) == N
                actual = sum(r[0] for r in results)
                total = sum(r[1] for r in results)
                errs = np.concatenate([r[2] for r in results])
                hits = len(errs)
                yield dict(tick_us=tick, network=net, case=case, trials=N, true_beats=actual,
                           outputs=total, hits=hits, missed=actual-hits, extra=total-hits,
                           precision=round(hits/total,4) if total else '',
                           recall=round(hits/actual,4) if actual else '',
                           F1=round(2*hits/(actual+total),4) if actual else '',
                           median_abs_ms=round(np.median(abs(errs))*1000,1) if hits else '',
                           extra_per_min=round((total-hits)*60/(N*(T-WARM)),2))


if __name__ == '__main__':
    save('snn_beats.csv', run())
