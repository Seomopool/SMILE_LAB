"""Generate the compact supporting calculation note from the shipped data."""
from reportdata import *
d=Doc(BASE/'Engineering_Review.pdf',landscape(A4),'NanoEye V2 • Engineering review','ENGINEERING REVIEW   R12')
def start(n,h,t):
    d.title('%02d   /   STUDY   •   UNBUILT'%n,h,t)
def note(y,k,t,x=36,w=368,c=teal):
    d.txt(x,y,k,11,'B',c,mw=w)
    b=d.para(x,y+18,w,t,9.5,13.6)
    assert b<559,(k,b)
def finish(label):
    d.foot('DATA   /   '+label)
def grid(header,rows,widths,top=118,em=(0,1),rh=21):
    return d.tbl(36,top,[n*770/sum(widths) for n in widths],header,rows,rh,9.2,'l'+'r'*(len(header)-1),(0,),em)
start(1,'What changes when the reset circuit changes?','V1 rows are actual paired bench logs from 29 December. R12 is an analytical design with a behavioral transient check.')
ls=[]
for v in [.9,1.,1.2,1.5]:
    a=one('v1_paired',set_V=v)
    ls.append([fmt(v,2)]+[fmt(a[x],3) for x in 'lit_uW covered_uW lit_Hz covered_Hz lit_width_ms differential_nJ_event'.split()])
grid(['VCC set, V','Lit, µW','Covered, µW','Lit Hz / lane','Covered Hz / lane','High, ms','Δ nJ / event'],ls,[85,90,100,115,120,90,110],em=(2,),rh=25)
note(269,'A measured cost with a narrow meaning','The 2 ksample/s records reproduce the CSV counts with 30% and 70% thresholds. Divide the change in rail power by the change in total event rate across 16 channels. This includes every load that changes with light. No lux was recorded, so these rows cannot establish a same-scene saving for R12.')
note(269,'Why use a direct reset?', 'The Schmitt delay path in V1 may draw current on slow transitions. R12 uses comparator Q to turn on a TMUX1101 through its SEL input. The membrane discharges through the switch and 220 Ω. Only OUT has the extra 1 kΩ isolator. The 1.2 V rail clears the switch minimum with ±3% variation.',433)
note(393,'Rate equation in SI units','Set R = Rsh in parallel with the optional leak and probe. Let U = (Iphoto − Iloss)R, H = VTH + offset + hysteresis/2 and L = H − hysteresis. For U > H and Vreset < H, the ramp takes RC ln[(U − Vreset)/(U − H)]. Add the two delays before taking the reciprocal. Below reach the node stays quiet. A clamp above L prevents normal reset.')
note(393,'A hard gate before fitting a detector','Nominal VTH = 34.95 mV. H = 43.45 mV. Assume 40 pA loss and 80 µs dead time. For I, −1.5 pC over 2,233.4 pF gives −0.67 mV. Negative input violates the switch operating range. Check reset and dark drift first. The actual sign and size at this node remain unknown. Failures require a circuit change.',433,c=rust)
finish('v1_recount  •  v1_paired  •  circuit_comparison  •  charge_polarity  •  spice')
start(2,'From scene lighting to a corner pulse','100 lx on an 18% diffuse surface under the LED-B3 approximation. Rates assume the nominal reset model, including its unresolved negative excursion.')
ls=[]
for k in order:
    g=geo(k);a=lux(k,100)
    ls.append([k,g['head'],fov(k),fmt(g['corner_ratio']*100,0,'%'),fmt(g['pixel_pF'],1),fmt(a['edge_pA'],1),fmt(a['edge_Hz'],2),fmt(a['first_edge_ms'],0),fmt(a['edge_Hz']*.5,2)])
grid(['ID','Head','Field','Edge / peak','Total pF','Edge pA','Edge Hz','First ms','Events / 0.5 s'],ls,[32,58,97,94,82,80,74,72,102])
note(355,'Convert radiance before applying sensitivity','For a diffuse scene use illuminance × reflectance × optical throughput. Multiply by area × ∫ SPD × responsivity × filter dλ / (683 ∫ SPD × V(λ) dλ). Use SI area and convert A to pA. Tables include visible LED and D65 spectra. Vendor curves were read approximately. NIR, scatter and the real spectrum could change the result.')
note(355,'Apertures and lenses weight the field differently','For masks, average 0.90 × opening area × cos⁴θ / (π × depth²) over paired points on aperture and diode. For lenses use 0.80 × cos⁴θ / (4N²), extra radial falloff, a finite image circle and a 650 nm cut. The mask field uses the half-height extent. Lens field is measured across the active span.',433)
note(476,'The low-light trade','I averages 1.76 edge events in 500 ms at this point. Two rises are needed to time an interval. H raises the edge rate at the cost of more switching and a larger reset kick.',36,760,amber)
finish('spectra  •  responsivity  •  geometry  •  illumination  •  photocurrent_by_pixel  •  minimum_light  •  flicker')
start(3,'Pose estimates depend on the test scene','Scores are simulated percentages. The first column of results uses counts alone. The next three use intervals when at least two rises occur.')
ls=[]
for k in order:
    t=window(k);a=score(k,t)
    ls.append([k,fmt(acc(k,100,'count')),fmt(acc(k,100)),fmt(acc(k,250)),fmt(acc(k,500)),str(t)]+[fmt(a['recall_'+n]) for n in ['stand','wide','up','sit']])
grid(['ID','Count 100','100 ms','250 ms','500 ms','Pick, ms','Stand','Wide','Up','Sit-like'],ls,[35,87,75,75,75,78,68,68,65,70])
note(355,'How to read the four right columns','These are class recalls at the selected window. The 308 COCO silhouettes were grouped by image in five folds. A keypoint rule gave 77 instances per proxy pose. Each was projected at 1, 2 and 3 m under 100, 300 and 500 lx. The 2,772 views share source images. They are not independent observations.')
note(355,'The point estimate cannot settle the lens question','G scores 0.94 percentage points above I at 500 ms. The paired image bootstrap interval spans −0.87 to +2.78 points. The optics and detectors also differ. A and B hold the detector grid and integration capacitor fixed for a cleaner optical comparison. Test at equal framing as well as equal distance.',433)
note(476,'An empty room needs a separate test','After training with extra lighting variations, I still accepted 26.5% of simulated empty scenes with shadows at a 60% vote gate. The classifier assumes one person. Use a session and person split for physical validation.',36,760,amber)
finish('people  •  pose  •  predictions  •  paired  •  confusions  •  transfer  •  augmentation')
start(4,'A 49 µW harvested-DC budget','Mean rail power comes from simulated poses. DC columns use a separate bright flat target at 500 lx and 80% reflectance, including 12 pF per output.')
ls=[]
for k in order:
    t=window(k);a=rf(k);b=rf(k,eff=.60)
    ls.append([k,cc(k),fmt(score(k,t)['mean_uW'],3),fmt(a['events_per_s'],0),fmt(a['input_DC_uW'],2),fmt(a['margin_DC_uW'],2),fmt(b['input_DC_uW'],2),fmt(a['required_RF_at50pct_uW'],1)])
grid(['ID','C external','Mean rail µW','Bright ev/s','DC µW','Spare µW','Stress DC µW','RF at 50%, µW'],ls,[38,92,106,99,82,88,110,120])
note(355,'Rail power and conversion','P = V² / 10.3 MΩ + n × 81 nA × V + Σf × (250 pJ + Cload V²). Local switching energy and static current are estimates. DC = (loaded sensor + 30 µW host allowance) / 0.75 + 2 µW. Stress uses 60% and 4 µW. RF is power accepted by the antenna at an assumed rectifier efficiency.')
note(355,'What the allowance has to buy','The 30 µW covers acquisition, state, inference and tag communication together. No RFID circuit, antenna, harvester or regulator is included. READ24 and GIGA are bench equipment. Measure the actual DC source and every branch, including recharge. A positive nominal balance cannot guarantee cold start or peak current.',433)
note(476,'A useful upper limit','At 49 µW input, 2 µW overhead and 75% efficiency, the regulated budget is 35.25 µW. I leaves roughly 33.1 µW for all digital and tag functions in the bright case. Lower conversion efficiency alone can break the budget.',36,760,amber)
finish('rf_requirements  •  power_extremes  •  acquisition_budget  •  rf_to_dc  •  startup  •  transport')
start(5,'Release gates in priority order','EasyEDA Pro readback covers seven boards and 22 sheets. There were zero reported DRC errors and zero unrouted nets. Physical checks remain open.')
risk=[
('01   Input outside range','Negative switch kick or dark drift','TEST24 first. Stop on a negative node. Check VTH, reset, leakage and stuck highs before fitting any detector.'),
('02   Wrong contact or assembly','Mirror, reverse mating, solder bridge','Check pin 1 from both faces. Fit the key. Bleed supplies. Validate each pad and keep the OSI land pattern on hold.'),
('03   Process damage','Optical surface, ESD, paste spread','Use the SFH split stencil. Check package gaps and dry time. Keep heat off optics. Confirm OSI assembly separately.'),
('04   Energy deficit','Startup or RF dropout','Measure the complete cycle and storage recovery. Reject operation above the DC ceiling or outside 1.164–1.236 V.'),
('05   Missing events','Translator loading or polling gaps','Check all lanes against a timing reference. Require no losses and a gap ≤10 µs and ≤one third of both pulse states.'),
('06   Humidity and coupling','Leakage or false spikes','Measure guarded coupon current before and after cleaning. Check victim kick below 0.5 mV and reject false events.'),
('07   Field clipping','Lens travel, decenter or mask shift','Dry-fit dummy, inspect fastener access and measure corner flat field. Verify lens stack drawings and focus travel.'),
('08   Wrong pose','Changing shadows or empty room','Evaluate new subjects and sessions, bright clothing and empty rooms. Log abstentions and false detections.')]
for i,(a,b,c) in enumerate(risk):
    y=116+i*47
    d.box(36,y,770,46,light if i%2==0 else white);d.txt(43,y+13,a,10,'B',rust if i<3 else teal);d.txt(43,y+31,b,9,'R',grey);d.para(289,y+14,500,c,9.4,14)
d.para(36,512,770,'Two native ERC warning groups concern the open PIN-4X4D contacts. Review NC and SD1/25 before using P16. The numerical test sequence is in docs/Bench_Plan.md. See checks/archives.csv for the archive-to-pad comparison.',9.5,14,grey)
finish('checks/layout  •  checks/archives  •  checks/native_erc  •  placement_gap  •  stencil_review  •  focus_clearance')
d.close()
