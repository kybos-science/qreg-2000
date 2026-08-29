// =====================================================================
// Kybos QREG-2000 — rev B enclosure, ENGINEERING MODEL
//
// A ground-up model, not an evolution of rev A: the case is split on the
// board plane, the seam IS the horizon, the die plateau and the five
// light guides are deleted, and the base — not the lid — is the service
// cover. Rationale: SPEC.md. Board->enclosure contract:
// ../docs/REVB-INTERFACE.md (that file wins on every board number).
//
// ---------------------------------------------------------------------
// COORDINATE CONVENTION
//   MODEL frame: x = 0 WEST outer face, +x east
//                y = 0 SOUTH outer face, +y NORTH
//                z = 0 BOTTOM outer face, +z up
//   BOARD frame: origin at the board's NW corner, +x east (0..96),
//                +y south (0..68), NE corner chamfered 26 x 26.
//   Conversion:  model x = board x + x_off ;  model y = y_datum - board y
//
//   The y AXIS IS FLIPPED and that is deliberate. A pure translation
//   (x east, y south, z up) is a LEFT-HANDED frame — x cross y points
//   down — so every top view renders mirrored and every surface-normal
//   argument is inverted. Rev A flipped y for the same reason. The flip
//   costs one function and buys a right-handed model.
//
// PARTS, all printed support-free. SEVEN, not six -- this list said six and
// omitted the keycap gap coupon until 2026-08-29, while enclosure/README.md,
// the root README.md ("5 printed parts + 2 gauges") and docs/print-profile.md
// all counted seven and the coupon was on a plate in the print document:
//   base     part="base"      floor down on the plate
//   top      part="top"       FACE down on the plate  (part="top_print")
//   cap      part="cap"       collapse keycap, TOP FACE down (part="cap_print")
//   tile     part="tile"      translucent quincunx, pip faces down
//                             (part="tile_print")
//   die      part="die"       the raised die plateau, TOP FACE DOWN
//                             (part="die_print" -- what print-profile.md plates)
//   gauge    part="gauge"     rocker go/no-go plug gauge (a tool, not a part)
//   capgauge part="capgauge"  keycap gap coupon, qreg2000-capgauge.stl
//                             (a tool, not a part; plated with the die)
//
// Fonts: OPENSCAD_FONT_PATH=../brand/fonts
// =====================================================================

// EVERY TARGET THE DISPATCHER ACCEPTS, and it is derived from the dispatcher
// at the foot of this file rather than remembered. The old legend named
// fourteen and the dispatcher accepted twenty-two: `die_print` and `capgauge`
// -- both REQUIRED by docs/print-profile.md -- and `captravel`, which SPEC.md
// says runs in `just gates`, were all missing from it, so a reader following
// this line could not print the die or the coupon and did not know the travel
// gate existed. Corrected 2026-08-29; keep it in step with the `if` chain.
part = "assembly";   // PRINTABLE : base|top|top_print|cap|cap_print|tile
                     //             |tile_print|die|die_print|gauge|capgauge
                     // VIEWS     : assembly|exploded|section|plate|base_lit
                     // GATES     : fitcheck|internal|minclear|captravel
                     //             |probes|manifest
                     // INCLUDE   : none  (suppresses the dispatch entirely)

$fa = 3; $fs = 0.4;
eps = 0.01;

// ---------------------------------------------------------------------
// [0] The three open variables the owner is choosing between
// ---------------------------------------------------------------------
rocker_mode  = "e";      // "e" — EAST wall (SHIPPING);  "sw"|"c"|"se" — south
                         // DECIDED BY THE OWNER, 2026-08-28: "lets do east".
                         // Seat is model y 34.0 (rk_e_y). This is a RULING,
                         // not a designer preference — see SPEC.md 6.3. The
                         // south seats are retained because they are the
                         // fallback if the antenna margin is ever measured
                         // and found wanting, and because keeping them
                         // exercised is what caught the "se" collision.
under_scheme = "cyan";   // "cyan" (cyan floors on black) | "white"
                         //   (white face, black floors) — a filament
                         //   swap either way; affects render colour only
// THE DIE IS ON THE FACE'S TRUE CENTRE, and the board came to it.
// The owner's ruling, 2026-08-27: "if the pcb is preventing the pips from
// being in the center, the pcb needs rearranging". The board did that — and
// it did NOT land on the numbers this file had asked for. RECONCILED
// 2026-08-28: THE ENCLOSURE TAKES THE BOARD'S NUMBERS, and they are read
// out of schematics/qreg.kicad_pcb rather than relayed:
//
//     LED5 (42.0, 29.3)      LED3 (59.0, 29.3)      1206, F.Cu
//              LED4 (50.5, 37.8)                    (also STATUS)
//     LED2 (42.0, 46.3)      LED6 (59.0, 46.3)
//
//   -> pitch 17.00 in BOTH axes, centre (50.50, 37.80).  This file used to
//      carry pitch 15.40 about (48.00, 37.80), which is a different board.
//
// board (50.50, 37.80) is still model (53.70, 39.70), the exact centre of
// the face in both axes — but only at x_off 3.20, which is the board side's
// ask A8 and is granted in [2]. SPEC.md 7.2 has the chain.
// A1' IS NO LONGER DECLINABLE, and that is the 2026-08-28 keycap ruling
// doing it, not a designer preference. The owner chose cap_style="tight"
// ("loove the tight corner one with the cyan dot on it"), and `tight` is
// only square-on-the-corner-diagonal at A1' — see [4b]. So the SHIPPING
// enclosure now DEPENDS on the board taking A1', the flag defaults true,
// and the fallback if the board refuses is cap_style="baseline" (SPEC 7.6).
sw3_prop     = true;     // true  = SW3 at board (86.59,60), ask A1' <- SHIPPING
                         //         REQUIRED by cap_style="tight".
                         // false = SW3 wherever the BOARD file has it.
                         //         AS OF 2026-08-28 THAT IS ALSO (86.59,60):
                         //         A1' LANDED (commit 05b246c), so both
                         //         branches now select the same point and
                         //         this flag changes nothing. Exactly what
                         //         the note at sw3_board below predicted.
                         //         It was (82.5,55) before the move.
// ONE RULE FOR EVERY FLAG IN THIS BLOCK, adopted 2026-08-28 and AMENDED
// the same day. It used to read:
//
//     THE DEFAULTS DESCRIBE THE PRODUCT AS IT CAN BE BUILT TODAY.
//     EVERY OPEN BOARD ASK IS OFF.
//
// The second line is now wrong for exactly one flag and the amendment has
// to be explicit rather than quietly made:
//
//     EVERY *OPEN* BOARD ASK IS OFF. A1' IS NOT OPEN — IT IS APPROVED AND
//     THE SHIPPING FACE NOW REQUIRES IT, SO IT IS ON.
//
// The cost of the amendment was real and it was carried for about four
// hours. Between this flag flipping and A1' landing in qreg.kicad_pcb the
// exported STLs did NOT match a board anyone could order — the keycap
// aperture was 4.09 east and 5.00 south of the switch. The enclosure is
// allowed to be ahead of the board; it is not allowed to be quiet about it,
// so [2] echoes a warning on every run that READS THE BOARD'S OWN ANCHOR
// and compares it, rather than asserting a sentence. A1' landed the same
// day and that warning went quiet by itself. The `just stl` banner made the
// same promise in a hard-coded echo, could not keep it, and has since been
// rewritten to derive the same way — worth knowing, because the difference
// between those two is the whole point: a check goes quiet, a claim does not.
//
// So the renders, the STLs and the gates all show the same object, and none
// of them can flatter the design with a board change nobody has agreed to.
// A render of a button 5 mm from where the board actually has it is not a
// picture of this product. When an ask is granted the flag flips and the
// pictures follow; until then it stays off. rocker_mode="e" is a default
// under the same rule -- it is a DECISION, not an ask, and it needs nothing
// from the board.
// A3 IS ITS OWN FLAG NOW, and that is a correction, not a feature. BZ1's
// position used to ride on sw3_prop — one variable standing for two
// unrelated board asks — so there was no way to model "the button stays and
// the sounder moves", which is precisely the configuration the approved
// west rocker seat needs. Two asks, two flags.
a3_piezo     = false;    // false = BZ1 as built at (32,60)  <- SHIPPING
                         // true  = BZ1 at board (81.5,60), ask A3
// A4 — GRANTED BY THE OWNER 2026-08-28, and the default is STILL false, for
// the same reason sw3_prop's is: a granted ask is not a moved board. The
// difference here is that the false branch no longer carries a literal — it
// reads OCC_ANCHOR, so the day the board actually moves RT1 to (45,37) the
// false branch becomes (45,37) on its own and this flag quietly stops
// mattering. That is what a flag guarding a board ask should do.
a4_rt1       = false;    // false = RT1 where the BOARD says  <- SHIPPING
                         // true  = RT1 at board (45,37), ask A4 (granted)
// A3 IS WITHDRAWN as of the east ruling — the rocker and the sounder are on
// different walls now, so the piezo has no reason to move and the default is
// the board as it actually is. The flag stays because "sw" still cannot be
// built without A3 and the assert still has to be able to say so.

// THE COLLAPSE KEYCAP'S TREATMENT. The keycap is the only part of this
// object anybody touches and it is the only thing on the face that is
// registered to NOTHING: as built its face corner sits 8.10 mm from the
// face's east edge and 9.90 from its south edge (ratio 0.8182), 0.50 mm
// off the wordmark baseline, and 2.86 from the plateau. Every one of those
// is an accident. Each style below names ONE datum and derives the cap's
// face from it -- no style types a keycap dimension.
//
//   asbuilt   the shipping geometry, unchanged. Reference.
//   corner45  datum: the face's SE CORNER. Equal margins east and south,
//             so the cap's corner sits on the corner's true 45 deg
//             diagonal -- the same 45 deg every other facet on this object
//             uses. At the as-built SW3 this costs a PORTRAIT cap
//             (22.0 x 23.6) because SW3 is 0.80 mm nearer the south edge
//             than the east one.
//   baseline  datum: the WORDMARK BASELINE. The cap's south flank lands on
//             bl_lock, so KYBOS, QREG-2000 and the key stand on one line.
//             Needs no board change. Cannot survive A1'.
//   diekey    datum: BOTH, and it only exists at A1'. Square cap, south
//             flank on the STRAPLINE baseline, margins to the face's east
//             and south edges equal to within 0.11 mm. See [4b].
//   tight     diekey with the lockup following the key down, so the cap's
//             edge margin equals the face's own inset (ins_face).
//
// OWNER RULING 2026-08-28: "loove the tight corner one with the cyan dot on
// it". `tight` SHIPS, and it ships with the filled dot, not the ring.
cap_style = "tight";    // asbuilt|corner45|baseline|diekey|tight
// The dot's floor is a 5.05 mm bridge (7.6.1). It is printable and it will
// be matte; that finish is UNVERIFIED until someone prints one, and a matte
// dot against the gloss may be exactly what is wanted. This flag is the
// named fallback if it is not — NOT a substitution to be made in CAD,
// because which one looks right is the owner's call and not visible here.
dot_fallback_ring = false;   // true swaps the filled dot for a 0.90 ring

// The board occupant model, generated from the PCB. Included HERE, above
// [2], because [2] reads rt1/bz1/j3/j4 out of its OCC_ANCHOR table. See
// [12] for what is in it and why.
include <occupants.scad>

// ---------------------------------------------------------------------
// [1] Envelope and the z stack — every term argued in SPEC.md 3
// ---------------------------------------------------------------------
W = 107.4;             // outer width   (mouth constraint is GONE: the
D = 79.4;              // outer depth    case is board + wall + gap only,
                       //                because the board is laid into a
                       //                tray, not threaded through a hole)
r_pl   = 3.0;          // plan corner radius
reveal = 0.6;          // V-reveal each side of the seam = 1.2 mm groove

// --- BOTTOM: rev A's stack, carried number-for-number ------------------
// This is the thing that made rev A read as equipment, and deleting it for
// 3.16 mm of z was the wrong trade. Restored exactly: a foot inset 2.9,
// a 45 deg flare to a 0.26 mm step land at inset 1.1, then 45 deg out to
// full width at 3.16. The step land stays body-dark (the "dark step
// reveal") — cyan there would draw a closed rectangle round the object.
ins_foot = 2.9;
ins_land = 1.1;
bev_lo_2 = 0.26;                       // step land height
bev_lo_1 = ins_foot - ins_land;        // 1.80, held at 45 deg
band_lo  = ins_foot + bev_lo_2;        // 3.16 — straight wall starts here

// --- TOP: the face comes OUT. A stepped, proud deck. -------------------
// Read from the top down: the face's own 45 deg bevel, a brim, then an
// undercut into a neck, then a 45 deg flare onto the body. From the side
// the face is a raised deck floating on a shadow gap — 90s console, not
// a flat plate with a seam. Every facet is exactly 45 deg, so the shell
// still prints FACE DOWN with no support: going up from the bed the part
// only ever widens at 45 or narrows.
ins_face = 2.6;        // face top edge   -> face canvas W-5.2 x D-5.2
ins_brim = 1.2;        // widest point of the deck
ins_neck = 2.6;        // the shadow under the brim
deck_bev = ins_face - ins_brim;        // 1.40  face bevel
deck_bl  = 0.40;                       // brim land
deck_und = ins_neck - ins_brim;        // 1.40  undercut
deck_nl  = 0.50;                       // neck land
deck_fl  = ins_neck;                   // 2.60  flare onto the body, 45 deg
deck_h   = deck_bev+deck_bl+deck_und+deck_nl+deck_fl;   // 6.30

wall    = 1.6;         // all four walls. 4 perimeters @ 0.4, and it puts
                       // the rocker panel mid-range of its datasheet
                       // 1.25-2.00 band instead of at the 2.00 maximum.
floor_t = 1.6;
bay_h   = 11.10;       // set by rev A's bevel: the rocker cut-out may not
                       // start below band_lo (3.16) or the bezel lands on
                       // a 45 deg face, and the cut-out is 9.05 tall with
                       // its top at the seam. 3.16 + 9.05 + 0.40 - 1.60.
board_t = 1.55;
head_h  = 8.75;        // mated JST 5.75 + 3.00 wire dressing. The extra
                       // 1.50 over the interface doc's budget is what puts
                       // the seam on the 49-51 % horizon once the deck is
                       // paid for, and it lands on the one clearance rev A
                       // actually failed (0.10 mm over the mated plugs).
face_t  = 1.6;         // NOT 1.2 — a 1.2 mm plate over a 101 mm span is a
                       // drum. +0.4 on H, bought back four times over.

z_seam      = floor_t + bay_h - 0.40;      // 12.30  PARTING PLANE
z_board_bot = floor_t + bay_h;             // 12.70
z_board_top = z_board_bot + board_t;       // 14.25
z_face_in   = z_board_top + head_h;        // 23.00
H           = z_face_in + face_t;          // 24.60
band_hi     = H - deck_h;                  // 18.30  straight wall ends
cav_neck    = ins_neck + wall;             // 4.20   cavity inset under the
                                           //        deck's neck
// seam / H = 0.5000 exactly -> the brand's 49->51 % chrome horizon, built.

// ---------------------------------------------------------------------
// [2] Board in the case
// ---------------------------------------------------------------------
board_w = 96; board_d = 68; ch = 26;       // NE chamfer legs
gap_n = 0.30;                              // FROZEN, set by the receptacle
// THE TWO NUMBERS THE WHOLE FACE HANGS ON, READ FROM THE BOARD FILE.
// Verified 2026-08-28 against the LED5/3/4/2/6 footprint origins in
// schematics/qreg.kicad_pcb (see [0]) and against REVB-INTERFACE.md 3 —
// which agree. The plateau that covers them is RE-DERIVED from the brand
// mark at this pitch in [4]; it is not the old 30 mm plateau rescaled.
pip_p = 17.00;                             // quincunx pitch, from the board
pip_c = [50.50, 37.80];                    // board frame -> model (53.7, 39.7)
// x_off IS NOT A FREE NUMBER and it is not "the board, centred". It is
// whatever puts the board's quincunx centre on the face's centre:
//
//     x_off = W/2 - pip_c[0] = 53.70 - 50.50 = 3.20
//
// This is board-side ask A8, granted. It spends the west gap (4.10 -> 1.60)
// and buys the east one (4.10 -> 6.60). That is the right way round twice
// over: the west wall has no aperture, no port and no antenna behind it,
// while the east gap is the radiator's side — U1's air to the east wall
// goes 8.66 -> 11.16 mm against a 3.0 mm dielectric target. A centred BOARD
// was never a requirement of anything; a centred DIE is the product.
// The 1.60 mm west gap is still 5x the north gap the USB port pins at 0.30.
x_off   = W/2 - pip_c[0];                  // 3.20  (was 5.70, board-centred)
y_datum = D - wall - gap_n;                // 77.50 = board y 0, NORTH edge
function bx(x) = x + x_off;
function by(y) = y_datum - y;

// Board features, board frame, all from ../docs/REVB-INTERFACE.md 3
H1 = [3,3]; H2 = [3,65]; H3 = [93,32]; H4 = [93,65]; H5 = [63,4.5];
// FEASIBILITY FINDING. H4 (93,65) is 10.5 mm from the collapse switch, so
// its lid pillar (OD 5.6, model x 95.90..101.50) lands exactly where a
// corner keycap has to go: any cap wider than ~13 mm eats the face area
// the pillar has to bond to. The interface doc's "a 13 mm cap is available"
// is that same collision, seen from the board side.
//
// So the south-east closure screw comes OFF the board. The case corner
// has a 6.6 x 7.9 mm triangle outside the board outline (board SE corner
// is model (99.2, 9.5) at x_off 3.20 — it was 3.3 x 7.9 at x_off 5.70, so
// A8 made this post roomier, not tighter; the cavity corner is (105.8,
// 1.6)) and a post
// there merges into the corner walls, which makes it stronger, not weaker.
// H4 keeps a plain support boss in the BASE — the board still lands on it,
// it just does not carry a screw or a pillar through the face.
se_post = [104.0, 3.4];                    // MODEL frame, outside the board
holes3  = [H1,H2,H3];                      // closure, through the board
holes4  = [H1,H2,H3,H4];                   // base support bosses
post_nm = [70,20];                         // NON-METALLIC support post
tp8 = [30,3]; tp9 = [4,32];                // shield GND anchors
// Shield foil east edge. 39.50, RE-FROZEN ON THE BOARD SIDE 2026-08-28
// (REVB-INTERFACE.md 3): sanctuary east 38.00 + 1.50 of foil overlap.
// The chain the enclosure cares about still closes, and closes on the
// board's number rather than on this file's: the west pip apertures reach
// board x 42.00 - pip_d/2 = 40.30, and an aperture may not open onto the
// foil because THE SHIELD MAY NOT HAVE A HOLE, so there is 0.80 mm of clear
// board between the foil edge and the aperture edge. This file carried
// 37.50, which was computed against a sanctuary east of 36.30 that nobody
// approved; it was 47.0 when the die sat at board x 59.
foil_e = 39.50;
foil = [1.5,1.5,foil_e,41.5];              // foil patch, board frame
pips  = [[pip_c[0]-pip_p/2, pip_c[1]-pip_p/2],
         [pip_c[0]+pip_p/2, pip_c[1]-pip_p/2],
         [pip_c[0],         pip_c[1]      ],
         [pip_c[0]-pip_p/2, pip_c[1]+pip_p/2],
         [pip_c[0]+pip_p/2, pip_c[1]+pip_p/2]];
// SOUTH-EAST CORNER, where rev A had it. sw3_prop moves it 5 mm SOUTH and
// nothing else: at the routed (82.5, 55) the keycap sits 9.9 mm off the
// face's south edge and reads as "south-east region"; at (82.5, 60) it is
// 4.9 mm off, which is rev A's corner at the new size. 60.25 is the hard
// limit — the Choc's F.Fab is +7.75 mm and the board edge is at y 68.
// A1' — APPROVED BY THE OWNER 2026-08-28, in the combined form and only in
// that form: "the button moved is fine if its also moved east, the
// proportion from the edge is what matters". A pure 5 mm south move is
// DECLINED, because it changes the proportion.
//
// The invariant is the keycap's relationship to the FACE's south-east
// corner, which is what he is looking at — not the board datum. On the face
// canvas (x 2.6..104.8, y 2.6..76.8) the 22.0 x 20.0 keycap as built leaves
// 8.10 mm to the east edge and 9.90 to the south:  ratio 0.8182.
//
// Hold that ratio while the south gap goes 9.90 -> 4.90 (the 5 mm move):
//     k = 4.90 / 9.90 = 0.4949      east gap = 8.10 x k = 4.009
//     east component = 8.10 - 4.009 = 4.091
// so the key slides along the diagonal out of the face's SE corner at an
// unchanged 50.71 deg, which is the geometric statement of what he asked
// for. New gaps 4.009 / 4.900, ratio 0.8182 — identical to four places.
// THE FALSE BRANCH READS THE BOARD, the same correction A4 got: a literal
// here is a second source of truth and it is the channel a silent board
// move walks through. The day qreg.kicad_pcb moves SW3 to (86.59,60), the
// delta below goes to zero and sw3_prop quietly stops mattering.
sw3_a1    = [86.59, 60.00];                // A1', approved and now REQUIRED
sw3_board = occ_anchor("SW3");             // where the PCB has it TODAY
sw3   = sw3_prop ? sw3_a1 : sw3_board;     // collapse keyswitch, Kailh Choc
// A1' is a rigid translation of one footprint at unchanged orientation, so
// the OCCUPANT MODEL CAN TAKE IT TOO — and it must, or the gates are a
// false pass: with the aperture, the guide skirt and the reaction post all
// moved and SW3's body left where the board has it, fitcheck checks the new
// furniture against bare laminate and proves nothing about the switch. [11]
// applies this shift to every SW3 body and solder joint, BY NAME.
sw3_shift = [sw3[0] - sw3_board[0], sw3[1] - sw3_board[1]];   // board frame
a1_landed = abs(sw3_shift[0]) < 0.005 && abs(sw3_shift[1]) < 0.005;
// STANDING WARNING, not a comment and not an assert. Not a comment because
// the last three weeks proved comments do not stop this; not an assert
// because the enclosure is legitimately ahead of the board here and an
// assert would make the repo unbuildable until someone else edits a file.
// It fires on EVERY run, including every render, which is the intent.
if (sw3_prop && !a1_landed)
  echo(str("WARNING: THE ENCLOSURE IS AHEAD OF THE BOARD. cap_style=\"",
       cap_style, "\" requires board ask A1' (SW3 -> ", sw3_a1[0], ",",
       sw3_a1[1], ") and qreg.kicad_pcb still has SW3 at ", sw3_board[0],
       ",", sw3_board[1], ". These STLs will NOT fit a board ordered today: ",
       "the keycap aperture is ", sw3_shift[0], " east and ", sw3_shift[1],
       " south of the switch. Move SW3, run `just occupants`, and this line ",
       "disappears on its own. To build the board as it is, use ",
       "cap_style=\"baseline\" -D sw3_prop=false (SPEC 7.6)."));
usb_x = 53;                                // J2 centreline, board frame
j3    = occ_anchor("J3"); j4_built = occ_anchor("J4");
// A4 -- GRANTED BY THE OWNER 2026-08-28. RT1 moves to board (45, 37) so the
// thermal pad presses the MIDDLE of the cell rather than near its edge. The
// 2026-08-28 bay re-layout moved the pocket 8 west and 3 north, which took
// the pad's south margin inside the pocket from 4.00 mm to 1.00; A4 takes it
// to 9.00. The false branch READS THE BOARD, so when the board actually
// moves RT1 this flag becomes a no-op instead of a second source of truth.
rt1   = a4_rt1 ? [45,37] : occ_anchor("RT1");   // thermistor, BACK side
// Piezo BZ1, BACK side. Murata PKLCS1212E4001-R1, 12.0 x 12.0 x 3.0 mm SMD,
// PASSIVE piezoelectric (externally driven), 4 kHz. Sourced 2026-08-27.
// The part had to grow from the Ø9 the floorplan assumed: every Ø9 sounder
// on the market is ELECTROMAGNETIC — a coil and a permanent magnet — which
// is the wrong physics twice over beside an avalanche front end whose only
// inductor was deleted for magnetic reasons, and inside a case whose
// antenna keep-out is written in terms of metal. 12 mm is the floor for a
// passive piezo element. Position PROVISIONAL, part is not.
// The sounder goes to the OPPOSITE end of the south wall from the rocker.
// Rendering the three rocker seats found the conflict: at rocker_mode="se"
// a vent fixed at board x 81.5 puts four holes straight through the rocker
// bezel. Two events at the two ends of a 107 mm wall is also the better
// elevation — which is one more argument for the "sw" seat, where the
// sounder lands east and the split is natural.
bz1    = a3_piezo ? [81.5,60] : occ_anchor("BZ1");
bz_sz  = [12.0, 12.0, 3.0];

// Cell pocket, board frame. Chosen against four constraints at once:
// covers RT1, clears the rocker's 15.1 mm intrusion, clears the key's
// reaction post, and its worst corner is 15.9 mm... see SPEC.md 8.
// CELL POCKET, RE-LAID-OUT 2026-08-28. Was (18, 20); the pocket moved
// 8.00 mm WEST and 3.00 mm NORTH, same 50 x 34 x 8.0 — no capacity spent.
// It is one move solving four things at once, which is why it was not done
// as four patches:
//   WEST 8.00  takes the pocket off the Ø4 support column (was tangent even
//              at Ø4, 4.02 mm³ of interference at the Ø5 actually drawn) and
//              buys cell-to-radiator 15.90 -> 20.61 mm, which is the free
//              distance the owner asked to be taken and not paid for.
//   NORTH 3.00 opens 1.10 mm between the piezo collar's north wall (25.40)
//              and the pocket's south edge (26.50), deleting the 209.92 mm³
//              collar-in-cell interference; and takes the cell rib's south
//              face to 24.30, which is 0.80 clear of the piezo body (the
//              15.00 mm³ interference) and 0.50 clear of the acoustic void.
// WHAT IT COSTS, stated because it is a real regression: the RT1 thermal
// pad's south margin inside the pocket goes 4.00 -> 1.00 mm. The pad is
// still wholly over the cell, but it presses nearer its edge. Ask A4 (RT1 ->
// board (45,37)) restores it to 9.00 and is now worth more than it was.
cell_x0 = 10; cell_y0 = 17; cell_w = 50; cell_d = 34; cell_t = 8.0;
pad_t   = 2.5;                             // thermal gap pad over RT1
// The bay grew to 11.10 for the rocker, so an 8.0 mm cell now sits 3.10 mm
// below the board and the pad would never touch it. A printed plinth under
// the pocket keeps the gap at 1.60 whatever cell is fitted, so the pad
// always works at ~36 % compression. One number follows cell_t.
cell_lift = bay_h - cell_t - 1.60;

// ---------------------------------------------------------------------
// [3] Rocker — RS601HL, panel-mounted, wired to J4.
// EVERY NUMBER FROM docs/datasheets/RS601HL-rocker.pdf, drawing
// RS601HL-1010011BB, dated 2015.12.22. Transcribed here so a reviewer can
// check it against the drawing in ten seconds:
//   bezel            15.00 x 10.50, standing 1.50 proud of the panel face
//   body             13.70 (+0/-0.1) x 9.00 (+0/-0.2), 10.20 deep
//   terminals        3 off, 0.40 +-0.03 thick x 3.70 +-0.10, 6.50 long,
//                    5.00 pitch, 13.20 across  (only 2 are used)
//   TOTAL behind the bezel face = 10.20 + 6.50 = 16.70
//   panel cut-out    panel 0.70-1.25 -> 13.50-13.60 x 9.00-9.10
//                    panel 1.25-2.00 -> 13.60-13.70 x 9.00-9.10
//   terminal strength >= 40 N ; 10 000 cycles
// The repo previously said "8.8 tall, ~12 mm intrusion" and "body 10.20 +
// terminals 5.00 = 15.20". 5.00 is the terminal PITCH. See SPEC.md 9.
rk_bez   = [15.00, 10.50]; rk_bez_t = 1.50;
// Occupant uses the datasheet MINIMUM body width (13.70 +0/-0.1). At the
// maximum the body is 0.05 mm per side into a 13.65 cut-out: a designed
// light interference — which is how a snap-in rocker retains — and modelling
// the maximum would paint that as a gate failure on every run.
rk_body  = [13.60,  9.00]; rk_body_d = 10.20;
rk_term  = [ 0.40,  3.70]; rk_term_l =  6.50; rk_term_pitch = 5.00;
rk_cut   = [13.65,  9.05];   // TARGET, and what the model carries: this is
rk_cut_model_x = 13.65;      // the FINISHED dimension. The undersize is a
                             // manufacturing instruction (slicer XY hole
                             // compensation, or ream to the printed gauge),
                             // not a design intent, so it lives in the print
                             // brief and not in the geometry. The
                             // 9.05 short axis is a Z dimension here (a
                             // hole in a vertical wall, printed floor-down)
                             // and is trusted; 13.65 is an XY hole at +-0.2
                             // and is not.
// ---------------------------------------------------------------------
// THE ROCKER CAN NOW SIT ON THE EAST WALL, and it is a wall, not an x.
//
// Everything below used to assume the south wall and a single coordinate
// rk_x. It is now (wall, position-along-that-wall), and every piece of
// rocker geometry — the cut-out, the retention buttress, the plug notch,
// the occupant and its disconnect cradle — is written ONCE in a local frame
// and placed by rk_place(). Local frame: +x along the wall, +y INTO the
// case from the outer face, z = model z. That is exactly the frame the
// south-wall code was already written in, so nothing had to be re-derived.
//
// WHY THE EAST SEAT IS AT y 34.0 AND NOT "TOWARDS THE SOUTH", WHICH IS
// WHERE IT WAS ASKED FOR. The rocker needs 16.70 mm behind the panel face
// and the east gap is only 6.60 mm wide, so the intrusion goes UNDER the
// board — the same trick as the west — and it then has to miss the bay
// furniture in the band model x 89.10..105.80. The south end of that band
// is full:
//
//     se_post   Ø6.6 at (104.00, 3.40)   blocks y 1.60..6.70
//     H4 boss   Ø6.6 at ( 96.20,12.50)   blocks y 9.20..15.80
//     SW3 post  Ø7.0 at ( 85.70,22.50)   blocks y 19.00..26.00 (terminals
//                                        only, and by 0.10 mm of x)
//     H3 boss   Ø6.6 at ( 96.20,45.50)   blocks y 42.20..48.80
//
// The gap between se_post and H4 is 2.50 mm and between H4 and the SW3
// post is 3.20; the body is 13.60. So the southernmost seat that clears
// everything is y 32.60, and the northernmost that clears H3 is 35.40.
// 34.00 is the middle of that 2.80 mm window: 1.40 mm to the reaction post
// on one side and 1.40 to H3's boss on the other.
rk_e_y = 34.0;                 // EAST seat, model y. Window is 32.6..35.4.
rk_wall = rocker_mode == "e" ? "e" : "s";
// Rocker CENTRE, model x. The "se" seat is the one that has to be watched,
// because it is the seat the GATES run, and it is measured against H4's
// boss — rev A's F6 defect (rocker against a boss) reappearing in a new
// case. THE OLD 87.0 IS NOW A COLLISION: x_off moved the board 2.50 mm
// west, so H4's boss moved with it, from model x 92.9-99.5 (it was
// 95.4-102.0) while the rocker body at 87.0 reaches 93.85. Re-derived:
//
//   rk_x(se) <= bx(93) - boss_od/2 - rk_body[0]/2 - 1.0
//             = 96.20 - 3.30 - 6.80 - 1.00 = 85.10        -> 85.0
//
// which leaves 1.05 mm of air between the switch body and the boss. This
// is exactly the failure the previous number was written to prevent, and
// it came back the moment x_off changed. Caught by arithmetic, again,
// rather than by a printed part.
rk_x = rocker_mode == "sw" ? 27.0 : rocker_mode == "c" ? 53.7 : 85.0;
rk_u = rk_wall == "e" ? rk_e_y : rk_x;     // position ALONG the chosen wall
// local (0,0,0) = the wall's OUTER face, on the rocker's centreline.
// +x runs along the wall, +y runs INTO the case, z is model z.
module rk_place()
  if (rk_wall == "e") translate([W, rk_u, 0]) rotate([0,0,90]) children();
  else                translate([rk_u, 0, 0]) children();
rk_z1 = z_seam;                            // cut-out TOP == the seam, so
rk_z0 = rk_z1 - rk_cut[1];                 // it is a notch roofed by the
                                           // top shell: no bridge to print,
                                           // and closing the case captures
                                           // the switch.
rk_cz    = (rk_z0 + rk_z1)/2;              // rocker body centreline
rk_lip_h = 2.15;                           // stop block behind the body

// piezo vent sits at the far end of the same wall from the rocker
vent_x  = bx(bz1[0]);          // the vent is where the sounder is, always
vent_d  = 2.5; vent_n = 4; vent_pitch = 4.5;
vent_lo = vent_x - ((vent_n-1)/2)*vent_pitch - vent_d/2;
vent_hi = vent_x + ((vent_n-1)/2)*vent_pitch + vent_d/2;

// TWO EVENTS, ONE WALL, AND THE MODEL NOW REFUSES TO DRAW THEM ON TOP OF
// EACH OTHER. The rocker seat and the sounder position are chosen in two
// different places by two different variables, and one combination of them
// puts vent holes straight through the rocker's aperture:
//
//   sw3_prop=false (the board as built, BZ1 at board 32) with the owner's
//   approved rocker_mode="sw"  ->  vent 27.2..43.2 across a cut-out at
//   20.175..33.825. Two of the four holes are inside the switch opening.
//
// It renders without complaint and it prints as a hole in a hole. It is
// also older than the die reconciliation — at x_off 5.70 the same pair
// overlapped by 4.1 mm — and no gate saw it, because `just gates` runs the
// "se" seat and every render but face-asbuilt runs sw3_prop=true.
//
// So the enclosure's approved configuration DEPENDS ON BOARD ASK A3 (move
// BZ1 to board 81.5, SPEC.md 8). Until A3 lands, the rocker cannot sit at
// the west. Stated as an assert rather than as a comment, because a comment
// is what this was for the last three weeks.
assert(rk_wall != "s" ||
       vent_hi < rk_x - rk_bez[0]/2 - 1.5 || vent_lo > rk_x + rk_bez[0]/2 + 1.5,
  str("SOUTH WALL CONFLICT — the piezo vent laps the rocker. Vent x ",
      vent_lo, "..", vent_hi, " against a bezel at ", rk_x - rk_bez[0]/2,
      "..", rk_x + rk_bez[0]/2, ", from BZ1 at board ", bz1,
      " and rocker_mode=\"", rocker_mode, "\". The two events belong at the",
      " two ends of a 107 mm wall. Either the board takes ask A3 (BZ1 ->",
      " board 81.5) or the rocker leaves this seat. SPEC.md 8 A3."));

// A1' RETIRES THE "se" FALLBACK SEAT, and the model refuses to draw it
// rather than reporting two collision volumes and leaving someone to work
// out which. Found by the gate on 2026-08-28 the moment sw3_prop became the
// shipping default: a south-wall rocker needs 16.70 mm of intrusion
// (body 10.20 + terminals 6.50) and A1' brings the collapse key's Ø7.0
// reaction post south to model y 17.50, so its south face lands at 14.00 —
// 2.70 mm INSIDE the terminal band. At the as-built SW3 the same post sat
// at 22.50 and cleared the intrusion by 2.30 mm. This is a genuine cost of
// A1' and it is recorded as one (SPEC 6.5, 6.3): the SHIPPING seat is
// "e" and is untouched, "sw" and "c" are untouched, and "se" is the one
// south seat A1' takes away.
rk_s_reach = rk_body_d + rk_term_l;                 // 16.70 behind the face
assert(rk_wall != "s"
       || by(sw3[1]) - 3.5 >= rk_s_reach
       || abs(bx(sw3[0]) - rk_x) >= 3.5 + rk_body[0]/2,
  str("SOUTH SEAT CONFLICT — the collapse key's reaction post is inside the ",
      "rocker's intrusion. Post Ø7.0 at model (", bx(sw3[0]), ", ",
      by(sw3[1]), ") reaches south to ", by(sw3[1]) - 3.5,
      "; a south-wall rocker at x ", rk_x, " occupies y 0..", rk_s_reach,
      " across x ", rk_x - rk_body[0]/2, "..", rk_x + rk_body[0]/2, ". ",
      "This is what board ask A1' costs: at SW3 (82.5,55) the post cleared ",
      "by 2.30 mm, at (86.59,60) it laps by 2.70. The shipping seat is the ",
      "EAST wall and is unaffected. SPEC.md 6.5."));

// ---------------------------------------------------------------------
// [4] Face composition
// The whole face sits on ONE four-line horizontal grid, and every line of
// that grid is a real object: the die's north row, its centre, its south
// row, and the collapse key's centre. Nothing is placed by eye.
// ---------------------------------------------------------------------
// PIP APERTURE. DELIBERATELY NOT RESCALED WITH THE PITCH, and this is the
// one number in the die that the mark does not set. The mark sets what you
// SEE (the crown, below); 3.40 is a bore, and growing it with the pitch
// would have spent two margins for nothing: the aperture's clearance to the
// shield foil (0.80 mm, and the board side declared that number) and the
// optical margin, which gets worse as the hole gets wider. Held at 3.40.
pip_d    = 3.4;        // pip aperture through face AND plateau

// ---- THE DIE PLATEAU. It comes back, and it is a separate part. -------
// The owner asked for "a beveled protrusion from the middle ... with some
// volume, so the leds feel like they're coming out". He is right that the
// flat version reads as five printed circles.
//
// It CANNOT be integral to the top shell, and the arithmetic is short: the
// shell prints FACE DOWN because the face's inner plane is the ceiling over
// a 102 x 74 mm cavity and nothing else can be the bed. Face down, the
// face's OUTER surface is the bed plane. A plateau proud of it would put
// only its own 33.08 x 33.08 top face on the bed and leave the whole face
// field hanging 2.0 mm up on a 36.28 mm unsupported ledge on all four
// sides — a horizontal overhang, not a 45 deg one. That is
// what made rev A's one-piece lid unprintable and it is what KYB-26 was
// opened to solve. KYB-26's answer stands: the die is its own part.
//
// As a part it prints TOP FACE DOWN — the one surface that must be perfect
// is a bed surface — and going up from the bed it only ever widens at 45.
// It costs one part, ~0.15 EUR of filament and one press-together step; it
// buys the object's whole identity. Nothing is glued.
// TWO facets, not one, and the riser is the important one. A bevel that
// dies straight into the face gives a soft, ambiguous edge; a 0.40 mm
// VERTICAL riser under it gives a hard dark line all the way round, which
// is what makes the plateau read as an object sitting on the face rather
// than a swelling of it. Same trick as the deck's own neck, one order of
// magnitude down. Total 2.00 mm proud — the plateau is the highest thing
// on the object, above the 1.20 mm keycap, which is correct: it is the
// product.
plat_riser = 0.40;     // vertical, at the face
plat_bev   = 1.60;     // 45 deg, above it
plat_h   = plat_riser + plat_bev;    // 2.00 proud of the face

// ---- THE PLATEAU IS THE BRAND MARK, RE-DERIVED AT THE BOARD'S PITCH ----
// brand/kybos-mark-mono.svg is a 144-unit die face: rect 144 x 144 rx 26,
// four Ø22 pips on a 74 pitch. Read out of the file, not remembered.
// The plateau is that mark, at whatever size makes the mark's pitch equal
// the BOARD's pitch. Everything else follows from the same four ratios, so
// when the board moved the pitch 15.40 -> 17.00 the plateau grew with the
// pips and the margins stayed proportionally right. NOTHING HERE IS A
// SCALED COPY OF THE 30 mm GEOMETRY -- it is the mark, re-solved:
//
//     ratio                mark/144    x plat_top   was (at 15.40)
//     pitch / face          0.51389      17.00        15.40
//     face  = pitch/0.51389              33.08        30.00
//     pip Ø / face          0.15278       5.05         4.60
//     corner r / face       0.18056       5.97         5.40
//     pip edge -> face edge 0.16667       5.51         5.00
//
// One deliberate departure from the mark, recorded so it is a decision and
// not an oversight: the mark's CENTRE element is a Ø15 dot inside two
// orbiting ellipses, not a fifth Ø22 pip. The plateau gives all five pips
// the same crown. Making the centre smaller is arguable — board-side it is
// LED4, the STATUS LED, doing double duty — and it is left open in SPEC 11.
mark_face = 144; mark_pitch = 74; mark_pip = 22; mark_r = 26;
plat_top = pip_p * mark_face / mark_pitch;        // 33.08 top face, square
plat_r   = plat_top * mark_r   / mark_face;       //  5.97 corner radius
mark_pip_d = plat_top * mark_pip / mark_face;     //  5.05 the mark's pip
// 33.08 x 33.08 top face, 36.28 at the riser. What it has to live between,
// all recomputed at the new size and at x_off 3.20:
//   EAST   the keycap. Its face is 22.0 wide about model 85.70, so its west
//          flank is 74.70; the plateau base reaches 71.84 -> 2.86 clear.
//          Tighter than the 5.90 it had, because the keycap came west with
//          the board while the die stayed on the face centre. Still wider
//          than the 2.60 the nameplate rule was already accepted at.
//   SOUTH  the face's horizon rule, which MOVES for this — see hz_y.
//   NORTH  the Greek inscription's baseline at 70.0; base reaches 57.84.
//   CANVAS 36.28 on a 102.2 x 74.2 face = 35 % of the canvas width (was
//          32 %, rev A 27 %). The die is the product and it is allowed to
//          get bigger when the board says the pips are further apart.
plat_base = plat_top + 2*plat_bev;                 // 36.28 at the riser top
// pip crown: the pip does not stop at the plateau, it stands 0.4 proud of
// it with a 45 deg skirt, so each pip is a small chamfered object rather
// than a hole with light behind it. Printed boss-down on the tile, every
// facet is either a bed surface or a 45 deg widening.
pip_crown_d = mark_pip_d;   // 5.05 — the mark's own pip, at the new size
pip_crown_h = 0.40;         // how far the crown stands proud of the plateau
pip_cs      = (pip_crown_d - pip_d)/2;             // 0.83, the countersink
// THE CROWN'S TOP FACE IS DERIVED, AND IT USED TO BE A NEGATIVE NUMBER.
// The old profile was "flare to pip_crown_d, then a land of
// pip_crown_h - pip_cs, then a 45 deg return to pip_d". With crown 4.60 and
// bore 3.40 the countersink is 0.60, not the 0.40 the comment claimed, so
// that land was -0.20 mm: OpenSCAD silently drops a negative-height
// cylinder and the tile's crown shipped with a gap in it. Repo error #18.
// Replaced by a profile that cannot go negative: the crown is a truncated
// cone, 45 deg over its whole proud height, so its top face follows from
// how far it stands out and nothing has to be typed twice.
pip_top_d   = pip_crown_d - 2*pip_crown_h;         // 4.25, the lit face
// OPTICAL ISOLATION. The plateau's extra depth is still what buys it, and
// the model this file used to quote was wrong in two ways that both
// flattered it. Repo error #19, corrected here:
//   (a) L is NOT face_t + plat_h. The countersink opens the top of the bore
//       out again, so the parallel-walled length is face_t + plat_h - pip_cs
//       = 1.60 + 2.00 - 0.83 = 2.77, not 3.60.
//   (b) the nearest neighbour of the CENTRE pip is a corner pip at p/sqrt2
//       = 12.02 mm, not a pip at the full pitch. The old table compared
//       against 17.00 (or 15.40) and never looked at the diagonal.
// Honestly, then, with accepts = atan(pip_d/L) and arrives = atan(s/head_h):
//
//   pitch 15.40  plateau  L 3.00  accepts 48.6   diagonal 10.89 -> 51.2  by 2.6
//   pitch 17.00  plateau  L 2.77  accepts 50.8   diagonal 12.02 -> 54.0  by 3.2
//   pitch 17.00  FLAT     L 1.60  accepts 64.8   diagonal 12.02 -> 54.0  LEAKS
//
// So the board's wider pitch made this BETTER, not worse — 3.2 deg of
// margin where 15.40 had 2.6 — and the plateau is still the whole reason
// there is any margin at all. Still no wells, no sleeves, no light guides.
// What this model does NOT cover is the tile: it is ONE translucent part
// whose diagonal web arms physically join all five pips, and that is a
// conduction path no aperture geometry can close. Open in SPEC 11.
// The plateau's four snap legs, plateau-local. Proportional to the plateau
// like everything else on it, so they cannot drift out of their clearances
// when the pitch moves: at plat_top 33.08 they land at (+-5.51, +-13.78).
// Clear of the tile's diagonal web arms by 2.85 mm, of the nearest pip
// crown by 1.64, and of the shield foil's east edge (model 42.70) by 4.69
// — and 15.28 < 16.54, so each leg is still under the flat top face and
// not under the bevel. All four checked by the minclear gate, none by eye.
leg_u = plat_top/30;
plat_legs = [[-5*leg_u,-12.5*leg_u],[5*leg_u,-12.5*leg_u],
             [-5*leg_u, 12.5*leg_u],[5*leg_u, 12.5*leg_u]];
plat_leg  = [1.60, 3.00];      // leg section
plat_leg_l = 3.20;             // through the 1.6 face + 1.6 of engagement
plat_barb = 0.55;
cap_sz   = [20, 18];   // collapse keycap (printed), up from the stock
cap_gap  = 0.35;       // THE SLIDING GAP, per side. See [4c].
cap_prd  = 1.2;        // proud of the face

// ---- [4c] THE KAILH CHOC v1, AS THE CAP HAS TO MEET IT ---------------
// Rev A's PTS645SM43 tact switch is gone and every number went with it.
// There is NO Choc drawing in docs/datasheets/ (SPEC 9 #29 says so), so
// these are the part's published figures, labelled as that and not as a
// datasheet citation:
//
//   housing      5.00 mm above the PCB
//   stem         3.00 mm proud of the housing
//   travel       3.00 mm, the stem flush with the housing at bottom-out
//   actuation    1.50 mm
//   keycap mount TWO POSTS, 1.20 x 3.00 each, on 5.70 mm centres
//
// THE CAP CARRIED AN MX CRUCIFORM -- two crossing 3.10 x 1.30 slots -- in
// a 6.50 mm pocket. That is the wrong mount for this switch, and the right
// one does not even fit the pocket it was cut in: the post pair spans
// 5.70 + 1.20 = 6.90 mm across a 6.50 mm socket. The keycap could not have
// been pushed onto the switch. SPEC 9 #39.
choc_h      = 5.00;
choc_stem_h = 3.00;
choc_trav   = 3.00;
choc_act    = 1.50;
choc_post   = [1.20, 3.00];              // ONE post: [along pitch, across]
choc_pitch  = 5.70;                      // post centres
choc_top    = z_board_top + choc_h;      // 19.25  housing top
choc_stem_z = choc_top + choc_stem_h;    // 22.25  stem top, AT REST

// ---- THE PLUG. Owner ruling 2026-08-29: "plug is better, decided." ---
// The cap is the size of its aperture and slides inside it, instead of
// overhanging it as a top hat. That makes THE APERTURE WALL THE BEARING,
// which is the whole reason the plug works here: a top hat would have had
// to stand 4.50 mm proud to have anywhere to travel, and the bearing would
// have been a stalk in mid-air.
cap_wall   = 1.20;     // plug side wall. Hollow: a solid 24.6 sq x 4.8 slug
cap_skin   = 1.20;     // top skin, and cut_cyan 0.60 leaves 0.60 under it
cap_stem_fit = 0.10;   // added to BOTH plan dimensions of each stem pocket
cap_stem_eng = 2.20;   // of the post's 3.00 that the cap grips
cap_boss_w = 0.70;     // wall round the stem pockets
cap_bot    = 21.00;    // the plug's underside, and it is DERIVED-CHECKED
                       //   below against the travel, not chosen freely
cap_guide_z0 = 20.60;  // guide collar bottom (was 21.40)
cap_boss_z0  = choc_stem_z - cap_stem_eng;          // 20.05
cap_boss     = [choc_pitch + choc_post[0] + 2*cap_boss_w,
                choc_post[1] + 2*cap_boss_w];       // 8.30 x 4.40
tile_web = 0.8;        // translucent quincunx tile: web thickness
tile_arm = 5.0;        // web arm width
// ---- THE CROSSTALK BARRIER. Owner ruling 2026-08-28: "yes, do the
// grooved tile". The web joins all five pips in one 0.8 mm PETG slab, and
// a slab is a planar waveguide: light that enters it through an EDGE (the
// pip shaft) and travels within +-50.44 deg of the slab plane is trapped by
// TIR and delivered to its neighbours. That is the crosstalk path, and
// until now nothing stood in it.
//
// THE OPTICS, DERIVED RATHER THAN DRAWN. PETG n = 1.57, so
//     critical angle  th_c = asin(1/1.57) = 39.56 deg from the normal
//     guided cone     rays within +-(90 - th_c) = +-50.44 deg of the PLANE
// A groove face inclined at beta to the slab plane meets a ray travelling
// at phi to that plane at incidence i = 90 - (beta + phi), so:
//     TIR at the face          beta + phi < 50.44
//     and the reflected ray leaves the guided cone when  2*beta + phi > 50.44
// beta = 45 satisfies both over phi in (-39.6, +5.4) -- and a 45 deg face
// turns an axial ray by exactly 90 deg, straight out through the slab's
// far surface. Rays too steep to TIR (phi > 5.4) instead REFRACT INTO the
// groove, and a groove is an air gap: crossing it they diverge (sin i' =
// 1.57 sin i) far faster than the 0.8 mm slab can re-collect. So the two
// escape mechanisms are complementary and between them they cover the cone.
//
// WHY A SAWTOOTH AND NOT ONE WIDE TRENCH, which is the non-obvious part.
// A partial groove leaves a land of (tile_web - depth), and THE LAND IS
// ITSELF A WAVEGUIDE. Under one wide flat-bottomed trench the land is a
// clean duct and passes everything in it -- a floor of land/web = 31 %, no
// matter how clever the walls are. A sawtooth has no continuous duct: the
// roots are isolated points, so a ray in the land rises into a SLOPED face
// within a fraction of a pitch unless it is very nearly axial.
//
// WHAT I EXPECT IT TO KILL, as an ESTIMATE and labelled as one. Two
// independent geometric bounds, both computed from the numbers below:
//   (a) purely axial leakage: a ray must cross the whole 5.00 mm field
//       without rising the 0.25 mm land -> |phi| < 2.86 deg, which is
//       5.7 % of the +-50.44 deg guided cone.
//   (b) phase leakage: the sloped faces occupy 1.10 of each 1.80 mm pitch,
//       so a non-axial ray meets a face with probability ~0.61 per tooth;
//       surviving three teeth is ~0.39^3 = 5.9 %.
// The two overlap, so the honest statement is ROUGHLY 90 % OF THE GUIDED
// CROSS-WEB PATH REMOVED, order-of-magnitude, not a simulated number. What
// it is NOT is a measurement: see SPEC 7.7 for the print test that would
// turn this into one.
//
// PRINTABILITY, CHECKED AGAINST THE ORIENTATION AND NOT ASSUMED. The tile
// prints CROWN-DOWN (the crown top faces are the bed surface), so print
// z = 27.00 - model z and the web's model-BOTTOM face (z 23.00) is the LAST
// surface printed. A groove cut into it is a notch in the part's print-TOP
// face: every layer is smaller than the one under it, so it is
// self-supporting at ANY face angle and needs no support. The groove also
// cannot disturb the web's 12 mm bridge, which is laid down at print z 3.20
// -- the model-top face, 0.55 mm away on the other side.
// The root is given a DESIGNED 0.30 mm flat rather than a knife edge,
// because a 0.4 mm nozzle will put one there whether it is drawn or not,
// and a designed flat is one the analysis above accounts for.
tile_gv_n     = 3;     // teeth per barrier
tile_gv_d     = 0.55;  // depth from the web's inner face; land = 0.25
tile_gv_face  = 45;    // face angle to the web plane, degrees (= beta)
tile_gv_root  = 0.30;  // designed flat root, ~one extrusion width
tile_gv_pitch = 1.80;  // 1.40 tooth + 0.40 of full-thickness web between
tile_gv_len   = 7.0;   // spans the 5.0 arm and overruns it both sides
// field = (n-1)*pitch + root + 2*d/tan(face) = 5.00 mm, centred midway
// between two pips 12.02 mm apart, so it clears each Ø3.25 shaft by 1.88.

// REV A's PLACEMENT, restored: wordmark bottom-left on ONE shared
// baseline with QREG-2000 at exactly half the cap height, Greek inscription
// top-right, right-keyed. The diagonal between them is the composition, and
// the collapse key in the south-east corner is what closes the triangle.
nm_x   = 6.5;                    // nameplate left margin
// THE LOCKUP MAY FOLLOW THE KEY DOWN, and how far is DERIVED, not chosen.
// "tight" wants the cap's south margin to equal the face's own edge inset
// (ins_face, 2.60) -- so the key stands off the face edge by exactly as
// much as the face stands off the body edge. The cap's south flank sits on
// the strapline baseline, so that baseline must land at 2*ins_face and the
// whole bottom-left block moves by the difference. Nothing else may move:
// bl_desc 5.20 still leaves 2.60 mm under the strapline to the face edge.
bl_desc0 = 6.60;                 // the strapline baseline, undropped
lk_drop  = cap_style == "tight" ? bl_desc0 - 2*ins_face : 0;   // 1.40 or 0
bl_lock = 12.0 - lk_drop;        // the shared wordmark baseline
grk_r  = W - ins_face - 7.0;     // Greek is RIGHT-keyed, not left-set
bl_grk = 70.0;
cap_kyb = 5.96; cap_qrg = cap_kyb/2; cap_grk = 3.06;   // true mm
qrg_x  = 42.8;                   // KYBOS ends 39.7; rev A's 2.25 mm gap
                                 // scaled to this canvas is 3.1
// The face's horizon groove. It has always been a DERIVED number — it was
// 20.5 "not 21.5, because the plateau's base reaches 23.10" — and the
// plateau's base now reaches 21.56, so it moves again. The band it has to
// live in is 3.60 mm tall, between the wordmark's cap top (17.96) and the
// plateau's riser (21.56); the rule is 0.70 of that, and the remaining
// 2.90 is split evenly, 1.45 above and 1.45 below. Tighter than the 2.89 /
// 2.25 it had. The alternative was to drop the whole bottom-left lockup by
// 0.60 mm to buy 1.75 / 1.75, which is not mine to do: the wordmark's
// placement is settled. Left as an open question in SPEC 11.
// -lk_drop/2, not -lk_drop: only the band's LOWER bound (the wordmark's
// cap top) moves with the lockup; the upper bound is the plateau's riser
// and the plateau does not move. Half the drop keeps the rule centred.
hz_y   = 19.75 - lk_drop/2;      // = (17.96 + 21.56)/2, the band's centre
hz_w   = 0.7; hz_d = 0.60;       // 0.60 deep so its floor takes the cyan
type_fat = 0.10;   // 2D offset that fattens every cut so a 0.4 mm nozzle
                   // can actually form the deboss floor
// THE DESCRIPTOR IS ON THE FACE. The previous finding — Michroma tier 2
// needs 116 mm at cap 1.5 and gives 0.15-0.25 mm strokes — is correct and
// is not the whole question, because it tested ONE typeface. What decides
// whether a string fits AND prints is a single ratio, stem width per unit
// of string width, measured off the TTFs in brand/fonts (openscad -o svg,
// bbox of "I" over bbox of the string, both normalised to cap height):
//
//   face             stem/cap   tier2 width/cap   stem per mm of string
//   Michroma          0.129        52.93            0.00244
//   Jura              0.089        38.44            0.00231   (narrow AND thin)
//   Orbitron          0.120        44.60            0.00269
//   Chakra Petch      0.113        35.26            0.00320
//   AUDIOWIDE         0.190        45.55            0.00417   <- 1.7x Michroma
//
// Audiowide is already the wordmark's face — KYBOS and QREG-2000 are set in
// it — so this is the lockup using its own family for its own descriptor,
// not a fourth font. At tier 1 (the brand's own designated tight-space
// string, 30 characters) and cap 2.10 it runs 67.4 mm from the nameplate
// margin and its strokes finish at 0.60 mm after type_fat. That is 33 %
// over the 0.45 mm floor, not 33 % under it.
// Tier 2 stays on the underside, where it is legally required anyway.
cap_desc = 2.10; bl_desc = bl_desc0 - lk_drop;  // true mm; strokes 0.60
desc_txt = "QUANTUM RANDOM EVENT GENERATOR";
// cap height -> font size. THESE WERE WRONG, and it is repo error #14.
// They claimed cap/size = 0.72, 0.70, 0.70. MEASURED off the TTFs in
// brand/fonts (openscad -o svg of "H" at size 200, viewBox height / 200):
//     Audiowide 0.9750   Michroma 1.0450   Jura 0.9000
// so every "cap" number in this file was rendering 1.35x (Audiowide) or
// 1.49x (Michroma, Jura) larger than it claimed. Nothing looked wrong
// because everything was wrong together. It matters twice:
//   * the underside regulatory text says cap 1.55 and prints at 2.31, and
//     it ONLY PRINTS because of that: Michroma's stem is 0.129 x cap, so a
//     true 1.55 cap gives 0.40 mm after type_fat and misses the 0.45 mm
//     floor. The block was legible by accident.
//   * the "descriptor does not fit" finding was computed in these units.
// The ratios are corrected here and EVERY cap number below is rescaled by
// the same factor, so the rendered geometry is unchanged to the micron and
// only the numbers become true millimetres.
fs_audio = 1/0.975; fs_michr = 1/1.045; fs_jura = 1/0.900;
// THESE TWO ARE ABSOLUTE PRINT HEIGHTS, NOT JUST DEPTHS, and the layer
// height has to divide them. cut_cyan 0.60 is 6 layers at 0.10 and 7.5 at
// 0.08 -- which is why 0.08 is refused. See docs/print-profile.md 1.
cut_cyan = 0.60;       // deboss depth that prints CYAN (swap at Z 0.60,
                       //   back to body colour at Z 0.80)
cut_dark = 0.45;       // deboss depth that stays body colour. OWNER
                       //   APPROVED 2026-08-29, up from 0.25: the Greek is
                       //   the only thing on the face that reads by shadow
                       //   alone and 0.25 gave it a thin core. Still well
                       //   under cut_cyan, so no swap touches it and it
                       //   stays body colour. NOT a swap height, so it need
                       //   not fall on a layer -- 0.45 does not (0.40 and
                       //   0.50 do), and that is cosmetic. SPEC.md 11.13

// ---------------------------------------------------------------------
// [4b] THE COLLAPSE KEYCAP, SOLVED FROM A DATUM
//
// The face's drawn corner is the top edge of the deck, inset ins_face from
// the body: (face_e, face_s) = (104.80, 2.60), plan radius 0.40. That is
// the corner the owner means by "closer to the edge of the box", and it is
// the ONLY datum on this face that survives board ask A1' -- A1' slides the
// key along a corner ray, so a corner registration moves WITH it while
// every horizontal datum (a type baseline, the horizon rule) is left
// behind. Named datums, and what each one costs:
face_e = W - ins_face;                 // 104.80  face top edge, east
face_s = ins_face;                     //   2.60  face top edge, south
sw3_mx = bx(sw3[0]); sw3_my = by(sw3[1]);        // the key's centre, model
//
// THE ARITHMETIC THAT DECIDES THIS. Distance from the key's CENTRE to the
// two face edges:
//     as built  (85.70, 22.50)   east 19.10   south 19.90   differ 0.80
//     A1'       (89.79, 17.50)   east 15.01   south 14.90   differ 0.11
// A SQUARE cap has equal margins exactly when those two are equal. At A1'
// they differ by 0.11 mm -- less than the 0.20 mm XY tolerance this process
// holds -- so at A1' a square key is ON the corner's 45 deg diagonal and at
// the as-built position no square key can be. That is not a preference; it
// is the board move deciding the composition. A1' also halves both gaps
// (8.10/9.90 -> 4.01/4.90), which is the "tighter into the corner" the
// owner asked for, so the approved move and the registration are the same
// change.
cap_sq_err = abs((face_e - sw3_mx) - (sw3_my - face_s));
// face size, per style. NOTHING BELOW IS TYPED — each line is its datum.
cap_fw = cap_sz[0] + 2*cap_gap + 1.3;                      // 22.00, fixed:
                                                           // 0.65 overhang
cap_fd = cap_style == "corner45"
           // equal margins east and south, at whatever SW3 the board has
           ? 2*(sw3_my - face_s - face_e + sw3_mx + cap_fw/2)
       : cap_style == "baseline"
           // south flank ON the wordmark baseline
           ? 2*(sw3_my - bl_lock)
       : (cap_style == "diekey" || cap_style == "tight")
           // south flank ON the strapline baseline, and SQUARE
           ? 2*(sw3_my - bl_desc)
           : cap_sz[1] + 2*cap_gap + 1.3;                  // 20.00 as built
// "diekey"/"tight" are square by construction: the width follows the depth,
// not the other way round, because the depth is what carries the datum.
cap_w  = (cap_style == "diekey" || cap_style == "tight") ? cap_fd : cap_fw;
cap_d  = cap_fd;
assert((cap_style != "diekey" && cap_style != "tight") || sw3_prop,
  str("cap_style=\"", cap_style, "\" IS THE A1' COMPOSITION and is only ",
      "square-on-the-diagonal at SW3 (86.59,60). Run it with sw3_prop=true, ",
      "or the render claims a registration the board cannot give it."));
// Corner radius from the MARK's own ratio, the same 26/144 the plateau
// uses. Square corners were half of why the key read as a slab: every
// other object on this face is radiused and the key was not.
// THE APERTURE IS NOW DERIVED FROM THE CAP, not from cap_sz. On a plug the
// hole is the cap plus the sliding gap, and that is the ONLY place the gap
// may be spent -- it is a bearing clearance, not a static one.
cap_ap = [cap_w + 2*cap_gap, cap_d + 2*cap_gap];    // 25.30 sq at "tight"

// THIS ASSERT USED TO CHECK A TOP HAT. It read "the face must overhang the
// aperture by at least 0.30 mm per side to cover the sliding gap" -- which
// is the property a top hat has and a PLUG does not. The plug does not
// cover its gap; the gap is the line you see, and that is the trade the
// owner took. What has to be checked instead is the LAND: the aperture is
// bigger than the cap now, so the ring of face plate between the hole and
// the start of the deck's 45 deg bevel is thinner than the cap's own
// margin, and it is that ring which has to stay printable.
cap_land_e = (W - ins_face) - (bx(sw3[0]) + cap_ap[0]/2);
cap_land_s = (by(sw3[1]) - cap_ap[1]/2) - ins_face;
assert(cap_style == "asbuilt" || (cap_land_e >= wall && cap_land_s >= wall),
  str("THE APERTURE HAS EATEN THE FACE'S EDGE. The land between the hole ",
      "and the deck bevel is ", cap_land_e, " mm east and ", cap_land_s,
      " mm south, against a ", wall, " mm minimum (one wall thickness). ",
      "The cap is ", cap_w, " x ", cap_d, " and the hole is ", cap_ap[0],
      " x ", cap_ap[1], "."));
// AND THE REGISTRATION RULE, CHECKED RATHER THAN COMMENTED. "The key stands
// off the face edge by exactly as much as the face stands off the body
// edge" is the whole reason cap_d is 2*(sw3_my - bl_desc) and not a number
// somebody liked. The plug changed the HOLE, not the key, so the rule has
// to still hold afterwards — and now it fails loudly if it ever stops.
assert(cap_style != "tight"
       || abs((by(sw3[1]) - cap_d/2) - 2*ins_face) < 0.01,
  str("THE KEY HAS LEFT ITS DATUM. Its south flank is at model y ",
      by(sw3[1]) - cap_d/2, ", which puts its margin to the face edge at ",
      by(sw3[1]) - cap_d/2 - ins_face, " mm where the rule wants ",
      ins_face, ". SPEC 7.6."));


cap_cr = cap_style == "asbuilt" ? 0 : cap_w * mark_r / mark_face;
// PROFILE. "slab" is the as-built single 23 deg chamfer, which belongs to
// nothing. "deck" is the PLATEAU's own two-facet profile one step down:
// a vertical riser that throws a hard dark line all the way round, then
// 45 deg — the same chamfer the deck, the plateau and the feet all use.
cap_riser = 0.40;                       // as plat_riser
cap_bev   = cap_prd - cap_riser;        // 0.80, at 45 deg

// THE BEARING, AND THE TRAVEL, SETTLED TOGETHER RATHER THAN SEPARATELY.
// The bore the plug slides in is CONTINUOUS: the guide collar from
// cap_guide_z0 up to the face plate's inner plane, then the face plate's
// own 1.60 mm aperture wall. The plug's full-width section runs cap_bot to
// H + cap_riser. Engagement is the overlap of the two, and it is worst at
// FULL PRESS, when the plug's top has dropped to H + cap_riser - choc_trav.
cap_bore  = [cap_guide_z0, H];                       // 20.60 .. 24.60
cap_eng_0 = min(H + cap_riser, cap_bore[1]) - max(cap_bot, cap_bore[0]);
cap_eng_1 = min(H + cap_riser - choc_trav, cap_bore[1])
          - max(cap_bot - choc_trav, cap_bore[0]);
// 1.40 mm at full press is the figure SPEC 11.1 asked for and could not
// have, because it was measured against rev A's 3.50 mm tact occupant.
assert(cap_style == "asbuilt" || cap_eng_1 >= 1.40 - 1e-9,   // float slack: it IS 1.40
  str("THE PLUG COCKS. Guide engagement at full press is ", cap_eng_1,
      " mm, under 1.40. The bore is ", cap_bore[0], "..", cap_bore[1],
      " and the plug's full-width section is ", cap_bot, "..",
      H + cap_riser, ". Lower cap_guide_z0 or raise cap_bot."));
// THE SWITCH MUST BOTTOM ON ITS OWN STOP. At full press the plug's skirt is
// at cap_bot - choc_trav and the housing top is choc_top: if that goes
// negative the ENCLOSURE is the travel stop and the switch never actuates.
// (The skirt is 24.60 sq around a ~15 mm housing, so it passes OUTSIDE it —
// this margin is the one that matters for anything the skirt could land on,
// and part="captravel" checks the shells for real.)
assert(cap_style == "asbuilt" || cap_bot - choc_trav > choc_top - 3.0,
  str("The plug's skirt reaches model z ", cap_bot - choc_trav,
      " at full press, against a Choc housing top at ", choc_top, "."));
assert(cap_style == "asbuilt" || cap_stem_eng < choc_stem_h,
  "The cap must not grip more of the post than the post has.");
// THE MARK IN THE KEY'S FACE, and it is where the cyan goes. See SPEC 6.4:
// the cap prints TOP FACE DOWN, so a deboss of exactly cut_cyan comes out
// Quantum Cyan on the same filament swap the top shell already pauses for.
//   none  flat top (the control, if the swap is ever refused)
//   rule  the face's horizon groove, CONTINUED THROUGH the key
//   dot   the mark's own pip, Ø mark_pip_d — the key is one face of the die
//   ring  the same pip as an outline: no long bridge over the recess
cap_mark = cap_style == "baseline" ? "rule"
         : (cap_style == "diekey" || cap_style == "tight")
             ? (dot_fallback_ring ? "ring" : "dot")
             : "none";
// The horizon rule's east terminus. As built it was measured to the
// APERTURE, not to the visible cap edge, so the drawn gap is 4.15 mm and
// not the 3.50 it claims; corrected for every style but "asbuilt", which
// stays bit-identical because it is the shipping part.
hz_gap = cap_mark == "rule" ? 1.2 : 3.5;
hz_end = cap_style == "asbuilt"
           ? bx(sw3[0]) - (cap_sz[0]+2*cap_gap)/2 - 3.5
           : sw3_mx - cap_w/2 - hz_gap;

// underside
reg_r  = [12, 20, 96, 56];       // regulatory panel  84 x 36 (min 45 x 30).
                                 // Wider than the 60 x 34 first drawn: the
                                 // descriptor needs 63 mm on its longest
                                 // line at a printable 1.55 mm cap.
bb_r   = [24, 58, 56, 76];       // Birth Byte plate seat 32 x 18
feet   = [[14,10],[93.4,10],[14,70],[93.4,70]];
foot_d = 8.0; foot_h = 0.6;

// fasteners
insert_hole = 3.2; insert_depth = 4.2;
boss_od = 6.6; pillar_od = 5.6; pillar_short = 0.15;
csink_d = 4.2; csink_h = 1.0; screw_clear = 2.4;

clear_margin = 0.3;    // the minclear gate's dilation

// =====================================================================
// [5] Helpers
// =====================================================================
module rrect(x0,y0,x1,y1,r)
  hull() for (p = [[x0+r,y0+r],[x1-r,y0+r],[x0+r,y1-r],[x1-r,y1-r]])
    translate(p) circle(r=r);

// The plan corner radius must be a TRUE offset of r_pl, or every facet of
// the bevel stack lands on a different corner arc and the stack ceases to
// be parallel to itself. The old floor of 0.6 held ins_foot (2.9) and
// ins_face/ins_neck (2.6) at r 0.6 where a true offset wants 0.1 and 0.4 —
// a 0.2..0.5 mm bulge at all four corners on exactly the facets the eye
// tracks. 0.1 is the floor now, which is a real arc at $fs 0.4.
module ext_2d(i=0) rrect(i, i, W-i, D-i, max(r_pl-i, 0.1));
module cav_2d(i=0) rrect(wall+i, wall+i, W-wall-i, D-wall-i,
                         max(r_pl-wall-i, 0.8));
module ex(h) linear_extrude(height=max(h,eps)) children();
module frus(z0,z1,i0,i1)          // 45 deg frustum between two insets
  translate([0,0,z0]) hull() {
    ex(eps) ext_2d(i0);
    translate([0,0,z1-z0-eps]) ex(eps) ext_2d(i1);
  }

// the board's own outline, model frame
module board_2d()
  polygon([[bx(0),by(0)], [bx(board_w-ch),by(0)], [bx(board_w),by(ch)],
           [bx(board_w),by(board_d)], [bx(0),by(board_d)]]);

module bcyl(p,d,h,z)  translate([bx(p[0]),by(p[1]),z]) cylinder(d=d,h=h);
module brect(x0,y0,x1,y1,z,h)      // y1 is the SOUTHERN edge (larger board y)
  translate([bx(x0),by(y1),z]) cube([x1-x0, y1-y0, h]);

// =====================================================================
// [6] The shell body — one solid, then split at the seam
// =====================================================================
module body() {
  // bottom stack (rev A)
  frus(0,                    bev_lo_1,            ins_foot, ins_land);
  frus(bev_lo_1,             bev_lo_1+bev_lo_2,   ins_land, ins_land);
  frus(bev_lo_1+bev_lo_2,    band_lo,             ins_land, 0);
  // straight wall, with the seam reveal cut into it
  frus(band_lo,              z_seam-reveal,       0,        0);
  frus(z_seam-reveal,        z_seam,              0,        reveal);
  frus(z_seam,               z_seam+reveal,       reveal,   0);
  frus(z_seam+reveal,        band_hi,             0,        0);
  // the deck — the face coming out
  d0 = band_hi;
  frus(d0,                            d0+deck_fl,                   0,        ins_neck);
  frus(d0+deck_fl,                    d0+deck_fl+deck_nl,           ins_neck, ins_neck);
  frus(d0+deck_fl+deck_nl,            d0+deck_fl+deck_nl+deck_und,  ins_neck, ins_brim);
  frus(d0+deck_fl+deck_nl+deck_und,   H-deck_bev,                   ins_brim, ins_brim);
  frus(H-deck_bev,                    H,                            ins_brim, ins_face);
}

module cavity()  translate([0,0,floor_t]) ex(H) cav_2d(0);

// =====================================================================
// [7] Wall apertures (cut from whichever shell owns them)
// =====================================================================
module rocker_cut()                 // whichever wall rk_place() chose
  rk_place() translate([-rk_cut_model_x/2, -1, rk_z0])
    cube([rk_cut_model_x, wall+2, rk_cut[1]]);
module vent_cut()
  for (i=[0:vent_n-1])
    translate([vent_x + (i-(vent_n-1)/2)*vent_pitch, -1, floor_t+3.4])
      rotate([-90,0,0]) cylinder(d=vent_d, h=wall+2);

module usb_cut() {
  // 10.2 x 3.9 on the receptacle axis, with a 1.4 mm 45 deg outer
  // chamfer that also removes the aperture's roof bridge.
  zc = z_board_top + 1.58;
  translate([bx(usb_x), D+1, zc]) rotate([90,0,0]) {
    translate([-5.1,-1.85,0]) cube([10.2,3.7,wall+2]);
    // Chamfer the sides and the BOTTOM edge only. Printed face down, the
    // aperture's bottom edge is the bridged one, so that is where the
    // chamfer earns its keep; a chamfer on the top edge would push the
    // opening to z 19.08 and break into the deck's flare at band_hi 18.30.
    hull() {
      translate([-5.1,-1.85,0]) cube([10.2,3.7,eps]);
      translate([-6.5,-3.25,0]) cube([13.0,5.1,eps]);
    }
  }
}

// =====================================================================
// [8] BASE — floor, bay, cell pocket, rocker notch, underside marking
// =====================================================================
// HOLLOW FIRST, THEN FURNISH. The order is not a style choice and getting
// it wrong deleted the entire bay for the life of this file.
//
// This module used to union bay_furniture() into the shell and THEN subtract
// cavity(). bay_furniture() is clipped to `ex(bay_h) cav_2d(0)` from
// floor_t; cavity() is `ex(H) cav_2d(0)` from floor_t — the SAME footprint,
// taller. The furniture is therefore a strict geometric subset of the thing
// subtracted from it, and the difference erased ALL of it: four M2 bosses,
// the SE post's lower half, the support column, the SW3 reaction post, the
// cell ribs, plinth and labyrinth, the piezo duct collar, the rocker
// buttress, both disconnect cradles. base() has been exporting an empty
// tray since 1fa376a, and every fitcheck PASS on the base side was vacuous
// — the gate cannot collide with geometry that is not there.
//
// Caught by an independent review 2026-08-28, not by any gate here, and
// confirmed three ways: the shipped stl/qreg2000-base.stl tops out at
// z 12.30 (the seam) where boss tops must be 12.70; img/section-e.png shows
// the rocker floating with nothing behind it; and fitcheck passes.
//
// top() never had it — it hollows inside its own difference() and unions
// face_furniture() outside, which is the correct pattern. This is now that
// pattern.
//
// THE PLUG REBATE MUST STAY ON THE INSIDE OF THE FIX. cav_2d(-0.15) is
// LARGER than cav_2d(0), so as a global cut it is the same bug one order
// smaller: it would shave the top 2.60 mm off every boss. It is a rebate in
// the shell's rim and it cuts the shell only.
//
// The five cuts below stay GLOBAL because each one must also cut the
// furniture: floor_screws() bores the bosses, duct_bore() drills the piezo
// collar, rocker_cut() opens the wall the buttress stands behind.
module base() {
  difference() {
    union() {
      difference() {
        intersection() { body(); ex(z_seam) ext_2d(0); }
        cavity();
        // rebate for the top shell's registration plug: 0.15 per side over
        // the top 2.2 mm. Rim left 1.45 mm = 3 perimeters at 0.4 plus a bead.
        translate([0,0,z_seam-2.2]) ex(3.0) cav_2d(-0.15);
      }
      bay_furniture();
    }
    rocker_cut();
    vent_cut();
    floor_screws();
    under_marks();
    duct_bore();
  }
}

// EVERY PIECE OF BAY FURNITURE SINKS eps INTO THE FLOOR. Pieces used to
// start at exactly floor_t, which is the floor's top plane, so they met the
// shell across a coincident face and nothing else. CGAL treats that as two
// volumes touching, not one solid: with the bay restored (#22) the base
// exported as TWO shells, the loose one being the rocker's disconnect cradle
// — the only piece whose sole contact was that plane. Every other piece was
// laterally in contact with a wall or a neighbour, which is luck, not
// design. bay_z0 is that luck removed. Repo error #23.
bay_z0 = floor_t - eps;
module bay_furniture() {
  intersection() {
    translate([0,0,bay_z0]) ex(bay_h+eps) cav_2d(0);
    union() {
      // M2 bosses, floor -> board underside
      for (p = holes4) bcyl(p, boss_od, bay_h+eps, bay_z0);
      // non-metallic support column under the reserved post
      // Ø4.0, not Ø5.0. REVB-INTERFACE 3 reserves a Ø4 keep-clear here
      // and the top shell's half of this post is already 4.0, so the base
      // half was both oversized and inconsistent with itself. At Ø5.0 it
      // overlapped the cell pocket by 4.02 mm³; at Ø4.0 it was EXACTLY
      // tangent, which is not a margin either. The cell moves west and
      // this drops to 4.0, giving 8.00 mm of real clearance.
      bcyl(post_nm, 4.0, bay_h+eps, bay_z0);
      // south-east closure post, outside the board outline
      translate([se_post[0],se_post[1],bay_z0]) cylinder(d=boss_od, h=bay_h+eps);
      // reaction post under the collapse key: press force goes
      // cap -> stem -> switch -> board -> post -> floor -> desk, so the
      // board works in compression, never in bending. The parked idea
      // "press force never enters the PCB" delivered for one printed post.
      bcyl(sw3, 7.0, bay_h+eps, bay_z0);
      // cell pocket ribs, 0.4 oversize per axis, cell located never squeezed
      cell_ribs();
      // piezo duct: collar under BZ1 + channel to the vent
      duct();
      // rocker retention buttress + the inline-disconnect cradles
      rocker_stop();
      disconnect_cradles();
    }
  }
}

// RIB HEIGHT FOLLOWS cell_lift, and it did not before. The ribs were sized
// cell_t + 0.6 measured from the FLOOR, which was right when the cell sat on
// the floor. The cell is lifted cell_lift (1.50) by the plinth, so its top
// is at floor_t + cell_lift + cell_t = 11.10 while the ribs stopped at
// 10.20 — they engaged the lower 7.1 mm of an 8 mm cell and stood 0.90 mm
// SHORT of it. A function failure, not a collision, so no gate could have
// caught it. Now cell_lift + cell_t + 0.6, standing 0.60 proud as intended.
rib_h = cell_lift + cell_t + 0.6;
module cell_ribs() {
  rw = 2.0;
  difference() {
    brect(cell_x0-0.2-rw, cell_y0-0.2-rw,
          cell_x0+cell_w+0.2+rw, cell_y0+cell_d+0.2+rw, bay_z0, rib_h+eps);
    // the pocket itself, floor raised by the plinth
    translate([0,0,-eps])
      brect(cell_x0-0.2, cell_y0-0.2, cell_x0+cell_w+0.2, cell_y0+cell_d+0.2,
            floor_t+cell_lift, cell_t+1.0);
    // lead exit + S-bend labyrinth: a yank loads printed ribs, never the tabs
    brect(cell_x0+4, cell_y0+cell_d-0.4, cell_x0+10, cell_y0+cell_d+4,
          bay_z0-eps, rib_h+1.0);
  }
  // the labyrinth's offset stub
  brect(cell_x0+7, cell_y0+cell_d+2.2, cell_x0+13, cell_y0+cell_d+4.2,
        bay_z0, rib_h+eps);
}

module duct() {
  // PROVISIONAL with the piezo. Collar seals to the board underside with a
  // foam ring — made by closing the case, same as the shield contact.
  difference() {
    union() {
      translate([bx(bz1[0])-bz_sz[0]/2-1.9, by(bz1[1])-bz_sz[1]/2-1.9, bay_z0])
        cube([bz_sz[0]+3.8, bz_sz[1]+3.8, bay_h+eps]);
      hull() {
        bcyl(bz1, 6.0, 4.0+eps, bay_z0);
        translate([vent_x-3, wall, bay_z0]) cube([6, 3, 4.0+eps]);
      }
    }
    // ID clears the 12 x 12 square body with 0.3 per side; the collar tops
    // out level with the board underside and seals to it with a foam ring,
    // so the acoustic seal is made by closing the case — the same event
    // that makes the shield contact.
    //
    // THE CUT MUST OVERSHOOT THE COLLAR TOP, and it did not. It ran
    // floor_t-eps for bay_h, i.e. 1.59 to 12.69, against a collar top of
    // 12.70 -- leaving a 0.01 mm FILM of plastic capping the acoustic
    // chamber, 1.44 mm3 of it, sealing the sounder into a closed box and
    // fouling the board plane. It is a latent defect, not a new one: while
    // base() was exporting an empty tray (#22) there was no collar for it
    // to cap, so no gate could see it, and it surfaced the moment the bay
    // came back. bay_h + 2*eps clears both ends.
    translate([bx(bz1[0])-bz_sz[0]/2-0.3, by(bz1[1])-bz_sz[1]/2-0.3, floor_t-eps])
      cube([bz_sz[0]+0.6, bz_sz[1]+0.6, bay_h+2*eps]);
  }
}
module duct_bore()
  hull() {
    bcyl(bz1, 5.0, 3.6, floor_t+eps);
    translate([vent_x-2.5, wall-1, floor_t+eps]) cube([5, 4, 3.6]);
  }

// MODEL frame, because one of the two follows the rocker and the rocker is
// no longer guaranteed to be on the south wall. The cell's cradle sits in
// the south raceway as before; the rocker's sits just inboard of its own
// terminals, wherever those are.
// Derived from rk_place()'s own origin, which is the wall's OUTER face at
// x = W — not the cavity's inner face at W - wall. Mixing those two is a
// 1.60 mm error and I made it: it is what put the rocker-buttress probe
// outside the buttress and is corrected here and in SPEC 6.3a.
// The SOUTH-wall seats' cradle moved from by(61) to by(56). At by(61) its
// body reached y 20.00 while the rocker's terminal blades run y 10.20-16.70,
// so a blade clipped the cradle's top corner -- 0.07 mm3, z 5.92-6.09,
// because the cradle stands 6.09 high and the blades start at 5.925. Latent
// like the collar film: with base() exporting an empty tray there was no
// cradle to clip. by(56) puts the body at y 18.00-25.00, clear of the
// terminals by 1.30, and it merges into the cell ribs at 24.30, which is
// fine -- they are both bay furniture in the same shell.
cradle_rk = rk_wall == "e"
  ? [W - rk_body_d - rk_term_l - 6, rk_u]           // (84.70, 34.00)
  : [rk_x + 6, by(56)];   // was by(61); see below
module disconnect_cradles()
  for (p = [[bx(cell_x0+16), by(cell_y0+cell_d+7)], cradle_rk])
    translate([p[0], p[1], bay_z0]) difference() {
      translate([-5,-3.5,0]) cube([10,7,4.5]);
      translate([-4,-2.5,1.2]) cube([8,5,5]);
    }

module floor_screws() {
  for (p = holes3) {
    bcyl(p, screw_clear, floor_t+bay_h+board_t+1, -eps);
    translate([bx(p[0]),by(p[1]),-eps])
      cylinder(d1=csink_d, d2=screw_clear, h=csink_h);
  }
  translate([se_post[0],se_post[1],-eps]) {
    cylinder(d=screw_clear, h=z_seam+2);
    cylinder(d1=csink_d, d2=screw_clear, h=csink_h);
  }
}

// ---- underside: relief marking, Birth Byte seat, feet ----------------
module under_marks() {
  // regulatory block. Debossed 0.4 -> its floor prints at 0.40 mm of
  // print height, so ONE filament swap at Z 0.40 colours every fixed
  // mark on the underside. Permanent, two colours deep, cannot rub off.
  translate([0,0,-eps]) reg_block();
  // Birth Byte plate seat — the one sticker on the product
  translate([bb_r[0], bb_r[1], -eps])
    cube([bb_r[2]-bb_r[0], bb_r[3]-bb_r[1], 0.4]);
  // foot seats
  for (p = feet) translate([p[0],p[1],-eps]) cylinder(d=foot_d, h=foot_h);
}

// Underside relief, extruding UPWARD into the floor. Two bugs lived here:
// the first cut ran 0.41 -> 0.01 mm BELOW z = 0 and removed no material at
// all (the whole regulatory marking was absent from the part while looking
// right in the source), and the second got the turn-over axis wrong.
// Settled: the underside type is MIRRORED IN X, which is what reads when a
// wide flat instrument is turned over about its NORTH-SOUTH axis — the
// natural way to flip a 107 x 79 object. The bottom-view render uses the
// matching camera (rot 0,180,0); the two must always agree.
// Depth 0.4 puts every floor at 0.40 mm of print height: one filament swap
// -- AT A LAYER HEIGHT THAT DIVIDES 0.40, WHICH 0.15 DOES NOT (2.67). This
// comment was true of the geometry and false of the documented process for
// as long as nobody printed a base. 0.10 mm divides it (4 layers), and it
// also divides cut_cyan's 0.60 and the seam's 11.70, which is the whole
// reason the profile is 0.10. SPEC.md 9 #37, docs/print-profile.md 1.
// Swap back to body colour at 0.70: at 0.40 the base's perimeter is on the
// recessed foot flare, so a three-layer band costs nothing visible here.
module ul(txt, x, y, cap, fnt, ratio)
  translate([x, y, -eps])
    linear_extrude(0.4+eps)
      text(txt, size=cap*ratio, font=fnt, halign="left", valign="baseline");

// Everything here is REQUIRED content, laid out at real size so the drawing
// proves it fits: CE >= 5 mm (RoHS denies the reduced-size option), the WEEE
// bin, manufacturer name and FULL postal address, model identifier. Only
// the serial is on an applied plate — the Birth Byte, next door.
// Laid out in ordinary left-to-right coordinates and mirrored ONCE, here.
// Mirroring each item's translate instead (the first cut) left the CE mark's
// two arcs opening the wrong way — it rendered as ")-)".
module reg_block() translate([W,0,0]) mirror([1,0,0]) reg_content();

module reg_content() {
  x  = reg_r[0] + 3;
  yt = reg_r[3] - 3;                      // top of the block, working down
  ce_mark  (x,      yt, 6.0);
  weee_mark(x+16.5, yt, 6.0);
  ul("KYBOS QREG-2000",           x+26,  yt-4.6, 3.61, "Audiowide", fs_audio);
  ul("DUAL-CHANNEL QUANTUM",      x, yt- 9.6, 2.31, "Michroma", fs_michr);
  ul("RANDOM EVENT GENERATOR",    x, yt-13.0, 2.31, "Michroma", fs_michr);
  ul("MODEL KYB-2000",            x, yt-17.4, 2.31, "Michroma", fs_michr);
  ul("5 V DC 500 mA - BLE 2.4 GHz 18.5 dBm EIRP",
                                  x, yt-20.8, 1.94, "Michroma", fs_michr);
  ul("<MANUFACTURER LEGAL NAME>", x, yt-25.2, 2.31, "Michroma", fs_michr);
  ul("<STREET AND NUMBER>",       x, yt-28.6, 2.31, "Michroma", fs_michr);
  ul("<POSTCODE> <CITY> - SPAIN", x, yt-32.0, 2.31, "Michroma", fs_michr);
}

// CE: geometric construction, drawn not typed (>= 5 mm is a RoHS floor)
module ce_mark(x,y,h) {
  r = h/2; t = h/6.5;
  translate([x+r, y-r, -eps]) linear_extrude(0.4+eps) {
    difference() { circle(r=r); circle(r=r-t);
                   translate([0,-r]) square([r+1, 2*r+2]); }
  }
  translate([x+r*3.2, y-r, -eps]) linear_extrude(0.4+eps) {
    difference() { circle(r=r); circle(r=r-t);
                   translate([0,-r]) square([r+1, 2*r+2]); }
    translate([0,-t/2]) square([r-t/2, t]);
  }
}
// WEEE crossed-out wheeled bin
module weee_mark(x,y,h) {
  w = h*0.62;
  translate([x, y-h, -eps]) linear_extrude(0.4+eps) {
    translate([w*0.10, h*0.22]) square([w*0.80, h*0.58]);
    translate([w*0.22, h*0.84]) square([w*0.56, h*0.10]);
    translate([w*0.24, h*0.06]) circle(d=h*0.16);
    translate([w*0.76, h*0.06]) circle(d=h*0.16);
    translate([-w*0.05, -h*0.10]) square([w*1.10, h*0.07]);
  }
}

// =====================================================================
// [9] TOP SHELL — the instrument: face, shield, pips, key, board
// =====================================================================
module top() {
  difference() {
    union() {
      difference() {
        intersection() { body(); translate([0,0,z_seam]) ex(H) ext_2d(0); }
        // Hollow only up to the face's inner plane (extruding the full H
        // here, in the first cut, deleted the entire face plate) — and
        // NECK IT under the deck: above band_hi the exterior walks in to
        // inset ins_neck, so the cavity has to walk in with it or the
        // shell goes to zero thickness. The transition is a 45 deg cone
        // that parallels the exterior flare, so nothing inside overhangs.
        translate([0,0,z_seam-eps]) ex(band_hi - z_seam + eps) cav_2d(0);
        hull() {
          translate([0,0,band_hi])            ex(eps) cav_2d(0);
          translate([0,0,band_hi+deck_fl])    ex(eps) cav_2d(cav_neck-wall);
        }
        translate([0,0,band_hi+deck_fl])
          ex(z_face_in - (band_hi+deck_fl) + eps) cav_2d(cav_neck-wall);
      }
      plug();
      face_furniture();
    }
    usb_cut();
    face_cuts();
  }
}

// registration plug: descends 2.0 into the base's cavity, 0.1 clearance.
// It is a registration feature, not a load path — the shells butt at the
// seam and the V-reveal swallows any mismatch.
module plug()
  difference() {
    translate([0,0,z_seam-2.0]) linear_extrude(2.4)
      difference() { cav_2d(0); cav_2d(0.8); }
    // the plug descends 2.0 below the seam and would otherwise sit inside
    // the rocker body (which reaches model y 69.2) and inside the wire
    // corridor. Notch it at both; 2 x 20 mm out of a 373 mm run.
    rk_place() translate([-rk_bez[0]/2 - 1, wall-1, z_seam-2.1])
      cube([rk_bez[0]+2, 4, 3]);
    translate([corr_x0 - 1, wall-1, z_seam-2.1]) cube([22, 4, 3]);
  }

// EVERY PIECE OF FURNITURE IS CLIPPED TO body(), NOT TO A CONSTANT PRISM.
// This is the fix for the corner defect the owner found. The clip used to
// be cav_2d(-0.3) — a prism at a constant 1.30 mm inset, extruded the whole
// height — but above band_hi the SHELL walks in to inset 2.60 for the
// deck's neck. Anything standing near a wall up there was therefore outside
// the object and showed as a slab bursting through the neck and stopping.
// Three did it, and the crops name them:
//   se_post   (104.00, 3.40)  Ø5.6 -> reached W-0.60 against the neck's
//                             W-2.60. Protruded 2.00 mm. This is the notch
//                             in the south-east corner.
//   H1 pillar (model 6.20, 74.50) Ø5.6 -> protruded 0.50 at the north wall
//   TP8 pillar(model 33.20, 74.50) Ø5.0 -> protruded 0.20 at the north wall
// The plan corner radius was NOT the cause: NW, NE and SW render with
// continuous, parallel facets. It is fixed anyway (ext_2d), because it was
// a real 0.2..0.5 mm error waiting for the next reviewer.
// Clipping to body() keeps everything the post bought — the screw stays off
// the board, the corner keycap still fits — and makes the post finish flush
// with whatever facet it reaches instead of interrupting it.
module face_furniture() {
  intersection() {
    body();
    translate([0,0,z_seam-2.0]) ex(H) cav_2d(-0.3);
    union() {
      // clamp pillars with heat-set inserts (screws come from BELOW)
      for (p = holes3)
        bcyl(p, pillar_od, z_face_in-z_board_top-pillar_short+0.4, z_board_top+pillar_short);
      // H5: board-only retention. Reachable only with the base off, which
      // is the point — the board stays married to the top shell.
      bcyl(H5, pillar_od, z_face_in-z_board_top-pillar_short+0.4, z_board_top+pillar_short);
      // south-east closure post, top half
      translate([se_post[0],se_post[1],z_board_top+pillar_short])
        cylinder(d=pillar_od, h=z_face_in-z_board_top-pillar_short+0.4);
      // non-metallic post over the reserved (70,20): the one support
      // permitted inside the 44.88 mm no-fastener run round the chamfer
      bcyl(post_nm, 4.0, z_face_in-z_board_top-pillar_short+0.4, z_board_top+pillar_short);
      // shield ground pillars -> 3.0 mm FoF pads -> TP8 / TP9
      for (p = [tp8,tp9]) bcyl(p, 5.0, z_face_in-(z_board_top+1.5)+0.4, z_board_top+1.5);
      // THE KEYCAP GUIDE COLLAR — and on a plug it is half of a bearing,
      // not a loose skirt. It runs from cap_guide_z0 to the face plate's
      // inner plane and the plate's own 1.60 mm aperture wall continues it,
      // so the plug slides in one 4.00 mm bore. It is bored to cap_ap, the
      // aperture, so the collar and the hole can never disagree.
      // It starts at 20.60, not 21.40: J4's mated top is z_board_top + 5.75
      // = 20.00, so this clears it by 0.60 where the old skirt cleared by
      // 1.40 — and it is that 0.80 mm which buys the 1.40 mm of engagement
      // at full press that SPEC 11.1 asked for. Checked by fitcheck, not by
      // this comment.
      translate([bx(sw3[0]), by(sw3[1]), cap_guide_z0])
        linear_extrude(z_face_in - cap_guide_z0)
        difference() {
          cap_plan(-cap_gap-1.2);
          cap_plan(-cap_gap);
        }
      // two capture hooks so the board does not fall out of the top shell
      // when the base is lifted off. They are RIBS OFF THE CAVITY WALL —
      // the first cut left them floating in mid-air, attached to nothing.
      for (yy=[20,50])
        translate([wall-0.5, by(yy)-4, z_board_top])
          cube([bx(1.2)-wall+0.5, 8, 1.2]);  // reaches board x 1.2 only —
                       // just inside the 1.5 mm inset of the parts blanket
      // Two snap bumps across the seam in the NE. That corner carries no
      // fastener and can carry none: the board perimeter from (65.95, 0)
      // round the chamfer to (96.00, 30.05) is 44.88 mm of no-metal run.
      // These are bumps ON THE PLUG WALL (they floated free in the first
      // cut), non-metallic, and the nearest is 19.1 mm from the radiator.
      for (p=[[bx(80), D-wall-0.5],[W-wall-0.5, by(14)]])
        translate([p[0], p[1], z_seam-1.9]) cylinder(d=2.6, h=1.5);
    }
  }
}

// SECONDARY RETENTION. The bezel (15.00 x 10.50 over a 13.65 x 9.05
// cut-out) already stops the switch leaving through the wall; the failure
// mode a marginal snap actually has is the switch being pushed IN. This
// buttress stands 0.2 mm behind the body's rear face and takes that load.
//
// It rises from the BASE, not from the top shell: at the rocker's x there
// is board between the face and the switch, so nothing can descend to it.
// And it lives in z 1.60-4.40 — the clear band BELOW the terminals, which
// occupy z 4.55-8.25 across the full 13.20 mm of the body's width and
// leave no lateral room at all (body 13.70 vs terminals 13.20).
//
// Captivity, all four ways: bezel out, buttress in, notch floor down,
// and the top shell's own wall closing the notch from above — that last
// one armed by closing the case.
module rocker_stop() {
  y_rear = rk_body_d;                       // 10.20, body rear face
  // Height is DERIVED, not typed. The block must stop below the terminals
  // (which start at rk_cz - rk_term[1]/2) and it must actually overlap the
  // body, whose underside is rk_cz - rk_body[1]/2. The typed 2.80 gave
  // 1.13 mm of overlap and would have given 0.08 the moment bay_h moved by
  // a millimetre — a retention feature that quietly stops retaining.
  z_top = rk_cz - rk_term[1]/2 - 0.30;      // clear under the terminals
  rk_place() translate([-5, y_rear + 0.2, bay_z0])
    cube([10, 1.6, z_top - bay_z0]);
}

module face_cuts() {
  // five pip apertures, straight Ø3.4 bores. The countersink that turns
  // each into a chamfered lens lives on the PLATEAU, not here.
  for (p = pips) bcyl(p, pip_d, face_t+2, z_face_in-1);
  // four slots for the plateau's snap legs. Placed east of the shield
  // foil's east edge and off the tile's diagonal web arms — both checked
  // by the minclear gate, neither by eye.
  for (l = plat_legs)
    translate([bx(pip_c[0])+l[0], by(pip_c[1])+l[1], z_face_in-1])
      linear_extrude(face_t+2)
        square([plat_leg[0]+0.30, plat_leg[1]+0.30], center=true);
  // translucent tile pocket on the INNER face (web sits behind the skin)
  translate([0,0,z_face_in-eps]) linear_extrude(tile_web+eps) tile_web_2d();
  // COLLAPSE KEY APERTURE — cap_plan(-cap_gap), so the hole is the cap's
  // OWN outline offset by the gap, not a square. It was a square, and at
  // cap_cr = 4.44 mm (the mark's 26/144 radius on a 24.6 mm key) a square
  // hole round a radiused plug leaves 1.8 mm of daylight at every corner
  // and 0.35 mm along every flank. On a top hat that was invisible under
  // the brim. On a plug it IS the visible line, so it has to be even.
  translate([bx(sw3[0]), by(sw3[1]), z_face_in-1])
    linear_extrude(face_t+2)
      cap_plan(-cap_gap);
  // shield foil seating outline, 0.2 deboss on the inner face
  translate([0,0,z_face_in-eps]) linear_extrude(0.2+eps)
    difference() {
      translate([bx(foil[0])-0.6, by(foil[1])-0.6])
        square([foil[2]-foil[0]+1.2, foil[3]-foil[1]+1.2]);
      translate([bx(foil[0]), by(foil[1])])
        square([foil[2]-foil[0], foil[3]-foil[1]]);
    }
  antenna_legend();
  // insert bores, from the pillars' free ends
  for (p = concat(holes3,[H5]))
    bcyl(p, insert_hole, insert_depth, z_board_top+pillar_short-eps);
  translate([se_post[0],se_post[1],z_board_top+pillar_short-eps])
    cylinder(d=insert_hole, h=insert_depth);
  face_type();
}

// THE INTERIOR ANTENNA LEGEND — and the "scratches" on the east elevation.
//
// The keep-out is annotated on the face plate's INNER surface so nobody
// optimises it away (REVB-INTERFACE 6.4 asks for exactly this). An interior
// label has one hard requirement beyond being readable: IT MAY NEVER REACH
// THE OUTSIDE OF THE OBJECT. This one did, for as long as it has existed.
//
// "NO METAL - ANTENNA" set on ONE line in Michroma at cap 2.6 is 53.8 mm
// long. Laid at -45 deg from model (75.20, 67.50) its bounding box ran to
// x 114.36 — 6.96 mm PAST the east wall at W 107.40 — so its last glyphs
// left the face plate entirely and cut through the deck's brim land
// (x 106.20, z 22.80..23.20) and its 45 deg face bevel. Seen from the east
// at a grazing angle that is three dark nicks in the deck margin north of
// the rocker: the marks the owner read as scratches in
// img/marketing/east.png. Not the Greek, not z-fighting, not tessellation
// — a 0.40 mm deboss cutting the outer skin, and a real hole in a 1.60 mm
// plate as well as a cosmetic defect. Repo error #30.
//
// Fixed twice, because one number is not a fix for a whole defect class:
//
//   1. TWO LINES. 23.9 mm long instead of 53.8, at the SAME 2.60 mm cap
//      (which is what keeps Michroma's 0.129 x cap stem printable) and the
//      same -45 deg. The angle is not decoration: it parallels the board's
//      NE chamfer, board (70,0)->(96,26), which is the edge the ESP32
//      module's antenna overhangs. Rotating or straightening the label
//      would lose that.
//   2. A CLIP. The prism is intersected with the face plate's own interior
//      footprint less 1.0 mm, so no future edit to the string, the cap
//      height or the anchor can breach the skin again. The clip is the
//      permanent fix; the two lines are only what makes it never bite.
ant_txt  = ["NO METAL", "ANTENNA"];
ant_cap  = 2.6;                       // true mm, Michroma
ant_lead = 3.6;                       // line pitch, perpendicular to the run
module antenna_legend()
  intersection() {
    translate([bx(72), by(10), z_face_in-eps]) rotate([0,0,-45])
      linear_extrude(0.4+eps)
        for (i = [0:len(ant_txt)-1])
          translate([0, -i*ant_lead])
            text(ant_txt[i], size=ant_cap*fs_michr, font="Michroma",
                 valign="center");
    translate([0,0,z_face_in-1]) ex(3) offset(r=-1.0) cav_2d(cav_neck-wall);
  }

module fcut(depth) translate([0,0,H-depth]) ex(depth+eps) children();
module ft(txt, x, y, cap, fnt, ratio)
  translate([x,y]) text(txt, size=cap*ratio, font=fnt,
                        halign="left", valign="baseline");

// The type, as geometry. Called twice: once as a cut (the deboss) and once
// as an ink layer for the renders, because the product's colour comes from
// a filament swap at Z 0.60 and a single-colour render cannot show it.
module type_cyan() offset(r=type_fat) {
    ft("KYBOS",     nm_x,  bl_lock, cap_kyb, "Audiowide", fs_audio);
    ft("QREG-2000", qrg_x, bl_lock, cap_qrg, "Audiowide", fs_audio);
    // tier-1 descriptor, on its own baseline under the lockup. Ends at
    // model x 73.9; the keycap's west flank is 77.2. See [4].
    ft(desc_txt, nm_x, bl_desc, cap_desc, "Audiowide", fs_audio);
    // the horizon, drawn on the face as rev A drew it — and interrupted by
    // the collapse key's west flank exactly as rev A's beltline was
    // interrupted by the rocker crown
    translate([nm_x, hz_y - hz_w/2]) square([hz_end - nm_x, hz_w]);
}
module type_dark() offset(r=type_fat)
  translate([grk_r, bl_grk])
    text("ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ", size=cap_grk*fs_jura, font="Jura",
         halign="right", valign="baseline");

module face_type() {
  fcut(cut_cyan) type_cyan();
  fcut(cut_dark) type_dark();
}

// THE HORIZON IS NOW A PHYSICAL, COLOURED, CONTINUOUS BAND — and it is
// free, because of where the seam already is.
//
// Both shells print with their seam edge as their LAST layers: the top
// shell face-down (print z = H - model z) and the base floor-down (print
// z = model z). The seam is at exactly 0.5 H, so both parts are 12.30 mm
// tall to the seam and BOTH TAKE THE SWAP AT THE SAME PRINT HEIGHT:
//
//     ONE NUMBER, TWO PRINTS:  swap to Quantum Cyan at Z = 11.70 mm.
//
//   base       model z 11.70..12.30  = the reveal's LOWER 45 deg facet
//   top shell  model z 12.90..12.30  = the reveal's UPPER 45 deg facet
//
// and they meet at the parting line as one 1.2 mm band running the whole
// 373 mm perimeter. It dies into the rocker's crown, which crosses the
// seam by 0.3 mm — which is what DESIGN.md wrote down for rev A and had to
// fake with an engraved groove. What is cyan above Z 11.70 and NOT visible:
// the base's boss tops and the top shell's registration plug. Both are
// inside the closed case and cost a few centimetres of filament.
//
// This is the same swap-at-Z mechanism as cut_cyan on the face, applied to
// a horizontal band instead of a deboss floor, so the product is still one
// material and one nozzle.
//
// "AND THREE PAUSES IN TOTAL" WAS WRONG. It counted the swaps TO cyan and
// never the swaps BACK, and cut_cyan's needs one: the top shell prints face
// down and its ENTIRE visible exterior lies between print z 0 and 12.30, so
// "swap at 0.60 and never swap back" paints the deck, the wall and the
// whole object cyan. Six pauses across the two shells -- 0.60/0.80/11.70 on
// the top shell, 0.40/0.70/11.70 on the base. THIS one needs no swap back,
// which is what makes it the cheap one. SPEC.md 9 #36, and the layer height
// that lets every one of those land on a layer is 0.10 (SPEC.md 9 #37).
z_swap = z_seam - reveal;                  // 11.70 on BOTH prints
// Drawn as the two reveal facets themselves, outset 0.05 mm — NOT as an
// intersection with body(), which put two coincident surfaces in the
// preview and speckled the whole elevation with depth fighting.
module seam_ink() color("#4FC3E0") {
  frus(z_swap,  z_seam,        -0.05,        reveal-0.05);
  frus(z_seam,  z_seam+reveal,  reveal-0.05, -0.05);
}

// render-only: the swapped filament sitting in the deboss floors, so a
// picture can show a colour that in reality comes from a pause at Z 0.60
// SPLIT IN TWO, AND THE SPLIT IS THE POINT. The two ink layers on this face
// are not the same material and must not travel together: type_cyan() sits
// in a cut_cyan 0.60 mm deboss, which is BELOW the Z 0.60 filament swap and
// therefore prints Quantum Cyan; type_dark() sits in a cut_dark 0.45 mm
// deboss, which is ABOVE it and prints in BODY COLOUR, reading by shadow
// alone. (0.45 since the owner approved it on 2026-08-29, up from 0.25 --
// this comment still said 0.25 for a day after the constant moved.) The Greek line is the only thing on cut_dark.
//
// They were one module, and render_parts.scad handed the whole of it to the
// render as group "cyan" — one STL, one Quantum Cyan shader. STL export
// drops color(), so the near-black slab below arrived cyan and every
// marketing frame has shown the owner a CYAN GREEK INSCRIPTION the printed
// part will not have. Repo error #31: a render flattering the design with
// branding that does not exist. Splitting them is what makes the honest
// grouping expressible at all.
module face_ink() { face_ink_cyan(); face_ink_dark(); }
// what the swap at Z 0.60 actually lays into the deboss floors
module face_ink_cyan()
  color("#4FC3E0") translate([0,0,H-cut_cyan]) ex(cut_cyan-0.12) type_cyan();
// the Greek's BODY-COLOUR floor. For case.scad's own preview only — it must
// never be exported into the cyan group. See render_parts.scad.
module face_ink_dark()
  color("#0a0a0c") translate([0,0,H-cut_dark]) ex(cut_dark-0.08) type_dark();
// THE HAIRLINE. Render-only, and it is the one cyan surface on this object
// that NOBODY CHOSE -- it is a by-product of the swap back to body colour.
//
// cut_cyan's floor is at print Z 0.60 and the swap has to be reversed or
// the whole shell comes out cyan (SPEC 9 #36). The reversal happens at a
// print height, and between 0.60 and there the top shell's outer boundary
// is ON THE DECK'S 45 deg FACE BEVEL, which runs print 0 -> 1.40. So the
// swap band paints a ring round the face. There is no vertical facet below
// 1.40 to hide it on, so it cannot be designed away -- only sized.
//
// bevel_back is the print Z of the swap back. 0.70 / 0.80 / 0.90 are one,
// two and three layers of cyan in the glyph floors and a 0.10 / 0.20 /
// 0.30 mm ring on the bevel.
//
// DECIDED BY THE OWNER 2026-08-29, off the three renders: "aah ok then the
// middle one" -- 0.80, two layers of cyan, a 0.20 mm ring. Two layers is
// what makes the lettering read as solid cyan rather than black showing
// through a single pass, and the ring that comes with it reads as
// deliberate. This is now the SHIPPING value, not a default: SPEC 11.12 is
// closed and docs/print-profile.md 2 prints from it. 0.70 and 0.90 stay
// named above because `just hairline` still renders all three if it is
// ever reopened.
bevel_back = 0.80;
// inset of the deck's face bevel at model z, linear from ins_brim to ins_face
function deck_bev_inset(z) = ins_brim + (z - (H - deck_bev));
module bevel_ink() color("#4FC3E0") {
  z1 = H - cut_cyan;                 // print 0.60, where the cyan starts
  z0 = H - bevel_back;               // print bevel_back, where it stops
  // outset 0.05 like seam_ink(), for the same reason: coincident surfaces
  // speckle the whole elevation with depth fighting
  frus(z0, z1, deck_bev_inset(z0) - 0.05, deck_bev_inset(z1) - 0.05);
  // the keycap's own 45 deg bevel takes the identical band, because it is
  // on the same plate at the same print Z. Two rings, one swap.
  translate([bx(sw3[0]), by(sw3[1]), 0]) hull() {
    translate([0,0,H + cap_prd - bevel_back]) linear_extrude(eps)
      cap_plan(cap_prd - bevel_back - cap_riser - 0.05);
    translate([0,0,H + cap_prd - cut_cyan]) linear_extrude(eps)
      cap_plan(cap_prd - cut_cyan - cap_riser - 0.05);
  }
}

// render-only: the cyan sitting in the keycap's mark, same swap, same Z
module cap_ink() if (cap_mark != "none")
  color("#4FC3E0") translate([bx(sw3[0]), by(sw3[1]),
                              H+cap_prd-cut_cyan]) linear_extrude(cut_cyan-0.12)
    cap_mark_2d();

// render-only: the swapped filament in the marking floors. The foot seats
// and the Birth Byte outline are recesses, not marks — they stay body colour.
module under_ink()
  color(under_scheme == "white" ? "#101014" : "#4FC3E0")
    translate([0,0,0.06]) intersection() {
      reg_block();
      translate([-1,-1,0]) cube([W+2, D+2, 0.28]);
    }

// =====================================================================
// THE ROCKER, COSMETIC.  *** RENDER ONLY — NOTHING GATES ON THIS ***
// =====================================================================
// TWO MODELS OF ONE SWITCH, AND THEY MUST NEVER SWAP JOBS:
//
//   occ_rocker()   THE GATE MODEL.  fitcheck, internal and minclear
//                  measure THIS and only this. It is a box: bezel slab,
//                  body slab, three full-length terminals, two lead
//                  cylinders. It is deliberately BIGGER and SIMPLER than
//                  the part — datasheet-minimum body in a light
//                  interference fit, all three terminal positions bladed
//                  when the real part has only two, and 16.70 mm of
//                  intrusion behind the PANEL FACE when the drawing gives
//                  15.20 (see the note on rka_body_h). Conservative in
//                  every direction, which is the entire point of it.
//
//   rocker_art()   THE PICTURE MODEL. This one. Datasheet-faithful, with
//                  the bezel bevel, the paddle and its two rest positions.
//                  It is SMALLER than the occupant on every axis, so a
//                  gate that started measuring it would silently relax
//                  every clearance the occupant currently holds — and it
//                  would still report PASS while doing it. That failure
//                  has a number in this repo (#18, #22): a check that
//                  went quiet because the thing it measured got smaller.
//                  So: rocker_art() appears in assembly() and exploded(),
//                  and render_parts.scad takes the same solids split into
//                  rocker_body() / rocker_pad() / rocker_ink() — see the
//                  banner over rocker_body(). All FOUR appear in NO gate,
//                  and all four must stay out of occ_all(), shells() and
//                  probes().
//
// It is a render-only module in exactly the sense seam_ink() and
// face_ink() are: colour and shape that a picture needs and an STL of a
// printed part must never contain.
//
// ---------------------------------------------------------------------
// WHERE EVERY NUMBER CAME FROM.  docs/datasheets/RS601HL-rocker.pdf,
// drawing RS601HL-1010011BB dated 2015.12.22, one sheet, four views.
//
// DIMENSIONED ON THE DRAWING (read off the leader, not scaled):
//   15.00 x 10.50   bezel flange, front view
//   14.90            bezel long axis, side view (0.10 under the front
//                    view's 15.00 — a draft or a rounding; the flange is
//                    modelled at the dimensioned 15.00)
//    1.50            bezel height, proud of the panel
//   13.70 +0/-0.1    body long axis      }  the cut-out this case carries
//    9.00 +0/-0.2    body short axis     }  is 13.65 x 9.05
//   10.20            panel face -> bottom of the terminal shoulders
//   11.70            bezel TOP face -> bottom of the terminal shoulders
//   16.70            bezel TOP face -> terminal tips
//    6.50            blade length, from the body's bottom face
//    0.40 +-0.03     blade thickness
//    3.70 +-0.10     blade width
//    5.00            terminal pitch, 13.20 across all three
//    8.40            shoulder span on the 9.00 axis
//
// DERIVED FROM THOSE, and it corrects a number this repo already had
// wrong once. SPEC 9 and the occupant block above both say "TOTAL behind
// the bezel face = 10.20 + 6.50 = 16.70". That adds two figures that are
// measured from different data. 10.20 starts at the PANEL face; 6.50
// starts at the BODY's bottom face, 1.50 higher than the shoulders end;
// and 16.70 starts at the bezel's TOP face, 1.50 proud of the panel. The
// chain that closes is:
//        1.50  bezel, proud of the panel
//      + 8.70  body, panel face to the body's bottom face   (11.70-1.50-1.50)
//      + 1.50  terminal shoulders                           (6.50-5.00)
//      + 5.00  bare blade beyond the shoulders              (16.70-11.70)
//      = 16.70 from the bezel top face  == the drawing's own 16.70
// so the real intrusion BEHIND THE PANEL is 15.20, not 16.70. The
// occupant models 16.70 behind the panel and is therefore 1.50 mm
// conservative. THAT IS LEFT EXACTLY AS IT IS. The error was in the
// safe direction, the gates are green against the pessimistic figure,
// and shrinking an occupant to match a drawing is how a gate stops
// checking. Logged, not "fixed".
//
// SCALED off the drawing at 63.2 px/mm (600 dpi render of the sheet;
// the 15.00, 10.50, 14.90 and 1.50 leaders all reproduce to +-0.06 mm at
// that scale). NOT dimensioned, so treat as +-0.1:
//   12.10 x 8.00    bezel top face, i.e. where the bevel ends
//    0.70           straight skirt below the bevel
//   10.60 x 6.40    the paddle window through the bezel
//   the paddle silhouette in rka_prof, below
//    2.30           IEC symbol size, 0.35 stroke
//
// GUESSED, and flagged as such because a render that invents proportions
// is the cosmetic form of the same failure:
//    5.90           paddle width, i.e. 0.25 mm of clearance a side in the
//                   6.40 window. The drawing dimensions the window, never
//                   the paddle. WAS 6.20 (0.10 a side) and that number was
//                   not survivable: it is INSIDE the moulding tolerance of
//                   the two parts it separates. The bezel window and the
//                   paddle are separate ABS mouldings, and a general
//                   commercial tolerance on a 6 mm feature in ABS is about
//                   +-0.08 mm each — so a nominal 0.10 gap closes on a bad
//                   pair before the paddle has swung at all, and this part
//                   has to ROCK through that gap for its rated life.
//                   0.25 a side is the smallest gap that survives both
//                   tolerances plus the swing. STILL A GUESS — no RS601HL
//                   has been on a caliper here — but an argued one rather
//                   than the tightest number that fitted.
//
//                   IT IS ALSO WHAT THE RENDER WAS MISSING. The east crop
//                   resolves 21.4 px/mm, so the old 0.10 gap was 2 px of
//                   slot — below what Cycles puts a shadow into at 192
//                   samples with AgX on a black-on-black subject. The
//                   paddle therefore met the bezel with no dark line
//                   anywhere along it and read as MOULDED INTO the bezel,
//                   i.e. painted on. At 0.25 the slot is 5 px and it is
//                   the single strongest cue in the frame that the paddle
//                   is a separate part that moves. The number is a
//                   mechanical correction that happens to fix a picture,
//                   not a picture tweak.
//    2.00           how far the paddle's hidden body reaches into the
//                   case. It is behind an opaque bezel in every view; it
//                   exists so the window does not read as a hole.
//    +-1.70         symbol positions along the paddle. The front view
//                   projects them to +3.08 and -1.08 of the window centre —
//                   symmetric about the VISIBLE face's centre, not the
//                   window's, because the tilt foreshortens the raised half.
//                   The true arc positions cannot be recovered without the
//                   travel angle, which the drawing does not give. 1.70 is
//                   the largest value that keeps the circle wholly on the
//                   paddle's top face instead of wrapping its raised lip.
//    the snap barbs are a plain wedge. The drawing shows a serrated
//    multi-step ratchet (it has to grip 0.70..2.00 mm of panel). Both
//    barbs are inside a closed case and appear in no view.
// ---------------------------------------------------------------------
rka_flange   = [15.00, 10.50];   // dimensioned, front view
rka_flange_t =  1.50;            // dimensioned
rka_skirt_t  =  0.70;            // scaled: straight before the bevel
rka_top      = [12.10,  8.00];   // scaled: bevel top outline
rka_win      = [10.60,  6.40];   // scaled: paddle window
rka_body     = [13.70,  9.00];   // dimensioned (nominal, not the min the
                                 // occupant uses)
rka_body_h   =  8.70;            // derived, see the chain above
rka_sh_h     =  1.50;            // shoulder height  (6.50 - 5.00)
rka_sh_w     =  1.04;            // scaled: one shoulder block
rka_sh_z     =  8.40;            // dimensioned: shoulder span, 9.00 axis
rka_blade    = [ 0.40, 3.70];    // dimensioned
rka_blade_l  =  6.50;            // dimensioned, from the body bottom face
rka_pitch    =  5.00;            // dimensioned
rka_pad_w    =  5.90;            // GUESS, argued above (was 6.20)
rka_pad_in   =  2.00;            // GUESS: hidden body depth
rka_sym_d    =  2.30;            // scaled
rka_sym_t    =  0.35;            // scaled: stroke
rka_sym_u    =  1.70;            // GUESS: symbol position along the paddle
rka_ink_t    =  0.06;            // pad-printed film, for the render only

// THE PADDLE SILHOUETTE, traced off the side view (14.90 view) at
// 63.2 px/mm. [u, w]: u along the switch's long axis from the bezel
// centre, w ABOVE the bezel's top face. The drawing's own rest position.
rka_prof = [
  [-4.56, 0.00], [-4.32, 0.73], [-4.00, 1.27], [-3.69, 1.74],
  [-3.37, 2.17], [-3.05, 2.36], [-2.74, 2.17], [-2.42, 1.99],
  [-2.10, 1.84], [-1.79, 1.68], [-1.47, 1.53], [-1.16, 1.39],
  [-0.84, 1.25], [-0.52, 1.14], [-0.21, 1.01], [ 0.11, 0.90],
  [ 0.43, 0.81], [ 0.74, 0.71], [ 1.06, 0.62], [ 1.38, 0.54],
  [ 1.69, 0.46], [ 2.01, 0.40], [ 2.33, 0.33], [ 2.64, 0.27],
  [ 2.96, 0.22], [ 3.27, 0.17], [ 3.59, 0.14], [ 3.91, 0.11],
  [ 4.40, 0.00]];

// WHICH WAY UP THE SWITCH IS RENDERED, and it is not a detail.
//
// The drawing shows the switch OFF. The front view puts the circle at
// -3.08 and the bar at +1.08 of the window centre, and the side views put
// the RAISED end on the bar's side — so the half that is pressed IN is
// the circle's, and a pressed circle is IEC 60417-5008, OFF.
//
// Every marketing frame in enclosure/img/marketing shows this product
// LIT: five emitting pips and 373 mm of live cyan seam. A lit device
// with its power switch standing in the off position is wrong in the way
// people notice without being able to say why. So the render mirrors the
// drawn profile and shows the BAR pressed: IEC 60417-5007, ON.
//
// rka_bar_south places the bar at the south end of the east wall. The
// east wall is seen from +x, so north falls on the viewer's RIGHT and the
// bar lands on the left — the side an I/O rocker conventionally carries
// it. Nothing electrical depends on this: the RS601HL is a 2-pole ON-OFF
// wired to J4 through two leads and it has no preferred hand.
//
// The two rest positions of a rocker ARE mirror images of each other, so
// "on" is the drawn silhouette mirrored in u. The SYMBOLS are not mirrored
// with it: they are printed on the paddle and stay on their own half while
// it rocks. That is why rka_marks() takes the flip and re-derives the film
// from the flipped surface, instead of the paddle and its marks sharing one
// mirror() — which would have slid the bar to the other end of the switch
// every time the state changed, and looked plausible doing it.
rka_state     = "on";     // "on" | "off" — which half of the paddle is IN
rka_bar_south = true;     // which END OF THE WALL the bar sits at
rka_on = (rka_state == "on");

// The paddle in section, in the local rocker frame: +x along the wall, +y
// INTO the case, panel face at y = 0. The traced profile is a proud height
// above the bezel's TOP face, so it lands at y = -rka_flange_t - w. The last
// two points close it off inside the case, where nothing can see it.
module rka_paddle_2d()
  polygon(concat([for (p = rka_prof) [p[0], -rka_flange_t - p[1]]],
                 [[rka_prof[len(rka_prof)-1][0], rka_pad_in],
                  [rka_prof[0][0],               rka_pad_in]]));

module rka_paddle(flip=false)
  mirror([flip ? 1 : 0, 0, 0])
    translate([0, 0, -rka_pad_w/2]) linear_extrude(rka_pad_w) rka_paddle_2d();

// The two IEC marks, in the paddle's own plane: x along the switch, y is
// model z. Circle = 60417-5008 OFF, bar = 60417-5007 ON. Their u positions
// are fixed to the part and never mirror.
module rka_syms_2d() {
  translate([ rka_sym_u, 0])
    difference() { circle(d=rka_sym_d, $fn=48);
                   circle(d=rka_sym_d-2*rka_sym_t, $fn=48); }
  translate([-rka_sym_u, 0]) square([rka_sym_d, rka_sym_t], center=true);
}

// A film of rka_ink_t sitting ON the paddle's curved face, built as the
// outward shell of the paddle clipped to the symbols — so the marks follow
// the curve instead of floating on a plane through it. They are pad-printed
// in reality, hence their own solid and their own shader, not a deboss.
// The film is an offset of the paddle's own SECTION, not the paddle
// translated along -y. A translated copy makes a shell whose thickness is
// t/cos(slope), which blows up where the section turns towards the panel
// normal — and the paddle's raised end turns hard. The first cut did it that
// way and the circle came out as three disconnected arcs. offset() in 2D is
// uniform everywhere on the profile by construction. The prism is clipped to
// y <= -1.4 so it can only find the OUTWARD face: the paddle's whole top
// surface lives at y <= -rka_flange_t, and its closing underside at +2.00.
module rka_paddle_shell(flip=false, t=0.06)
  mirror([flip ? 1 : 0, 0, 0])
    translate([0, 0, -rka_pad_w/2]) linear_extrude(rka_pad_w)
      difference() { offset(r=t, $fn=16) rka_paddle_2d(); rka_paddle_2d(); }

module rka_marks(flip=false)
  intersection() {
    translate([0, -1.4, 0]) rotate([90, 0, 0]) linear_extrude(8) rka_syms_2d();
    rka_paddle_shell(flip, rka_ink_t);
  }

module rka_switch() {
  // bezel: 0.70 of straight skirt, then the bevel out to the top face,
  // with the window cut through the lot
  difference() {
    union() {
      translate([-rka_flange[0]/2, -rka_skirt_t, -rka_flange[1]/2])
        cube([rka_flange[0], rka_skirt_t, rka_flange[1]]);
      hull() {
        translate([-rka_flange[0]/2, -rka_skirt_t-0.01, -rka_flange[1]/2])
          cube([rka_flange[0], 0.01, rka_flange[1]]);
        translate([-rka_top[0]/2, -rka_flange_t, -rka_top[1]/2])
          cube([rka_top[0], 0.01, rka_top[1]]);
      }
    }
    translate([-rka_win[0]/2, -rka_flange_t-1, -rka_win[1]/2])
      cube([rka_win[0], rka_flange_t+1.01, rka_win[1]]);
  }
  // body
  translate([-rka_body[0]/2, 0, -rka_body[1]/2])
    cube([rka_body[0], rka_body_h, rka_body[1]]);
  // terminal shoulders: three positions, two blocks each, a blade-width
  // slot between them
  for (i = [-1, 0, 1]) for (s = [-1, 1])
    translate([i*rka_pitch + s*rka_blade[0]/2 + (s < 0 ? -rka_sh_w : 0),
               rka_body_h, -rka_sh_z/2])
      cube([rka_sh_w, rka_sh_h, rka_sh_z]);
  // BLADES AT POSITIONS 1 AND 2 ONLY. The drawing fits two: the third
  // shoulder pair is moulded and empty, because the part is a 2-pole
  // ON-OFF and terminal 3 is not used. occ_rocker() models all three,
  // which is the conservative reading and stays.
  for (i = [-1, 0])
    translate([i*rka_pitch - rka_blade[0]/2, rka_body_h, -rka_blade[1]/2])
      cube([rka_blade[0], rka_blade_l, rka_blade[1]]);
  // panel barbs, simplified — see the note above
  for (s = [-1, 1])
    translate([s*rka_body[0]/2, 0, -2.5]) linear_extrude(5.0)
      polygon([[0, 1.2], [s*0.45, 2.6], [0, 4.0]]);
}

// Mounting. The bar sits at u = -rka_sym_u on the part, and rk_place() maps
// local +x to model NORTH on the east wall, so the part as drawn already
// puts the bar SOUTH. Asking for it north is the physical act of turning the
// switch 180 deg in its own hole — a rotation about the panel normal, not a
// mirror, because the blades go round with it.
module rka_mount() rotate([0, rka_bar_south ? 0 : 180, 0]) children();

// The one placement chain, written once. Everything cosmetic about the
// rocker hangs off this, so a seat change cannot move three of four pieces.
module rka_at() rk_place() translate([0, 0, rk_cz]) rka_mount() children();

// *** STILL RENDER ONLY. NOTHING GATES ON ANY OF THE FOUR. ***
//
// rocker_art() is the whole switch and is what assembly() and exploded()
// draw. The two below are the SAME solids split at the line the real part
// is split at, and they exist for one reason: the marketing rig gives one
// material per STL, and the RS601HL's bezel and paddle are two different
// mouldings off two different tool finishes.
//
//   rocker_body()  bezel + body + shoulders + blades + barbs. The bezel's
//                  outer face is a TEXTURED tool surface — a gloss bezel
//                  on a panel switch shows every fingerprint, so nobody
//                  makes one. Matte.
//   rocker_pad()   the paddle alone. It is the touched face, moulded in a
//                  POLISHED cavity, and it is the only part of this switch
//                  that is meant to catch a light.
//
// Their union is rocker_art() exactly — same modules, same frame, no
// duplicated placement — so the two groups cannot drift from the assembly
// view. Giving them one shader was what made the switch read as an
// EXTRUSION OF THE CASE rather than a bought part sitting in a hole: the
// bezel and the paddle differed only in being the same black, and the eye
// had nothing but a silhouette to separate them with. See tools/render.py.
module rocker_body() rka_at() rka_switch();
module rocker_pad()  rka_at() rka_paddle(rka_on);

module rocker_art()
  rka_at() { rka_switch(); rka_paddle(rka_on); }

module rocker_ink()
  rka_at() rka_marks(rka_on);

module tile_web_2d()
  union() {
    hull() { translate([bx(pips[0][0]),by(pips[0][1])]) circle(d=tile_arm);
             translate([bx(pips[4][0]),by(pips[4][1])]) circle(d=tile_arm); }
    hull() { translate([bx(pips[1][0]),by(pips[1][1])]) circle(d=tile_arm);
             translate([bx(pips[3][0]),by(pips[3][1])]) circle(d=tile_arm); }
  }

// =====================================================================
// [10] Small parts
// =====================================================================
// The key's face in plan, inset by i. A TRUE offset — the corner ARC grows
// with the inset and the corner CENTRE does not move, the same rule the
// case bevel stack and the plateau are drawn by.
module cap_plan(i=0)
  if (cap_cr > 0) offset(r=cap_cr-i)
       square([cap_w-2*cap_cr, cap_d-2*cap_cr], center=true);
  else square([cap_w-2*i, cap_d-2*i], center=true);

// The cyan mark, cap-local, clipped to the key's TOP FACE so it can never
// run off onto the 45 deg bevel: a swap-at-Z floor has to be one flat plane
// at one height or it is not one colour.
module cap_mark_2d() intersection() {
  cap_plan(cap_bev);
  if (cap_mark == "dot") circle(d=mark_pip_d);
  else if (cap_mark == "ring")
    difference() { circle(d=mark_pip_d); circle(d=mark_pip_d-1.8); }
  else if (cap_mark == "rule")
    translate([0, hz_y - sw3_my])
      square([cap_w, hz_w + 2*type_fat], center=true);
  else circle(d=0.001);          // unreachable: cap() guards on "none"
}

module cap() {
  // A top-hat keycap: the face overhangs its aperture by 0.65 mm all round,
  // so the 0.35 mm sliding gap is covered instead of being a visible slot.
  // That also deletes the retention flange rev A needed — a cap wider than
  // its hole cannot fall through, and it lifts off from outside for service.
  fw = cap_w; fd = cap_d;
  translate([bx(sw3[0]), by(sw3[1]), 0]) {
    if (cap_style == "asbuilt") difference() {
      hull() {
        translate([0,0,H-face_t]) linear_extrude(eps)
          square([fw, fd], center=true);
        translate([0,0,H+cap_prd-eps]) linear_extrude(eps)
          square([fw-2*cap_prd, fd-2*cap_prd], center=true);
      }
      // THE DIMPLE. r 8.75 centred 8.40 above the top face meets that face
      // on a Ø4.90 circle and is 0.35 mm deep: a scoop a fifth of the key
      // wide, not the finger dish it was drawn as. It is also the one
      // feature on this part that cannot print cleanly — the key prints
      // TOP FACE DOWN, so the dimple is a void in the first layers of the
      // show surface and has to be bridged. Kept here because "asbuilt" is
      // the reference; deleted in every other style.
      translate([0,0,H+cap_prd+8.4]) sphere(r=8.75);   // shallow dish
    }
    // ---- THE PLUG ---------------------------------------------------
    // The brim used to be extruded from H - face_t, which put a ring of
    // keycap INSIDE the face plate's own 1.60 mm -- 320.68 mm3 of it, on
    // every style. No gate could see it: fitcheck intersects the UNION of
    // the shells with the occupants, and cap() and top() are both shells,
    // so shell-versus-shell was outside every check this file had. Lifting
    // the brim to H fixed the interference and left 0.00 mm of rest gap
    // against 3.00 mm of Choc travel -- the face plate became the travel
    // stop and the switch never reached its 1.50 mm actuation point.
    // SPEC 9 #28, and the plug is what closes it.
    else union() {
      difference() {
        union() {
          // full width from cap_bot to the riser top: the plug's flank IS
          // the bearing surface, running in the aperture wall
          translate([0,0,cap_bot]) linear_extrude(H + cap_riser - cap_bot)
            cap_plan(0);
          // then 45 deg, exactly as the plateau and the deck do it
          hull() {
            translate([0,0,H+cap_riser]) linear_extrude(eps) cap_plan(0);
            translate([0,0,H+cap_prd-eps]) linear_extrude(eps)
              cap_plan(cap_bev);
          }
        }
        // HOLLOW. Solid, this plug is 2.6 cm3 of PETG for a part that has
        // to be light on a 1.20 x 3.00 stem. It prints TOP FACE DOWN, so
        // the cavity opens UPWARD in print space and bridges nothing.
        translate([0,0,cap_bot-eps])
          linear_extrude(H + cap_prd - cap_skin - cap_bot + eps)
            cap_plan(cap_wall);
        // the cyan mark: a deboss of exactly cut_cyan, flat floor, one Z
        if (cap_mark != "none")
          translate([0,0,H+cap_prd-cut_cyan]) linear_extrude(cut_cyan+eps)
            cap_mark_2d();
      }
      // ---- THE CHOC MOUNT, which the cap did not have ----------------
      // A boss hung from the top skin, with TWO blind pockets whose
      // CEILING sits on the stem tops at rest. It overlaps the skin by
      // 0.20 rather than meeting it on a shared plane: coincident-plane
      // contact is two Nef volumes, not one, and this file has shipped
      // that bug before (SPEC 9 #23).
      difference() {
        translate([0,0,cap_boss_z0])
          linear_extrude(H + cap_prd - cap_skin - cap_boss_z0 + 0.20)
            square(cap_boss, center=true);
        for (sx = [-1, 1])
          translate([sx*choc_pitch/2, 0, cap_boss_z0 - eps])
            linear_extrude(cap_stem_eng + eps)
              square([choc_post[0] + cap_stem_fit,
                      choc_post[1] + cap_stem_fit], center=true);
      }
    }
  }
}

// =====================================================================
// THE DIE PLATEAU — the one thing on this object that is the product
// =====================================================================
// Printed TOP FACE DOWN. Reading up from the bed: the 33.08 x 33.08 top
// face, then a 45 deg flare out to the 36.28 base at the face plane, then
// the four snap legs. Nothing on it exceeds 45 deg and nothing needs support.
// It is the same 1.40 mm bevel as the face's own deck_bev, so the object
// has one chamfer used at two scales — the plateau rhymes with the deck
// it sits inside instead of arguing with it.
// A TRUE offset: the corner ARC grows with the inset, the corner CENTRE
// does not move. Offsetting the centres instead is the same mistake that
// put a 0.5 mm bulge on the case's own bevel stack (ext_2d, above).
module die_2d(i=0)
  hull() for (q = [[-1,-1],[1,-1],[-1,1],[1,1]])
    translate([q[0]*(plat_top/2 - plat_r), q[1]*(plat_top/2 - plat_r)])
      circle(r = plat_r + i);

module die() translate([bx(pip_c[0]), by(pip_c[1]), 0]) {
  difference() {
    union() {
      // riser: a 0.40 mm vertical wall at the face, full base width
      translate([0,0,H]) linear_extrude(plat_riser+eps) die_2d(plat_bev);
      // bevel: 45 deg from the riser's top in to the 33.08 x 33.08 face
      hull() {
        translate([0,0,H+plat_riser])         linear_extrude(eps) die_2d(plat_bev);
        translate([0,0,H+plat_h-eps])         linear_extrude(eps) die_2d(0);
      }
      // snap legs, down through the face
      // Legs point DOWN from the plateau's base. Printed top-face-down
      // they point UP off the bed: plain vertical prisms, then a barb that
      // is a 45 deg wedge either way, so it drives through the face slot
      // and cannot back out. Nothing on this part is a support case.
      for (l = plat_legs) {
        sgn = l[1] > 0 ? 1 : -1;
        translate([l[0], l[1], H - plat_leg_l])
          linear_extrude(plat_leg_l + eps) square(plat_leg, center=true);
        // barb: a 2*plat_barb tall diamond on the leg's outboard flank,
        // its widest point 1.7 mm below the face's inner plane
        hull() for (k = [[0,0],[sgn*plat_barb, plat_barb],[0, 2*plat_barb]])
          translate([l[0], l[1] + sgn*plat_leg[1]/2 + k[0],
                     H - plat_leg_l + 0.6 + k[1]])
            cube([plat_leg[0], eps, eps], center=true);
      }
    }
    // five bores, each with a 45 deg countersink at the top face that the
    // tile's crown fills. Printed top-down this reads as a hole that
    // NARROWS going up from the bed: a 45 deg self-supporting overhang.
    for (q = pip_local()) translate([q[0], q[1], 0]) {
      translate([0,0,H-1]) cylinder(d=pip_d+0.20, h=plat_h+2);
      translate([0,0,H+plat_h-pip_cs])
        cylinder(d1=pip_d+0.20, d2=pip_crown_d+0.20, h=pip_cs+eps);
    }
  }
}
function pip_local() = [for (p = pips) [bx(p[0])-bx(pip_c[0]),
                                        by(p[1])-by(pip_c[1])]];

// One tooth: a trapezoidal prism, open at the web's inner face and
// narrowing to the flat root. Extruded ACROSS the arm, so it presents a
// continuous 45 deg face to anything travelling along it.
module tile_gv_tooth() {
  w = tile_gv_root + 2*tile_gv_d/tan(tile_gv_face);
  hull() {
    translate([0,0,z_face_in-eps]) linear_extrude(eps)
      square([w, tile_gv_len], center=true);
    translate([0,0,z_face_in+tile_gv_d]) linear_extrude(eps)
      square([tile_gv_root, tile_gv_len], center=true);
  }
}

// FOUR BARRIERS, one per arm segment. The web is two diagonals — NW-SE and
// NE-SW — so every corner pip reaches the centre pip along its own segment
// and there are four places a photon can cross. Each barrier sits at the
// midpoint of its segment and is turned to face along it, so the teeth are
// perpendicular to the direction light actually travels.
module tile_grooves()
  for (p = [pips[0], pips[1], pips[3], pips[4]]) {
    a = [bx(p[0]),         by(p[1])];
    b = [bx(pips[2][0]),   by(pips[2][1])];
    translate([(a[0]+b[0])/2, (a[1]+b[1])/2, 0])
      rotate([0, 0, atan2(b[1]-a[1], b[0]-a[0])])
        for (i = [0 : tile_gv_n-1])
          translate([(i - (tile_gv_n-1)/2) * tile_gv_pitch, 0, 0])
            tile_gv_tooth();
  }

module tile() difference() {   // translucent quincunx — the only translucent part
  union() {
  translate([0,0,z_face_in]) linear_extrude(tile_web) tile_web_2d();
  ph = plat_h;
  for (p = pips) {
    // shaft: through the face and the plateau
    bcyl(p, pip_d-0.15, face_t + ph, z_face_in-eps);
    // crown, in TWO cones and no cylinder — see pip_top_d in [4] for why
    // the cylinder had to go (it was -0.20 mm tall and vanished). Up from
    // the shaft: a 45 deg skirt out to pip_crown_d, arriving exactly at the
    // plateau's top face and filling the plateau's countersink; then a
    // 45 deg return over the whole proud height to a pip_top_d top face.
    // That top face is the bed surface when this part prints boss-down.
    translate([bx(p[0]), by(p[1]), 0]) {
      translate([0,0,H+ph-pip_cs])
        cylinder(d1=pip_d-0.15, d2=pip_crown_d-0.15, h=pip_cs);
      translate([0,0,H+ph])
        cylinder(d1=pip_crown_d-0.15, d2=pip_top_d-0.15, h=pip_crown_h);
    }
  }
  }
  tile_grooves();
}

module gauge() {  // go / no-go plug gauge for the rocker cut-out (a tool)
  translate([-30,-20,0]) {
    cube([rk_cut[0], rk_cut[1], 6]);                    // GO
    translate([0,0,6]) cube([rk_cut[0]+6, rk_cut[1]+6, 3]);
    translate([25,0,0]) cube([rk_cut[0]+0.10, rk_cut[1]+0.10, 6]); // NO-GO
    translate([25,0,6]) cube([rk_cut[0]+6, rk_cut[1]+6, 3]);
  }
}

// =====================================================================
// [11] Occupants
// The generated half comes from the board file. The wall-mounted half
// CANNOT: gen_occupants.py reads footprints, and a switch screwed to a
// wall is not a footprint. Rev A's two rocker defects had to be found by
// hand on a physical build for exactly this reason. Declared below, by
// hand, from the datasheet cited in [3] — and therefore ABLE TO DRIFT,
// which is disclosed in docs/EU-COMPLIANCE.md 4.5.
// =====================================================================
// (the `include` itself is at the TOP of this file, not here: [2] reads its
// board anchors out of OCC_ANCHOR via occ_anchor(), and OpenSCAD resolves an
// included file's variables at the point the include appears, so including
// it down here left OCC_ANCHOR undef for every use above -- the anchor
// lookup asserted on its own success case.)

// LIVENESS ON THE OCCUPANT MODEL, same reasoning as probes() in [12b].
// `internal` is occupant-vs-occupant, so an EMPTY occupants.scad passes it
// perfectly — nothing can collide with nothing. The generator already knows
// what it wrote; this is the model refusing to run against a file that has
// silently lost the parts the design turns on. Named parts, not just a
// count, because a truncated file can have the right length.
function occ_has(list, ref) = len([for (o = list) if (o[0] == ref) 1]) > 0;

// BOARD ANCHORS ARE READ FROM THE BOARD, not typed here. Four of them
// (rt1, bz1, j3, j4_built) used to be literals in [2] because back-side SMT
// has no F.SilkS and so never reached OCC_TOP -- so the board could move a
// part and every gate would still pass, checking the enclosure against its
// own number instead of against the board. That is the silent drift channel,
// and A4 (RT1 -> 45,37) is the ask that walked straight into it. Now the
// generator emits OCC_ANCHOR for every footprint on both sides and this
// looks them up, so a board move either propagates or fails loudly.
function occ_anchor(ref) =
  let (h = [for (a = OCC_ANCHOR) if (a[0] == ref) [a[1], a[2]]])
  assert(len(h) == 1,
    str("occupants.scad has no anchor for ", ref,
        " -- the enclosure is positioned against it. Regenerate with ",
        "`just occupants`, and if the part has been deleted from the board ",
        "the enclosure needs a design decision, not a default."))
  h[0];
assert(len(OCC_TOP) >= 7 && len(OCC_BOT) >= 6,
  str("occupants.scad is short: ", len(OCC_TOP), " top-side bodies and ",
      len(OCC_BOT), " solder joints, expected at least 7 and 6. ",
      "Regenerate with `just occupants`."));
assert(occ_has(OCC_TOP,"U1") && occ_has(OCC_TOP,"J3") && occ_has(OCC_TOP,"J4")
    && occ_has(OCC_TOP,"SW3") && occ_has(OCC_BOT,"SW3") && occ_has(OCC_BOT,"J2"),
  "occupants.scad is missing a part the enclosure is designed around (U1, J3, J4, SW3 top, SW3 joints, or J2 joints). Regenerate with `just occupants`.");

module occ_board()
  translate([0,0,z_board_bot]) linear_extrude(board_t) board_2d();

// U1's generated occupant is the BOUNDING BOX of a part rotated 45 degrees,
// so it overstates the module by up to 3.6 mm on the diagonal — enough to
// paint the reserved support post at (70,20) as a collision, when the
// interface doc measures 3.04 mm of real clearance to the module body.
// Drawn here as the true rotated square plus the radiator quad instead.
// Worth carrying back into gen_occupants.py: any non-cardinal rotation has
// this problem, and U1 is the only 315-degree part on the board.
u1_c    = [79.288, 16.712];        // REVB-INTERFACE 2, FROZEN
u1_side = 17.25/sqrt(2);           // 12.198, the square before rotation
radiator = [[78.58,8.09],[87.91,17.42],[91.84,13.49],[82.51,4.16]];
module occ_u1() {
  translate([bx(u1_c[0]), by(u1_c[1]), z_board_top]) rotate([0,0,45])
    linear_extrude(2.6) square([u1_side, u1_side], center=true);
  translate([0,0,z_board_top]) linear_extrude(1.0)
    polygon([for (p = radiator) [bx(p[0]), by(p[1])]]);
}

// A1' MOVED BY NAME. gen_occupants.py reads the PCB, and the PCB has not
// taken A1' yet, so every SW3 body and solder joint in occupants.scad is
// 4.09 west and 5.00 north of where this enclosure is built for. A1' is a
// rigid footprint translation at unchanged orientation, so applying the
// same translation to SW3's occupants is exact — and it is a NO-OP the day
// the board moves, because sw3_shift is then [0,0]. Without this the gates
// are a false pass: the reaction post, the guide skirt and the aperture all
// moved and the thing they have to clear did not.
module sw3_move()
  translate([sw3_shift[0], -sw3_shift[1], 0]) children();

module occ_components() {
  occ_u1();
  for (o = OCC_TOP) if (o[0] != "U1")
    if (o[0] == "SW3") sw3_move()
      translate([bx(o[1]), by(o[4]), z_board_top])
        cube([o[3]-o[1], o[4]-o[2], o[5]]);
    else
      translate([bx(o[1]), by(o[4]), z_board_top])
        cube([o[3]-o[1], o[4]-o[2], o[5]]);
  for (o = OCC_BOT)
    if (o[0] == "SW3") sw3_move()
      translate([bx(o[1]), by(o[4]), z_board_bot-o[5]])
        cube([o[3]-o[1], o[4]-o[2], o[5]]);
    else
      translate([bx(o[1]), by(o[4]), z_board_bot-o[5]])
        cube([o[3]-o[1], o[4]-o[2], o[5]]);
  // 2.0 mm everything-else blanket, minus the documented-bare zones
  difference() {
    translate([0,0,z_board_top]) linear_extrude(2.0)
      offset(r=-1.5) board_2d();
    for (p = concat(holes4,[H5,post_nm])) bcyl(p, boss_od+0.6, 6, z_board_top-1);
    for (p = [tp8,tp9])  bcyl(p, 6.0, 6, z_board_top-1);
    for (p = pips)       bcyl(p, 5.0, 6, z_board_top-1);
    translate([bx(sw3[0]),by(sw3[1]),z_board_top-1])
      cube([17,17,6], center=false);
  }
}

// The keycap's stem socket necessarily interpenetrates the switch it rides
// on. Rev A hid the same fact by shortening SW3's occupant; this is the
// explicit version — a designed interference, subtracted BY NAME so it is
// visible in the source rather than fudged into a height.
module stem_clearance()
  translate([bx(sw3[0])-4.5, by(sw3[1])-3.5, z_board_top+2.5])
    cube([9.0, 7.0, 8.0]);

// BZ1 hangs below the board and the generator's blanket is top-side only.
module occ_piezo()
  translate([bx(bz1[0])-bz_sz[0]/2, by(bz1[1])-bz_sz[1]/2, z_board_bot-bz_sz[2]])
    cube(bz_sz);

module occ_cell() {
  translate([bx(cell_x0), by(cell_y0+cell_d), floor_t+cell_lift])
    cube([cell_w, cell_d, cell_t]);
  // thermal gap pad over RT1, compressed by the cell. 2.5 -> 1.75 at a
  // nominal 8.0 cell (30 %); still in contact from 7.7 to 8.3.
  translate([bx(rt1[0])-5, by(rt1[1])-5, z_board_bot-pad_t])
    cube([10,10,pad_t]);
}

// --- the rocker, from docs/datasheets/RS601HL-rocker.pdf --------------
// THIS IS THE GATE MODEL. fitcheck, internal and minclear measure it. It
// is a deliberately oversized box; the datasheet-faithful one is
// rocker_art(), it is render-only, and the two must never trade places —
// see the banner over rocker_art() for why and for what it would cost.
module occ_rocker() {
  cz = (rk_z0 + rk_z1)/2;
  rk_place() translate([0, 0, cz]) {
    translate([-rk_bez[0]/2, -rk_bez_t, -rk_bez[1]/2])
      cube([rk_bez[0], rk_bez_t, rk_bez[1]]);                 // bezel
    translate([-rk_body[0]/2, 0, -rk_body[1]/2])
      cube([rk_body[0], rk_body_d, rk_body[1]]);              // body
    for (i=[-1,0,1])                                          // 3 terminals
      translate([i*rk_term_pitch - rk_term[0]/2, rk_body_d, -rk_term[1]/2])
        cube([rk_term[0], rk_term_l, rk_term[1]]);
    for (i=[-1,1])                     // soldered lead + heatshrink
      translate([i*rk_term_pitch, rk_body_d, 0])
        rotate([90,0,0]) cylinder(d=3.2, h=rk_term_l);
  }
}

// --- the wire run, modelled as a corridor that MUST BE EMPTY ----------
// Not as a drawn path. Nobody dresses two wires to a nominal curve.
// J4 follows the rocker: it is a 2-pin wire header and the board is not
// frozen. In the as-built configuration it stays at (68, 60.5).
j4     = (sw3_prop && rk_wall == "s") ? [rk_x - x_off - 4, 60.5] : j4_built;
// The corridor lives in the south raceway — the 7.9 mm band between the
// board's south edge and the inner wall, where no board exists — and
// straddles the board plane, because that is where the pair has to climb.
corr_x0 = bx(j4[0]) - 4;
// The south raceway leg is the whole wire ONLY in the south-wall era. With
// the rocker on the east wall the pair also crosses the bay diagonally, from
// the rocker's own disconnect cradle down to the raceway, and that diagonal
// runs through the most congested part of the case — between the cell
// pocket's east ribs, SW3's reaction post and H4's boss. It was unmodelled,
// so `fitcheck` policed nothing along it. Modelled as a hull between the two
// ends rather than a bounding box: the box would swallow the reaction post
// and report a collision that the real wire does not have, and a convex hull
// between two boxes that both clear the post cannot reach past either.
module occ_wire_corridor() {
  translate([corr_x0, wall+0.05, z_board_bot - 2.0])
    cube([20, by(board_d) - wall - 0.05, 6]);
  // The run starts at the cradle's WEST FACE, not at its centre. The first
  // version anchored the hull on cradle_rk itself, which put the corridor
  // inside the very cradle that holds the wire (10.98 mm3) and, once the
  // frame fix moved cradle_rk 1.60 mm east, straight through SW3's reaction
  // post as the board actually has it (40.19 mm3). Both were checked against
  // SW3 at the A1'-approved (86.59, 60) and not at the as-built (82.5, 55),
  // which is the position that ships and the position the gates pin.
  if (rk_wall == "e")
    hull() {
      translate([cradle_rk[0]-5-0.5-3.5, cradle_rk[1]-2, floor_t+2.4])
        cube([3.5, 4, 6]);
      translate([bx(j4[0])+2, wall+0.05, floor_t+2.4]) cube([4, 4, 6]);
    }
}

module occ_all() { occ_board(); occ_components(); occ_cell(); occ_rocker();
                   occ_piezo(); occ_wire_corridor(); }
module ghosts()  { %occ_board(); %occ_components(); %occ_cell();
                   %occ_rocker(); %occ_piezo(); %occ_wire_corridor(); }

// =====================================================================
// [12] Gates
// =====================================================================
module shells() { base(); top(); cap(); tile(); die(); }
module fitcheck() difference() {
  intersection() { shells(); occ_all(); }
  stem_clearance();
}
module internal() intersection() {
  union() { occ_board(); occ_components(); occ_cell(); occ_piezo(); }
  union() { occ_rocker(); occ_wire_corridor(); }
}
module minclear() intersection() { shells(); minkowski() {
    occ_all(); sphere(r=clear_margin, $fn=8); } }

// =====================================================================
// [12b] LIVENESS — the converse of fitcheck, and the reason it exists
//
// Every gate in this file is a PRESENCE test: does A collide with B. But
// OpenSCAD's failure mode is ABSENCE, so an emptier model scores BETTER —
// fitcheck gets cleaner as geometry disappears, and it reported PASS most
// confidently at the moment base() was most wrong. Three silent deletions
// have now shipped on that blind spot: the -0.20 mm crown cylinder (#18),
// the underside marking cut below z=0, and the entire bay (#22). None was
// found by a gate; all three were found by a person looking at a picture.
//
// probes() is the direct converse. Each entry is a point that MUST be
// inside base() — DERIVED from the same variable as the feature it
// witnesses, never typed as a coordinate, so a feature that moves takes its
// probe with it and a feature that vanishes takes its probe's volume with
// it. Intersect with base(), count the volumes: N probes must give N
// enclosed volumes. Any fewer and something is gone, and the gate says
// which, because the probes are listed in a fixed order.
// =====================================================================
probe_s = 1.0;
probe_z = floor_t + bay_h - 1.0;        // near the top of a full-height post
function probe_pts() = [
  [bx(H1[0])+2.2, by(H1[1]),      probe_z],                 //  1 H1 boss
  [bx(H2[0])+2.2, by(H2[1]),      probe_z],                 //  2 H2 boss
  [bx(H3[0])-2.2, by(H3[1]),      probe_z],                 //  3 H3 boss
  [bx(H4[0]),     by(H4[1]),      probe_z],                 //  4 H4 boss (no screw)
  [bx(post_nm[0]),by(post_nm[1]), probe_z],                 //  5 support column
  [se_post[0]-2.2,se_post[1],     probe_z],                 //  6 SE closure post
  [bx(sw3[0]),    by(sw3[1]),     probe_z],                 //  7 SW3 reaction post
  [bx(cell_x0-1.2), by(cell_y0+cell_d/2), floor_t+2.0],     //  8 cell rib, west
  [bx(cell_x0+cell_w/2), by(cell_y0-1.2), floor_t+2.0],     //  9 cell rib, north
  [bx(bz1[0])+bz_sz[0]/2+1.1, by(bz1[1]), floor_t+2.0],     // 10 piezo collar, east wall
  cradle_probe,                                             // 11 cell disconnect cradle
  cradle_rk_probe,                                          // 12 rocker disconnect cradle
];
cradle_probe    = [bx(cell_x0+16), by(cell_y0+cell_d+7), bay_z0+0.6];
cradle_rk_probe = [cradle_rk[0],   cradle_rk[1],         bay_z0+0.6];
// PROBE 13, the rocker buttress, is placed THROUGH rk_place() rather than
// as a computed point, and that is the discipline the whole idea depends on.
// Written as a point it needs the rocker's local frame re-derived by hand,
// and the first attempt got it wrong by exactly the wall thickness — the
// probe went to the cavity's inner face (W - wall) where the buttress hangs
// off the wall's OUTER face (W). The probe reported the buttress missing
// when the buttress was fine. A witness you have to re-derive is a witness
// that can lie in either direction; one that rides the same transform
// cannot.
module probes() intersection() {
  base();
  union() {
    for (q = probe_pts()) translate(q) cube(probe_s, center=true);
    rk_place() translate([0, rk_body_d + 0.8, floor_t+2.0])
      cube(probe_s, center=true);
  }
}

// The manifest case.scad EMITS about itself, so the check compares the
// exported STL against what the model claims rather than against a
// hand-typed table that can rot. base's max z IS z_board_bot: if the bay
// ever disappears again the number moves to the seam and the check fails.
module manifest() {
  echo(str("MANIFEST base ",  z_board_bot,              " ", 1));
  echo(str("MANIFEST top ",   H - (z_seam - 2.0),       " ", 1));
  echo(str("MANIFEST die ",   plat_h + plat_leg_l,      " ", 1));
  // the cap is exported PRINT-SIDE-DOWN now (cap_print), so like the tile
  // its manifest height is the part's own height, not its assembly altitude
  // NOT cap_bot: the stem boss hangs 0.95 mm BELOW the plug's skirt, so
  // the part is taller than its body and the print is taller than both.
  echo(str("MANIFEST cap ",   H + cap_prd - cap_boss_z0, " ", 1));
  // the tile is exported PRINT-SIDE-DOWN now, so its manifest height is the
  // part's own height and not its altitude in the assembly
  echo(str("MANIFEST tile ",  H + plat_h + pip_crown_h - (z_face_in-eps), " ", 1));
  echo(str("MANIFEST gauge ", 9.0,                      " ", 2));
  echo(str("MANIFEST capgauge ", face_t,                " ", 1));
  echo(str("PROBES ", len(probe_pts()) + 1));   // +1 = the rk_place()'d one
}

// =====================================================================
// [13] Output
// =====================================================================
// A PREVIEW OF THE PARTS SIDE BY SIDE, NOT A BUILD PLATE, and the two are
// no longer the same thing: the colour plan puts the shells and the cap on
// plates that pause for cyan and the die, tile and gauge on plates that do
// not, so a real unit is FOUR plates. docs/print-profile.md has the split.
// (This module used to place cap() and tile() in ASSEMBLY z -- 25.8 and
// 23 mm in the air, upside down -- next to two parts that were flipped.)
module plate() {
  base();
  translate([0, D+8, 0]) top_print();
  translate([W+8, 0, 0]) { cap_print(); tile_print(); gauge(); }
  translate([W+8, D+8, 0]) die_print();
}
// the plateau prints TOP FACE DOWN: its A-surface is a bed surface and
// every other facet either narrows or widens at exactly 45 deg.
module die_print() translate([0,0,H+plat_h]) rotate([180,0,0]) die();
module top_print() translate([0,0,H]) rotate([180,0,0]) top();
// THE TILE SHIPPED IN THE WRONG ORIENTATION, and it mattered more than it
// looks. Every other part with a forced orientation has a _print sibling;
// the tile did not, so stl/qreg2000-tile.stl was exported crown-UP —
// 23 mm in the air, upside down — and host/stlcheck.py, the ONLY automated
// printability check this repo has, was reading it that way. It has been
// answering "more area floats than rests on the bed, this needs supports"
// about a part that in its real orientation has ZERO overhang over 45 deg.
// A warning that is always wrong is a warning nobody reads, which is how
// the crosstalk groove nearly went in on an argument instead of a check.
module tile_print() translate([0,0,H+plat_h+pip_crown_h]) rotate([180,0,0]) tile();
// AND THE CAP HAD THE SAME DEFECT, one part later. SPEC 7.6.1 argues the
// keycap at length on two premises -- "the cap prints TOP FACE DOWN, its
// show surface is the bed plane" and "the deboss lands at the same PRINT z
// as the shell's, so the Z 0.60 swap colours it" -- and `just stl` was
// exporting part="cap", which is the ASSEMBLY position: top face UP, 25.80
// mm in the air. stlcheck read 26.1 mm2 of bed contact against 555.6 mm2
// floating at the brim and printed "this needs supports" about the one
// part in the file whose finish the whole keycap ruling rests on. Flipped,
// it is 497.5 mm2 of bed contact and 20.0 mm2 floating -- and that 20.0 is
// the cyan mark's own bridged floor at Z+0.60, which is the risk SPEC 7.6.1
// predicted in prose and no check had ever been able to see. The 93 mm2
// stlcheck now calls "overhang > 45" is the 45.000 deg bevel's tessellated
// corner ARCS, the same artefact the die reports 13.5 mm2 of; the flats are
// exactly 45. The cap's bottom is cap_bot, so the flip is about the TOP
// face; as a plug the part stands H + cap_prd - cap_bot = 4.80 mm.
module cap_print() translate([0,0,H+cap_prd]) rotate([180,0,0]) cap();

// =====================================================================
// THE SLIDING-GAP COUPON — the one number here that has to be MEASURED
// =====================================================================
// cap_gap is 0.35 mm per side and it is now a BEARING clearance, not a
// static one: the plug slides in this hole for the life of the product.
// Three things eat it and only one of them is under this file's control:
//
//   1. THE HOLE IS IN THE FIRST LAYERS. The top shell prints face down, so
//      the aperture's mouth IS the first layer -- exactly where elephant
//      foot squishes the extrusion sideways and closes a hole. The profile
//      sets 0.15 mm of compensation for it, and 0.15 is a starting value,
//      not a measurement.
//   2. +-0.20 mm of XY process tolerance, on TWO separately printed parts.
//   3. The cap's own bearing flank is fine -- it starts at print Z 0.80,
//      above its first layer -- so the error is not symmetric.
//
// Worst case those stack to zero and the key seizes. So this is a coupon,
// not a calculation: a 1.6 mm plate -- the face plate's own thickness --
// with the real aperture at three gaps, printed FACE DOWN on the
// production plate with the production profile. Push the printed cap into
// each. Take the smallest that slides freely with no rattle and set
// cap_gap to it. docs/print-profile.md.
cap_gauge_gaps = [0.30, 0.35, 0.40];
module capgauge() {
  gmax = max(cap_gauge_gaps);
  rib  = 6.0;  lab = 9.0;
  hw   = cap_w + 2*gmax;  hd = cap_d + 2*gmax;
  Wg   = len(cap_gauge_gaps)*hw + (len(cap_gauge_gaps)+1)*rib;
  Dg   = hd + 2*rib + lab;
  difference() {
    cube([Wg, Dg, face_t]);
    for (i = [0:len(cap_gauge_gaps)-1]) {
      g  = cap_gauge_gaps[i];
      cx = rib + hw/2 + i*(hw + rib);
      // the hole is cap_plan(-g): the SAME expression the face plate is
      // cut with, so the coupon cannot test a shape the product has not got
      translate([cx, lab + rib + hd/2, -eps])
        linear_extrude(face_t + 2) cap_plan(-g);
      // debossed on the BED side, which is the side that carries the test
      translate([cx, lab/2, -eps]) linear_extrude(0.4)
        text(str(g), size=4.4, font="Michroma",
             halign="center", valign="center");
    }
  }
}

// =====================================================================
// THE TRAVEL GATE — "the switch bottoms out on ITS OWN stop"
// =====================================================================
// Owner's requirement, 2026-08-29, and the failure it names is the one the
// old cap had: with the brim lifted out of the face plate the rest gap was
// 0.00 mm against 3.00 mm of Choc travel, so the FACE PLATE was the travel
// stop and the switch never reached its 1.50 mm actuation point.
//
// This is a real intersection, not an assert: the cap at rest AND the cap
// pushed all the way down, against the shells. Both must be EMPTY. An
// assert can only check the numbers someone thought to write down; this
// checks the geometry that got drawn.
//
// The occupants are deliberately NOT in it. SW3's occupant is still rev A's
// 3.50 mm tact switch (SPEC 9 #29, not fixed, and not mine to fix), so it
// sits 1.50 mm too low and would report a collision with the stem boss that
// the real Choc does not have. Occupant-versus-shell is fitcheck's job and
// fitcheck still runs.
// AND IT CARRIES A WITNESS, because "empty" is this check's PASS and an
// empty result is also what a broken model produces. OpenSCAD exits
// non-zero and writes no file at all for an empty top-level object, so a
// silent failure and a clean pass look identical from outside. The 1 mm
// cube is always there and always disjoint, so the exported STL is:
//
//   exactly 12 triangles   the witness alone -> PASS, and the run happened
//   more than 12           the witness + a hit -> FAIL, the case is the stop
//   missing, or not 12     -> FAIL, and it did not build
//
// Same shape of argument as probes(): a check whose failure mode is absence
// needs something present to count.
//
// THE COUNT IS TRIANGLES, NOT "Volumes:", and that correction is the point.
// The first version of this gate parsed OpenSCAD's `Volumes:` line the way
// fitcheck does -- and OpenSCAD only prints that block when the result goes
// down the CGAL Nef path. A lone cube does not: it takes the polyset path,
// prints no Volumes line at all, and the gate read the empty capture as
// "did not build" and went RED on a model that was perfectly correct. A
// gate that cries wolf gets switched off, which is how this repo lost
// stlcheck's overhang warning for a while (SPEC 9, the tile). The exported
// mesh is the artefact both branches actually differ in, so count that.
//
// base() IS DELIBERATELY NOT IN THE INTERSECTION, and it is not an omission
// -- it is 4.35 mm of daylight and an assert. The plug's lowest point at
// full press is cap_boss_z0 - choc_trav = 17.05; base()'s highest is
// z_board_bot = 12.70, which is what MANIFEST base asserts on every export.
// Unioning two big Nef solids to prove a 4.35 mm gap doubled this gate's
// runtime for nothing, and `just gates` is a thing people have to be
// willing to run.
assert(cap_style == "asbuilt" || cap_boss_z0 - choc_trav > z_board_bot + 2.0,
  str("The plug reaches model z ", cap_boss_z0 - choc_trav,
      " at full press and the BASE tops out at ", z_board_bot,
      ". captravel() only intersects top(); it has to stay that way for a ",
      "reason, and this margin is the reason."));
module captravel() {
  translate([-20,-20,0]) cube(1);          // the witness
  intersection() {
    union() { cap(); translate([0,0,-choc_trav]) cap(); }
    top();
  }
}

module exploded() {
  base();
  translate([0,0, 26]) top();
  translate([0,0, 14]) { color("#2b6d7a") occ_board();
                         color("#555") occ_components(); }
  translate([0,0,  4]) color("#7a7a80") occ_cell();
  translate([0,0, 40]) color("#111") cap();
  translate([0,0, 46]) color("#1b1b1e") die();
  translate([0,0, 34]) color("#cfe9f2") tile();
  color("#222") rocker_art();
  color("#e8ecee") rocker_ink();
}

module section() intersection() {
  union() { color("#1b1b1e") base(); color("#1b1b1e") top();
            color("#333") occ_rocker(); color("#2b6d7a") occ_board(); }
  // the cutting plane follows the rocker onto whichever wall it sits on
  if (rk_wall == "e") translate([-1, rk_u-1.5, -1]) cube([W+2, 3.0, H+2]);
  else                translate([rk_u-1.5, -1, -1]) cube([3.0, D+2, H+2]);
}

module assembly() {
  color(under_scheme == "white" ? "#e9ecec" : "#1b1b1e") base();
  color("#1b1b1e") top();
  face_ink();
  seam_ink();
  color("#141417") die();
  color("#111")    cap();
  cap_ink();
  color("#cfe9f2", 0.85) tile();
  // the PICTURE rocker here; ghosts() still draws the GATE one, so the
  // assembly view shows both the part and the envelope it is checked in
  color("#222")    rocker_art();
  color("#e8ecee") rocker_ink();
  ghosts();
}

// NOTE: "base" is the PRINTABLE part and must contain nothing but geometry.
// "base_lit" adds the render-only ink layer — exporting that to STL shipped
// 172 loose glyph solids sitting in the marking recesses.
if      (part == "base")      base();
else if (part == "base_lit") { color(under_scheme=="white" ? "#e9ecec":"#1b1b1e")
                               base(); under_ink(); }
else if (part == "top")       top();
else if (part == "top_print") top_print();
else if (part == "cap")       cap();
else if (part == "cap_print") cap_print();
else if (part == "captravel") captravel();
else if (part == "capgauge")  capgauge();
else if (part == "tile")      tile();
else if (part == "tile_print") tile_print();
else if (part == "die")       die();
else if (part == "die_print") die_print();
else if (part == "gauge")     gauge();
else if (part == "plate")     plate();
else if (part == "exploded")  exploded();
else if (part == "section")   section();
else if (part == "fitcheck")  fitcheck();
else if (part == "internal")  internal();
else if (part == "minclear")  minclear();
else if (part == "probes")    probes();
else if (part == "manifest")  manifest();
// AN EXPLICIT NO-OP, and it is not decoration. Any file that INCLUDES this
// one to reuse its modules -- render_parts.scad does -- has to be able to
// turn the dispatch off, and the only way to do that was a part name that
// matched nothing. The final `else` below then caught it and rendered the
// WHOLE ASSEMBLY: on 2026-08-28 every one of render_parts.scad's six
// material groups was unioning base + top + die + cap + tile + ink + the
// occupants before drawing its own two cylinders, six ways in parallel,
// eighteen minutes of CPU each. It produced correct output, eventually,
// which is why it went unnoticed -- the old comment even claimed
// `part = "none"` suppressed the dispatch, and it had been true once.
else if (part == "none")      ;      // include-only. See render_parts.scad.
else                          assembly();
