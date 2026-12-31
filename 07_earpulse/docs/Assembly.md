# Assembly and wiring

[Overview](../README.md) · [Bench procedure](Bench.md) · [Power and signal design](Design.md) · [Component references](Sources.md)

## Select one bill of materials

The two builds share the Eye and Link layouts. They have different fitted components. A full NFC build has 63 fitted components. A full PV build has 72. Those totals include both Eye heads and exclude all off-board items. J and TP footprints are bare solder pads.

| Function | NFC-V build | PV and BLE build |
|---|---|---|
| Fitted parts | [NFC system BOM](../hardware/review/assembly/NFC/BOM.csv) | [PV system BOM](../hardware/review/assembly/PV/BOM.csv) |
| Bare boards | 2 Eye + Link + Loop | 2 Eye + Link + Sun |
| Link R5, R6 | Omit R5, fit R6 = 2.7 kΩ | Fit R5 = 0 Ω, omit R6 |
| Link R7 | 1.87 MΩ | **2.49 MΩ** |
| Link U1, D1, R3, R4, C5, C6 | Fit. Start C6 at 6.8 pF | Omit all six |
| Link C7 | Omit until RF trim | Omit |
| Radio path | Link J4 to Loop J1 | Leave Link J4 open |
| Supplementary power | Leave Link J5 open | Sun J3 to Link J5 |

Use the [external list](../design/external.csv) as well. Do not fit both R5 and R6. A dual-source power multiplexer is absent. The wired characterization build uses one Link, two Eye boards, both source links open, and a single isolated supply on TP1. Fit the variant's R7 and follow [Bench](Bench.md) before connecting the chosen source.

## Inspect the board data

| Board | Schematic | Routed board | Layers and nominal thickness | Key inspection |
|---|---|---|---|---|
| Eye | [Sheet](sheets/Eye.svg) | [PCB](../hardware/Eye/Eye.kicad_pcb) | 2, 0.8 mm | D1 rear, dot and K edge, clean SUM and INV |
| Link | [Sheet](sheets/Link.svg) | [PCB](../hardware/Link/Link.kicad_pcb) | 4, 1.0 mm | Front / GND / VDD / GND. Preserve antenna exclusion. |
| Loop | [Sheet](sheets/Loop.svg) | [PCB](../hardware/Loop/Loop.kicad_pcb) | 2, 0.6 mm | 35 µm outer copper assumption. No ground pour or metallic backing. |
| Sun | [Sheet](sheets/Sun.svg) | [PCB](../hardware/Sun/Sun.kicad_pcb) | 2, 0.8 mm | Pin 1, exposed pad ground, inductor and storage polarity |

<p><img src="boards/Eye.png" width="205" alt="Eye front"><img src="boards/Eye-sensor.png" width="185" alt="Eye rear"><img src="boards/Link.png" width="215" alt="Link front"><img src="boards/Sun.png" width="200" alt="Sun front"></p>

Open the `.kicad_pro` files in KiCad 10. Preserve the neighboring `EP.pretty`, `EP.kicad_sym`, library tables and sibling `hardware/models`. The models show package envelopes. Screw threads, solder fillets, adhesive compression, lens profile, tab shapes and radio internals are simplified or absent. Use the schematic and the component inspector in [EarPulse](../EarPulse.html) for references. Small board areas have minimal silkscreen.

The [review directory](../hardware/review/) contains one set of X2 Gerbers and a metric Excellon drill file per board. The [NFC](../hardware/review/assembly/NFC/) and [PV](../hardware/review/assembly/PV/) folders contain per-board placements and fitted Link paste patterns. **Use only the selected folder's Link-F_Paste.gbr for the Link stencil.** The common Link artwork includes all option pads. Copper and mask stay common. Eye requires a rear stencil for D1. Loop only has hand-solder pads. Plan lead strain relief before attaching boards.

- Fabrication review values are 0.15 mm minimum track and clearance, 0.50/0.25 mm plated through vias, 0.30 mm minimum copper to edge and no via-in-pad. Confirm stack, finished copper, mask expansion, annular ring, registration, board support, panel rails and fiducials with the assembler. The single-board artwork has no panel tooling.
- Exported placement coordinates use the KiCad plot origin. Top left is (80, -60) mm in the CSV. Verify side, origin, rotation, mirror conventions and first-part orientation with the actual assembly service. The Eye placement file describes one board. Repeat twice. The BOM quantities already account for two.
- Inspect 1:1 prints against the actual ordered packages. Check DCN8, ST SOD-123, DBV5/6, TSSOP8, SFH 2704 rear orientation, RGT16 exposed pad, crystal, module variant and antenna placement. Raytac **MDBT42Q-512KV2** uses the chip antenna. Keep its top edge clear in the assembled unit. Fitting a differently coded module needs a new land and antenna review.
- Clean and dry both heads using a process compatible with the optical package. Protect the optical window from flux, solvent damage and adhesives. Check 47 MΩ and 100 MΩ resistors, C0G capacitors and the 4.7 MΩ recovery path. Do not attach a probe to a high-impedance input during normal measurement.

## Wire by pin number

With each PCB viewed from the component side and the antenna on Link pointing up, Eye J1 runs left to right. Link J1, J2 and J3 run top to bottom. Link J4 and J5 run left to right. Sun J1, J2 and J3 run top to bottom. **Check the pin 1 dot** before turning over or rotating a board. Both Eye boards appear reversed when viewed through their detector face.

| Origin | Destination | Pin order starting at 1 |
|---|---|---|
| Tissue Eye J1 | Link J1 marked T | 2.2 V through R1, LIGHT, PPG, GND |
| Ambient Eye J1 | Link J2 marked A | 2.2 V through R2, LIGHT, PPG, GND |
| Link J3 | SWD probe | GND, SWDIO, SWDCLK, P0.21, VTref sense only |
| Loop rear J1 | Link J4 | 1 to AC0, 2 to AC1. Electrically a single winding. |
| Panel | Sun J1 | PV+, GND |
| Lower and upper cells | Sun J2 | GND = lower −, MID = lower + joined to upper −, CAP = upper + |
| Sun J3 | Link J5 | STORE to PVOUT on 1, GND to GND on 2 |

Use individual flexible insulated leads sized for the channels. The full tag CAD assumes 0.38 mm OD for the heads and 0.40 mm OD for power and coil leads. The [harness table](../design/harness.csv) lists geometric centerline lengths in mm. Allow extra for solder joints and bend radius, then shorten. T and R prefixes mean tissue and reference. C means controller tray. The NFC path is sensitive to extra length. Secure it before tuning. Keep sensor leads separate from the Sun switching node. On the PV assembly the wires to the panel and supercapacitors stop at representative terminals. Route to the real tabs after verifying polarity.

## Assemble the clip for an inert sample

<img src="mechanical/exploded.png" width="330" alt="Exploded clip with nylon hardware, hard spacer, optical boards and both covers">

1. Print the [parts](../mechanical/print/) in opaque nonconductive stock, in millimeters. Print two Eye_lid_2x pieces, one Tissue_jaw, one Window_reference_jaw and **one** Gap spacer. Inspect the 16.5 mm pockets, the 2.4 mm screw clearances and the aperture edges. The 0.25 mm nominal placement allowance per side is a trial fit.
2. Solder and test both heads first. Put both rear photodiodes toward +Z, the light source. Orient both cable exits toward −Y. Bond only the PCB perimeter with approximately 0.1 mm insulating film. Add two covers. Keep the cables free at the notches.
3. Center the tissue photodiode under the 5.4 mm lower opening. The opposing 6.6 mm inlet is open. The reference is offset by 21.4 mm beside it. Place an 8 × 8 × 0.2 mm spectrally appropriate neutral-density filter over the reference. Start at optical density 2, then measure and match. Sunlight and a white LED can require different attenuation.
4. Select a 3, 5 or 8 mm fixed gap. Install both nylon M2 screws at x = ±7 mm, y = −14 mm, with nuts on top. Use threaded length gap + 10 mm without the adapter. The flat spacer sets the gap. Avoid over-tightening. Insert a **17 × 19 mm inert sample** from +Y. Model thickness is the chosen gap minus 0.4 mm. Support the assembly on a bench.
5. For a tag mockup, fit the matching 1.6 mm backplate under the lower jaw and use 17 mm threaded length at a 5 mm gap. Use cut-to-length nylon stock if needed. Orient the tray so the chip antenna is at the free end. Hold trays with 0.2 mm nonconductive adhesive over the contact rails. Align as shown in the [NFC](../mechanical/assemblies/Tag_NFC.step) or [PV](../mechanical/assemblies/Tag_PV.step) assembly. The [tag geometry table](../validation/mechanical/tags.csv) gives mounting offsets relative to the tissue aperture. Carrier boards sit on approximately 0.12 mm adhesive. Loop sits on 0.22 mm. Solar storage envelopes use 0.2 mm. Leave the Loop slot, optical openings, SWD pads and antenna clear.
6. Confirm light-tight edges, no wire tension or pinching, access to both supercapacitor terminals, and safe off-board strain relief. Characterize on the bench before any enclosure design. The open holder has no rain, dust, bite or skin-contact qualification.
