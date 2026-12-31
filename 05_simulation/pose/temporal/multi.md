# Multiple NanoEye arrays

Run `python3 -B multi.py` to generate [multi.csv](multi.csv). Uses the [distance study](README.md) wide-range training set, 10 nF per pixel, synchronized 8×8 boards, 1,680 training trials uniformly distributed in depth from 1 to 5 m and the same independent 840 test silhouettes at each distance. The world origin is on the central board's axis. Other boards move relative to it. All face straight ahead. No measured depth enters the classifier.

| Code | Arrangement |
|---|---|
| C | Reference sensor at 1 m height |
| CB | Ideal duplicate of reference view with independent noise, pixelwise average |
| CBstack | Same ideal duplicate, concatenate features |
| CN | Second board 4 cm right |
| CR | Second board 30 cm right |
| CF | Second board 80 cm right |
| CU | Second board 40 cm higher |
| CRU | Reference plus 30 cm right and 40 cm higher |
| CS | CR with identical random phase, drift and noise draws across corresponding channels, a sensitivity test |

For each sensor use the time between the first and last rising edges divided by the number of intervening intervals. Invert the assumed reset dead time, subtract inferred drive from empty drive, scale by the calibrated optical span and clip to ±1. Missing intervals give zero contrast. Concatenate these values for all boards except CB, then L2 normalize the entire input. Fit a separate quadratic kernel ridge model per arrangement, time window and label set. K(x,z) = (1 + xᵀz)². Solve (K + 0.1 I) W = Y for one-hot labels Y, then take the highest-scoring class. No training on raw spike sequences.

Use CBstack to assess the effect of placement separately from independent noise. Compare CB for a simpler averaging strategy. These are ideal controls since two physical boards cannot occupy the same point. Results use constant background radiance, independent per-board electronic errors except CS, perfect alignment, identical timing windows and planar frontal subjects. Separation changes projected position and sampling but cannot reveal hidden limbs in this model. No 3D pose, occlusion, depth reconstruction or side-view performance is tested. Compare nearby scores cautiously. The 840 examples are reused across distances and hardware configurations.
