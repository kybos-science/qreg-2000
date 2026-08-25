// =====================================================================
// Kybos QREG-2000 — rev A enclosure, ENGINEERING MODEL
// Port of CONCEPT A "SLATE" ROUND 8 (enclosure/concepts/concept-a-r8.scad,
// CONCEPTS.md ROUND 6 + ROUND 8) to print-ready fidelity.
// Companion design doc: SPEC.md   Print/assembly: README.md
//
// Everything the concept locked is carried as a named parameter below:
// hifi stacked bevels with symmetric bottom, bare die plateau + concave
// quincunx, the uniformly-scaled cyan band, policy cyan (0.25 dark /
// 0.6 cyan tier), dark step reveal, horizon groove, face collapse button
// at model (66.6, 10), Birth Byte recess, antenna keep-out.
//
// ---------------------------------------------------------------------
// COORDINATE CONVENTION (read this before touching a number)
// ---------------------------------------------------------------------
//   MODEL frame (this file, and the r8 face composition):
//     x = 0 at the WEST exterior face, +x east
//     y = 0 at the SOUTH exterior face, +y north
//     z = 0 at the BOTTOM exterior face, +z up
//   BOARD frame (KiCad, SPEC inputs): origin at the board's NW corner,
//     +x east (0..70), +y SOUTH/down (0..50).
//   Conversion used everywhere:  model x = board x + x_off
//                                model y = y_datum - board y
//   with x_off = 1.5 and y_datum = 55.0, i.e.
//                                board x = model x - 1.5
//                                board y = 55 - model y
//   The y half matches the hardware-calibrated r8 map exactly.
//   The x half does NOT: the r8 map assumed a centred board
//   (board x = model x - 3.3). The real ESP32-C6-MINI-1 overhangs the
//   board's east edge by 3.5 mm (fab outline 56.9..73.5 board-frame),
//   which forces the board 1.8 mm west of centre. See SPEC §2/§6.3 and
//   the button nub offset in §6.6 — this is the one calibration the
//   concept could not carry.
//
// PARTS: base (tub), lid, die, cap — all print support-free.
//   base : as modelled, bottom face on the plate
//   lid  : part="lid_print", FACE on the plate (the die is separate — a
//          face-down lid with the plateau attached rests on a 17 mm pad
//          with 79% of the part floating 0.9 mm in the air; KYB-26)
//   die  : part="die", the plateau insert, top face on the plate
//   cap  : part="cap", plateau face on the plate
//
// Fonts: OPENSCAD_FONT_PATH=brand/fonts
// =====================================================================

// ---------------------------------------------------------------------
// [0] Part selector
// ---------------------------------------------------------------------
part = "assembly";  // "base" | "lid" | "lid_print" | "die" | "cap" | "plate"
                    // | "assembly" | "fitcheck"  <- interference gate, §[9]

// ---------------------------------------------------------------------
// [1] Envelope (r6/r8 lock) and the z stack (engineering)
// ---------------------------------------------------------------------
W = 76.6;              // locked external width  (face composition canvas)
D = 57.4;              // locked external depth  (face composition canvas)
H = 20.7;              // external height — NOT the r8 18.0; see SPEC §3.
                       // 18.0 is unreachable with a panel rocker: the
                       // KCD11 body (8.8 tall) must pass under the board,
                       // and its cutout must start at the top of the
                       // bottom bevel (z 3.16). Those two facts set
                       // board-bottom >= 12.36. Every 0.1 here is argued
                       // in SPEC §3 — change H and the whole side
                       // elevation follows (band, horizon, rocker, USB).

r_pl = 3.0;            // plan corner radius (r8)

// --- bevel stack (r8, absolute — does not scale with H) ---------------
// KYB fit test F4 (2026-08-25): ins_land WAS 2.2, which necked the tub
// mouth to 69.8 mm against a 73.5 mm board+module — the board could not be
// got into the case at all. The mouth is ext_2d(ins_land + rim_t), so
// ins_land is the only lever that opens it without moving W (and W is the
// face canvas the r8 type lockup is solved on). 1.1 puts the east mouth
// edge at 74.7, exactly where the owner's hand-filed first article proved
// the board goes in, and gives the same 1.1 back on the west for free.
//
// What this does NOT touch: ins_top, hence the face canvas, hence the
// entire r8 type composition. And because both bevel segments are 45 deg,
// band_lo = ins_top + bev_lo_2 is INVARIANT in ins_land — so the straight
// band, horizon groove, rocker cutout, USB opening and the colour-swap
// layer heights all stay exactly where they were.
//
// What it costs: the lid's face-down edge bevel must now cover 1.8 mm of
// inset instead of 0.7. Spending the full 0.61 above the seam (land_h = 0,
// the r8 step land retired) keeps it to 0.44 mm per 0.15 layer, vs 0.30
// before — expect slightly softer face edges. Flip ins_land to 1.6 for
// 0.32 mm/layer (today's quality) if the first print's edge looks bad;
// that trades ~0.5 mm of mouth back.
ins_top  = 2.9;        // outermost top+bottom faces. FACE CANVAS —
                       // DO NOT CHANGE: the r8 lockup is solved on
                       // W - 2*ins_top. Changing it re-solves all type.
ins_land = 1.1;        // inset of the step land / chamfer top (was 2.2)
bev_lo_2 = 0.26;       // bottom: step land, at inset ins_land
bev_lo_1 = ins_top - ins_land;   // bottom bevel, held at 45 deg
band_lo  = ins_top + bev_lo_2;   // 3.16 — INVARIANT in ins_land
z_seam   = H - 0.61;   // LID/TUB PARTING LINE = bottom of the step land
                       // 20.09. HARD CONSTRAINT (CONCEPTS r6 "cyan top
                       // step?"): the entire one-swap colour scheme
                       // depends on the seam sitting exactly here.
land_h   = 0.0;        // r8 exterior step land height (0 = retired, so
                       // the lid edge bevel gets the full 0.61)
z_step_t = z_seam + land_h;
bev_hi   = (H - z_seam) + ins_land;  // tub top bevel held at 45 deg
band_hi  = H - bev_hi; // straight wall ends            18.99

// --- walls, board seat -------------------------------------------------
board_w = 70; board_d = 50; board_t = 1.6;
wall_w  = 1.2;   // west  (USB) — 3 perimeters @ 0.4
wall_e  = 1.2;   // east  (antenna) — plastic only, thin is RF-friendly
wall_n  = 2.0;   // north
wall_s  = 2.0;   // south — KCD11 snap panel (datasheet range 1-3 mm)
gap_w   = 0.3;   // board edge -> west cavity wall
x_off   = wall_w + gap_w;          // 1.5  board->model x offset
y_datum = D - wall_n - 0.4;        // 55.0 board->model y datum (gap_n 0.4)
gap_e   = W - x_off - board_w - wall_e;   // 3.9 (module overhang 3.5+0.4)
raceway = y_datum - board_d - wall_s;     // 3.0 south wire raceway

// U1 overhang relief (KYB fit test, first article 2026-08-25). The module's
// 3.5 mm east overhang left only 0.4 mm of air to the east cavity wall
// (SPEC §4/§6.3) — the tightest clearance in the case, and on the first
// printed base the board would not drop in without forcing past it. FDM
// eats 0.1-0.2 of an internal wall, so 0.4 nominal is 0.2 or less real.
// A local pocket in the east wall's inner face, over the module's y span
// only, doubles it to 0.8. Wall goes 1.2 -> 0.8 there = exactly 2
// perimeters @ 0.4 (the project's integer-perimeter rule). The pocket is
// a closed window: it stops at z_ramp0, well below the free rim edge, and
// z 13.6-16.1 never meets the horizon groove (exterior, 10.14-11.14), so
// no section of wall is thinned from both faces. RF-wise thinner is better.
mod_relief   = 0.4;    // depth into the east wall (0 disables)
mod_relief_m = 0.6;    // y margin beyond the module each side
mod_y0 = 18.40; mod_y1 = 31.60;   // U1 F.Fab y span, board frame
mod_h  = 2.6;                     // U1 height above board top

floor_t = 1.6;         // floor (carries the M2 countersinks, §5)
bay_h   = 10.8;        // under-board bay: sized by the KCD11 body, not
                       // by the cell (602540 is only 6.0) — SPEC §3/§8
z_board_bot = floor_t + bay_h;        // 12.40
z_board_top = z_board_bot + board_t;  // 14.00
head_h  = 5.1;         // board top -> lid inner face. Tallest verified
                       // top-side part = J3/J4 side-entry JST-PH at
                       // **4.8** (the header body governs; the PHR-2
                       // seats inside the shroud) + 0.3 clearance. The
                       // 4.5 the first port assumed would have parked
                       // the connectors ON the lid inner face.
z_lid_in = z_board_top + head_h;      // 19.10
lid_t    = H - z_lid_in;              // 1.60 lid plate

// cavity (tub interior) extents, model frame
cav_x0 = wall_w;  cav_x1 = W - wall_e;
cav_y0 = wall_s;  cav_y1 = D - wall_n;
r_cav  = 2.0;
rim_t     = 1.2;   // tub wall thickness left at the seam = EXACTLY 3
                   // perimeters @ 0.4 (same rule as wall_w). 1.0 made the
                   // bureau's slicer lay 2 perimeters + an orphan 0.2 mm
                   // gap-fill bead at the rim's free top edge, which
                   // detached at the corners ("se imprime separado").
lid_clear = 0.2;   // lid plug -> tub opening clearance (per side)

// ---------------------------------------------------------------------
// [2] Board-frame feature positions (from schematics/qreg.kicad_pcb)
// ---------------------------------------------------------------------
mount_holes = [[3,3],[3,47],[58,2.5],[45,47]];
tp8 = [29,2];  tp9 = [2,16];             // shield GND anchors
shz = [1.5,1.5,45.5,29.5];               // SHIELD ZONE rect (foil footprint)
sp8_c = [29.0,1.3];  sp8_sz = [5,4];     // foam pad centres/sizes, offset
sp9_c = [1.2,16.0];  sp9_sz = [4,5];     // off the pads to clear Q2 / D2
led_y   = 33.7;                          // 5-LED bank row
led_x   = [28.9, 32.0, 35.1, 38.2, 41.3];// LED5 LED2 LED4 LED3 LED6
                                         // = NW   SW   C    NE   SE pips
usb_y   = 27;                            // J2 receptacle centreline
sw3_c   = [62.5,46.1];                   // PTS645SM43 collapse switch
notch   = [68,38.5,70,50];               // SE board notch (wall-carrier)
rocker_bx = 34.5;                        // KCD11 centre, board x (model 36)
react_c = [63,47];                       // tub reaction post under SW3

function bx(x) = x + x_off;              // board x -> model x
function by(y) = y_datum - y;            // board y -> model y

// ---------------------------------------------------------------------
// [3] Fasteners — screws enter from BELOW (SPEC §5)
// The r8 face is a composition with no fasteners in it; four Ø4.2
// counterbores on the face collide with the Greek line (NE screw) and
// the QREG-2000/KYBOS baselines. Inserts therefore live in the LID
// pillars and the screws come up through the floor.
// ---------------------------------------------------------------------
screw_len    = 18;     // M2x18 countersunk (M2x16 fallback: 2.0 engagement)
csink_d      = 4.0;    // 90-deg head seat in the floor
csink_h      = 0.9;
screw_clear  = 2.4;
insert_hole  = 3.2;    // Ruthex-style M2, OD 3.6 L 4.0
insert_depth = 4.2;
boss_od      = 6.5;    // tub boss: floor -> board underside
pillar_od    = 5.6;    // lid pillar: lid inner face -> board top
pillar_short = 0.15;   // pillar stops 0.15 above the board: the lid seats
                       // on the tub rim (tight seam wins), the shield foam
                       // holds the board down on its bosses. SPEC §5.2.

// ---------------------------------------------------------------------
// [4] Wall interfaces
// ---------------------------------------------------------------------
// USB-C, west wall. Receptacle shell face sits at board x -0.5 => 1.0 mm
// inside the exterior. Shell centre z = board top + 1.63.
usb_z       = z_board_top + 1.63;   // 15.63
usb_w       = 10.0;
usb_h       = 3.9;                  // 13.68..17.58, inside the straight band
usb_chamfer = 1.4;

// Rocker, south wall. Numbers now read off the datasheet the repo
// actually holds -- docs/datasheets/RS601HL-rocker.pdf (RS601H) -- not
// from SPEC 13.1's "KCD11 / KCD1-11-2P / Jameco RS-001G" citation, which
// disagrees with it. Flagged, not silently reconciled: the part name in
// SPEC and the datasheet on disk are not the same part.
//
// RS601H: bezel 15.00 x 10.50 x 1.50; body cross-section 13.70 x 9.00;
// body 11.70 deep overall, so 10.20 behind the panel face; terminals a
// further 5.00 (16.70 total); blades 0.40 thick, 3.70 tall, 13.20 across.
// Panel cut-out 13.60-13.70 x 9.00-9.10 for a 1.25-2.00 mm panel.
//
// TWO CORRECTIONS THIS FORCED:
//  * the switch is 15.20 deep behind the face, not the 14.0 modelled --
//    and SPEC 8 puts the battery pocket's south rib face at y 15.1, so
//    the terminals now foul the rib by 0.10 mm;
//  * the datasheet's panel range is 0.70-2.00 mm, NOT the "1-3 mm
//    multi-source consensus" in SPEC 13.1. wall_s 2.0 is at the very top
//    of the range, not comfortably inside it.
rocker_cut_w  = 13.5;  rocker_cut_h = 9.0;
rocker_fit    = 0.2;                       // FDM hole-shrink compensation
                                           // NB 9.0+0.2 = 9.2 exceeds the
                                           // datasheet's 9.10 cut-out max
rocker_body_w = 13.7;  rocker_body_h = 9.0;   // datasheet cross-section
rocker_body_d = 10.2;                      // body behind the panel face
rocker_depth  = 15.2;                      // body + terminals behind face
rocker_zc     = band_lo + (rocker_cut_h + rocker_fit)/2;  // 7.80 — the
                       // cutout SITS ON the bottom bevel's shoulder; the
                       // r8 "z = 9.2, centred on the band" is unreachable
                       // (SPEC §3, §6.2). The horizon groove crosses it.

// Horizon groove (the one sanctioned line), all four walls
hg_z   = 0.49*H;       // 10.14
hg_h   = 1.0;
hg_d   = 0.5;          // 0.5 into a 1.2 wall leaves 0.7 (r8 massing said
                       // 0.7 — illegal in the thinned antenna wall)

// Birth Byte plate seat, underside
bb_w = 32; bb_d = 18; bb_depth = 0.4;

// ---------------------------------------------------------------------
// [5] Face collapse button (r8 candidate A, locked)
// ---------------------------------------------------------------------
cap_c     = [W - 5 - 5, 5 + 5];   // (66.6, 10) — cap kisses the margin keys
cap_s     = 10.0;                 // cap plateau, 10.0 -> 8.2 face, 45 deg
cap_face  = 8.2;
cap_r     = 2.1;
cap_proud = 0.9;                  // exactly the die plateau's relief
cap_dish_d = 6.0;                 // concave finger dish
cap_dish_h = 0.35;
cap_fit   = 0.2;                  // sliding clearance per side in the bore
bore_s    = cap_s + 2*cap_fit;    // 10.4 square bore (self-keys the cap)
bore_r    = cap_r + cap_fit;
mouth_s   = 12.0;                 // chamfered mouth, echoes the bevel stack
mouth_h   = 0.8;
flange_s  = bore_s + 1.2;         // 11.6 retention flange under the lid
flange_t  = 0.4;                  // 2 layers @ 0.2 (0.25 quantised to a
                                  // single layer and left the ring floppy)
// PTS645SM43: 6x6 body 3.5 tall, plunger 4.3, travel 0.25, 320 gf
sw_body_h = 3.5;  sw_plunger_h = 4.3;  sw_travel = 0.25;
cap_preload = 0.10;               // plunger pre-depressed at rest
cap_stop    = 0.35;               // travel to the hard land on the case
nub_d       = 4.0;                // contact boss on the switch axis
collar_d    = 6.0;                // hard end-stop ring, lands on the 6x6
                                  // switch case. OD 6.0 with ID 4.4 makes
                                  // the ring wall 0.8 = 2 perimeters (5.6
                                  // gave 0.6 = an orphan-bead wall)
collar_id   = 4.4;                // plunger passage through the collar's
                                  // protruding 0.35: the collar is a RING,
                                  // not a slug — a solid collar face at
                                  // 17.85 would hold the plunger (free top
                                  // 18.30) 0.45 depressed and the nub/preload
                                  // mechanism would never engage (KYB-26)

// ---------------------------------------------------------------------
// [6] Die plateau + pips (LOCKED GEOMETRY — do not edit)
// The plateau's FORM is locked; since KYB-26 it is a separate printed
// insert ("die"), bonded onto the face. A face-down lid with the plateau
// attached rests on a 17 mm pad while 79% of the part floats 0.9 mm in
// the air — unprintable without supports on the A-surface. Split, both
// parts print with their visible face on the bed.
// ---------------------------------------------------------------------
die_c = [37, 30];  die_w = 19;  die_r = 4.0;  die_h = 0.9;
pip_s = 3.9;  pip_d = 3.2;  pip_dep = 0.55;
PIPS5 = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]];

die_fit    = 0.1;   // insert play per side -> the ~0.1 seam reveal, the
                    // same hairline the button cap already puts on the face
die_moat_w = 0.6;   // shadow-gap moat under the insert's perimeter: locates
die_moat_d = 0.2;   // it by eye and swallows adhesive squeeze-out
die_hole_d = 1.8;   // light hole under each pip dish, coaxial with the
                    // groove end (clear filament is 1.75 — full aperture).
                    // Deliberately 0.2 UNDER gd_w: at 2.0 the hole wall
                    // exactly coincided with the groove's end-cap cylinder
                    // (non-manifold seam in the die STL); 1.8 leaves a 0.1
                    // shelf at the groove roof and a clean mesh

// light guides: 1.75 mm clear filament, groove in the lid inner face.
// Since KYB-26 the grooves are open slots through the plate — the bonded
// die's underside is the roof. The plate alone is 1.60 deep (z_lid_in
// 19.10 -> H), which is LESS than the filament Ø, so the same channel
// cut also relieves 0.15 into the die's underside: 1.75 total, the
// filament exactly flush with the inner face, snug under the foil.
// Foil spans the groove mouths on the INNER face as before (SPEC §7.5)
// — the shield stays aperture-free.
gd_w    = 2.0;                    // groove width
gd_roof = H + 0.15;               // slot roof: through the plate plus a
                                  // 0.15 relief in the bonded die (one
                                  // 0.15 layer on the die print; leaves
                                  // 0.20 under a dish floor where a run
                                  // crosses its own dish's rim). Was
                                  // H + die_h - 0.45, inside the plateau,
                                  // when lid and die were one part.
gd_bore = 2.4;                    // drop bore (1.75 filament + bend slop)
gd_sleeve = 4.0;                  // sleeve OD around the drop: wall
                                  // (4.0-2.4)/2 = 0.8 = 2 perimeters.
                                  // 4.6 gave a 1.1 wall — 2 perimeters
                                  // plus an orphan bead at the sleeve's
                                  // free rim (the tub-rim failure class).
                                  // Still inside the Ø4.6 LED keep-out
gd_bot  = z_board_top + 1.8;      // 15.80 sleeve/bore bottom (PCB rule:
                                  // nothing over 1.8 mm within Ø4.6 of an LED)
gd_entry_dy = 1.5;                // the drop leans 1.5 mm NORTH of the LED.
                                  // The slot mouths open at the face and must
                                  // stay under the bonded die (south edge
                                  // y 20.5); a drop on the LED row itself
                                  // (y 21.3, bore r 1.2) would surface at
                                  // y 20.1 — outside the die, a hole in the
                                  // visible face. The lean keeps every mouth
                                  // >= 1.0 mm inside the die footprint.

// ---------------------------------------------------------------------
// [7] Face graphics — r8 candidate A metrics (measured, not eyeballed)
// ---------------------------------------------------------------------
MARG = 5.0;  LX = MARG;  RX = W - MARG;
deb_cyan = 0.6;    // cyan tier  (floor prints at 0.60 mm print height —
                   // face-on-bed since KYB-26; the swap moved 1.50 -> 0.60)
deb_dark = 0.25;   // dark tier  (floor prints at 0.25 mm, before the swap)

KY_S = 3.791;   KY_SP = 1.06;   KY_X = 4.6067;   BASE_LK  = 10.0;
QR_S = 1.8955;  QR_SP = 1.20;   QR_X = 35.452;
GR_S = 1.7;     GR_SP = 1.25;   GR_X = 47.040;   BASE_GRK = 50.81;
BASE_DESC = 5.0;

// desc_scale — the ROUND 8 open decision, both must render:
//   0.8293 = owner's uniform-scale proportional value (strokes 0.08-0.12
//            mm: BELOW what a 0.4 nozzle resolves — near-invisible)
//   1.0    = minimum-printable, spacing re-solved to 0.950, ~20% oversize
// The first print plate decides. desc_widen offsets the cut outward so
// the groove reaches a printable width.
desc_scale = 0.8293;
DE_S  = desc_scale;
DE_SP = (desc_scale >= 0.99) ? 0.950 : 1.1499;
DE_X  = 5.0 - 0.110 * (desc_scale / 0.8293);   // Michroma LSB, linear in size
desc_widen = 0.12;

DESC  = "DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR";
GREEK = "ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ";

// ---------------------------------------------------------------------
// [8] Battery bay, wall-carrier pocket, shield
// ---------------------------------------------------------------------
// 602540 protected cell, 6.0 x 25 x 40, laid 40 (x) by 25 (y)
bat_w = 40; bat_d = 25; bat_h = 6.0;
bat_c = [32, 29.0];       // model-frame pocket centre — the south rib face
                          // lands at y 15.1, 1.1 clear of the rocker body
                          // envelope (which owns y <= 14.0)
rib_w = 1.6;  rib_h = 5.0;
bat_slot = [18, 24];      // lead slot in the south rib (model x)

spillar_gap = 1.5;        // foam pad face above the board (3.0 FoF -> 50%)
foil_guide_d = 0.2;       // debossed foil placement outline, lid inner face
foil_guide_w = 0.8;

// SE-notch wall-carrier fallback pocket (dormant unless wall_btn = true)
wall_btn   = false;
carrier_t  = 1.3;         // slot for a 1.0 mm carrier PCB
carrier_x  = bx(notch[0]) + 0.4;   // slot west face, model x
wb_c       = [by(44.25), 9.2];     // [model y, z] of the east-wall button

$fn = 48;
eps = 0.01;

// =====================================================================
// [9] Helpers
// =====================================================================
module rrect(x0,y0,x1,y1,r)
  hull() {
    translate([x0+r,y0+r]) circle(r);  translate([x1-r,y0+r]) circle(r);
    translate([x0+r,y1-r]) circle(r);  translate([x1-r,y1-r]) circle(r);
  }
module ext_2d(i=0) rrect(i, i, W-i, D-i, max(r_pl-i, 0.6));
module cav_2d(i=0) rrect(cav_x0+i, cav_y0+i, cav_x1-i, cav_y1-i,
                         max(r_cav-i, 0.5));
module sq2d(s,r) translate([-s/2,-s/2]) rrect(0,0,s,s,r);
module ex(h) linear_extrude(h) children();
module ex0() linear_extrude(eps) children();

// frustum between two exterior insets
module ext_frus(z0,z1,i0,i1)
  hull() {
    translate([0,0,z0])     ex0() ext_2d(i0);
    translate([0,0,z1-eps]) ex0() ext_2d(i1);
  }

// The hifi body: symmetric stacked bevels, straight band, step land.
module body_hifi() {
  ext_frus(0, bev_lo_1, ins_top, ins_land);
  translate([0,0,bev_lo_1]) ex(bev_lo_2) ext_2d(ins_land);
  ext_frus(bev_lo_1+bev_lo_2, band_lo, ins_land, 0);
  translate([0,0,band_lo]) ex(band_hi-band_lo) ext_2d(0);
  ext_frus(band_hi, z_seam, 0, ins_land);
  if (land_h > 0) translate([0,0,z_seam]) ex(land_h) ext_2d(ins_land);
  ext_frus(z_step_t, H, ins_land, ins_top);
}

// Cavity: straight walls, a TRUE 45 deg ramp inward, then a 0.4 mm
// VERTICAL LAND at full rim_t up to the seam. The land is the bureau
// lesson: a taper that terminates AT the free edge parks the last layers
// at whatever fractional bead count the terminal thickness happens to
// hit; ending the taper 0.4 below the seam gives the slicer two constant
// 1.2 mm (= 3-perimeter) layers at the top instead. The ramp covers
// 3.6 mm of inset (-0.2 -> ins_land + rim_t) at 45 deg, so it starts
// 3.6 mm below the land (16.09). Occupant clearance is gated by fitcheck
// (nearest: the J3/J4 mated plugs' top corners at (y 5.55, z 18.8),
// 2.15 mm perpendicular off the south ramp plane; the blanket top at
// 16.0 clears z_ramp0 by 0.09).
// Minimum wall to the exterior skin (KYB fit test F3, 2026-08-25). The
// cavity is a straight prism from floor_t up, but the bottom bevel has
// NOT finished flaring at z = floor_t: the exterior east face is at
// x 75.040 while cav_x1 is 75.400, so the 1.2 mm west/east walls are not
// thin there, they are ABSENT — a 0.36 mm slot the full length of both
// walls, open z 1.60..1.96. (North/south at 2.0 never breach, which is
// why the first article leaked light on exactly two sides.) Clamping the
// cavity to ext_2d(wall_min) puts a small taper on the bottom inside edge
// of those walls and closes it. The region is empty bay air — the battery
// pocket is x 11.6..52.4 — so nothing is lost.
wall_min = 1.2;
function ext_inset(z) =
  z < bev_lo_1              ? ins_top + (ins_land-ins_top)*z/bev_lo_1 :
  z < bev_lo_1+bev_lo_2     ? ins_land :
  z < band_lo               ? ins_land*(1 - (z-bev_lo_1-bev_lo_2)
                                            /(band_lo-bev_lo_1-bev_lo_2)) : 0;
module cav_clamp() {
  hull() {
    translate([0,0,floor_t-eps]) ex0() ext_2d(ext_inset(floor_t)+wall_min);
    translate([0,0,band_lo])     ex0() ext_2d(wall_min);
  }
  translate([0,0,band_lo-eps]) ex(H) ext_2d(wall_min);
}

ramp_land = 0.4;
z_land  = z_seam - ramp_land;                  // 19.69
z_ramp0 = z_land - (ins_land + rim_t + 0.2);   // 16.09
// The ramp hull's bottom profile gets an OVERSIZED plan corner radius
// (r_pl + 1.5, not ext_2d's clamped max(r_pl+0.2, 0.6)): with the top
// profile's radius clamped at 0.6, a matched-inset hull is 45 deg on the
// flats but ~48 deg on the corner diagonals (the radius shrink adds
// radial travel). Widening the bottom arcs brings the corners back
// under 45. The profile is larger than the exterior everywhere, so the
// cav_2d intersection is unchanged at the ramp foot.
module ramp_2d() rrect(-0.2, -0.2, W+0.2, D+0.2, r_pl+1.5);
module cavity() {
  intersection() {
    translate([0,0,floor_t]) ex(z_ramp0-floor_t) cav_2d(0);
    cav_clamp();
  }
  intersection() {
    translate([0,0,z_ramp0]) ex(z_land-z_ramp0+eps) cav_2d(0);
    hull() {
      translate([0,0,z_ramp0])     ex0() ramp_2d();
      translate([0,0,z_land-eps])  ex0() ext_2d(ins_land + rim_t);
    }
  }
  translate([0,0,z_land-eps]) ex(z_seam-z_land+2*eps) ext_2d(ins_land + rim_t);
}

// =====================================================================
// [10] BASE / TUB
// =====================================================================
module base() {
  difference() {
    union() {
      difference() { intersection() { body_hifi();
                                      translate([-1,-1,-1]) cube([W+2,D+2,z_seam+1]); }
                     cavity();
                     // NW cavity-corner relief: the r2.0 fillet bulge clips
                     // the sharp 70x50 board corner (0.44 mm^3, caught by
                     // fitcheck). NW is the only corner with tight gaps on
                     // both sides (west 0.3, north 0.4). Squaring it leaves
                     // 1.06 mm of wall on the corner diagonal — accepted.
                     // HEIGHT IS CAPPED at 16.1 (component blanket top 16.0
                     // + 0.1): the relief is only needed alongside the board
                     // stack. Run to the seam (as it was through rev A) it
                     // breaches the exterior above z 19.1, where the top
                     // bevel insets past the cube's west face — an open
                     // notch in the visible NW corner of the tub rim.
                     translate([cav_x0, cav_y1-r_cav, floor_t])
                       cube([r_cav+eps, r_cav+eps, 16.1-floor_t]); 
                     module_relief(); }
      bosses();
      battery_ribs();
      reaction_post();
      carrier_pocket();
    }
    usb_cutout();
    rocker_cutout();
    if (wall_btn) wall_btn_bore();
    insert_pilots_none();     // (no inserts in the tub — see §[3])
    screw_holes_base();
    horizon_groove();
    birthbyte_seat();
  }
}
module module_relief() {
  if (mod_relief > 0)
    translate([cav_x1 - eps,
               by(mod_y1) - mod_relief_m,
               z_board_top - 0.4])
      cube([mod_relief + eps,
            (mod_y1 - mod_y0) + 2*mod_relief_m,
            (z_ramp0 + 0.1) - (z_board_top - 0.4)]);
}
module insert_pilots_none() { }

module bosses()
  for (h = mount_holes)
    translate([bx(h[0]), by(h[1]), floor_t-eps])
      cylinder(d=boss_od, h=bay_h+eps);

module screw_holes_base()
  for (h = mount_holes) {
    translate([bx(h[0]), by(h[1]), -eps])
      cylinder(d=screw_clear, h=z_board_bot+2*eps);
    translate([bx(h[0]), by(h[1]), -eps])
      cylinder(d1=csink_d, d2=screw_clear, h=csink_h+eps);
  }

// Reaction post under the collapse switch: 0.1 below the boss datum, so
// it carries load only when the board deflects under the ~3.2 N press.
module reaction_post()
  translate([bx(react_c[0]), by(react_c[1]), floor_t-eps])
    cylinder(d=5.0, h=bay_h-0.1+eps);

module usb_cutout() {
  cy = by(usb_y);
  translate([-1, cy-usb_w/2, usb_z-usb_h/2])
    cube([wall_w+1.5, usb_w, usb_h]);
  hull() {
    translate([-eps, cy-usb_w/2-usb_chamfer, usb_z-usb_h/2-usb_chamfer])
      cube([eps, usb_w+2*usb_chamfer, usb_h+2*usb_chamfer]);
    translate([usb_chamfer, cy-usb_w/2, usb_z-usb_h/2])
      cube([eps, usb_w, usb_h]);
  }
}

module rocker_cutout()
  translate([bx(rocker_bx)-(rocker_cut_w+rocker_fit)/2, -1,
             rocker_zc-(rocker_cut_h+rocker_fit)/2])
    cube([rocker_cut_w+rocker_fit, wall_s+1.5, rocker_cut_h+rocker_fit]);

module horizon_groove()
  translate([0,0,hg_z-hg_h/2]) ex(hg_h)
    difference() { ext_2d(-0.3); ext_2d(hg_d); }

module birthbyte_seat()
  translate([W/2-bb_w/2, D/2-bb_d/2, -eps]) ex(bb_depth+eps)
    square([bb_w, bb_d]);

// Battery pocket: ribs on all four sides, lead slot + S-bend stub
module battery_ribs() {
  x0 = bat_c[0]-bat_w/2-0.4;  x1 = bat_c[0]+bat_w/2+0.4;
  y0 = bat_c[1]-bat_d/2-0.4;  y1 = bat_c[1]+bat_d/2+0.4;
  translate([0,0,floor_t-eps]) {
    translate([x0-rib_w, y0, 0]) cube([rib_w, y1-y0, rib_h]);
    translate([x1, y0, 0])       cube([rib_w, y1-y0, rib_h]);
    translate([x0-rib_w, y0-rib_w, 0])
      cube([bat_slot[0]-(x0-rib_w), rib_w, rib_h]);
    translate([bat_slot[1], y0-rib_w, 0])
      cube([x1+rib_w-bat_slot[1], rib_w, rib_h]);
    translate([bat_slot[0]-2, y0-2*rib_w-1.6, 0])
      cube([(bat_slot[1]-bat_slot[0])+4, rib_w, rib_h]);
    translate([x0-rib_w, y1, 0]) cube([x1-x0+2*rib_w, rib_w, rib_h]);
  }
}

// SE-notch pocket: two ribs form a 1.3 mm slot for the fallback
// B3F-4005-class wall carrier. Costs nothing when unused.
module carrier_pocket() {
  y0 = by(notch[3]) + 0.5;  y1 = by(notch[1]) - 0.5;
  translate([0,0,floor_t-eps]) {
    translate([carrier_x-1.2, y0, 0]) cube([1.2, y1-y0, bay_h+eps]);
    translate([carrier_x+carrier_t, y0, 0]) cube([1.2, y1-y0, bay_h+eps]);
  }
}
module wall_btn_bore() {
  translate([cav_x1-0.5, wb_c[0], wb_c[1]]) rotate([0,90,0])
    linear_extrude(wall_e+1) sq2d(9.4, 2.0);
  hull() {
    translate([W-eps, wb_c[0], wb_c[1]]) rotate([0,90,0]) ex0() sq2d(11.0,2.5);
    translate([W-0.9, wb_c[0], wb_c[1]]) rotate([0,90,0]) ex0() sq2d(9.4,2.0);
  }
}

// =====================================================================
// [11] LID
// =====================================================================
// The lid no longer carries the plateau (KYB-26): it prints face-on-bed,
// and the die is a separate bonded insert. pip_dishes moved to die().
module lid() {
  difference() {
    union() {
      difference() {
        union() {
          intersection() { body_hifi();
            translate([-1,-1,z_seam]) cube([W+2,D+2,H-z_seam+1]); }
          translate([0,0,z_lid_in]) ex(z_seam-z_lid_in)
            ext_2d(ins_land + rim_t + lid_clear);
          guide_sleeves();
        }
        die_moat();
        guide_channels();
        guide_arches();
        cap_bore();
        foil_outline();
        brand_deboss();
      }
      difference() {
        union() { clamp_pillars(); shield_pillars(); }
        pillar_trims();
      }
    }
    pillar_bores();
  }
}

// The lid plug's footprint is inset 3.6 (ins_land + rim_t + lid_clear);
// the NW/SW/NE clamp pillars and both shield pillars overhang it to the
// west/north by 1.0-2.1 mm. Printed face-down those overhangs are
// crescents floating 1.0-1.6 mm in the air at the pillar bases — the
// bureau's circled "zonas flotantes". These two 45-deg half-space cuts
// chamfer every pillar back to its supported footprint; the cut planes
// pass through the plug's west (x 3.6) and north (y 53.8) faces at the
// inner face, so anything inside the plug is untouched. The worst cut
// clears the insert bores' top (18.35) by 0.05 at the bore wall. Pad
// faces (15.5) and pillar end faces are unaffected.
module pillar_trims() {
  translate([3.6, -1, z_lid_in]) rotate([0,45,0])       // z >= x + 15.5
    translate([-100, 0, -100]) cube([100, D+2, 200]);
  translate([-1, D-3.6, z_lid_in]) rotate([45,0,0])     // z >= 72.9 - y
    translate([0, 0, -100]) cube([W+2, 100, 200]);
}

// Shadow-gap moat under the die insert's perimeter: outer wall locates
// the insert by eye (die_fit reveal), trench swallows glue squeeze-out.
// The insert seats on the face field inboard of it.
module die_moat()
  translate([0,0,H-die_moat_d]) ex(die_moat_d+eps)
    translate([die_c[0], die_c[1]]) difference() {
      sq2d(die_w + 2*die_fit,               die_r + die_fit);
      sq2d(die_w + 2*die_fit - 2*die_moat_w, die_r - 0.5);
    }

module die_plateau()
  hull() {
    translate([die_c[0], die_c[1], H-eps]) ex0() sq2d(die_w, die_r);
    translate([die_c[0], die_c[1], H+die_h-eps])
      ex0() sq2d(die_w-2*die_h, die_r-0.5);
  }

// concave dish pips: spherical cap, mouth Ø3.2, depth 0.55
module pip_dishes() {
  R = (pow(pip_d/2,2) + pow(pip_dep,2)) / (2*pip_dep);
  for (p = PIPS5)
    translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s,
               H+die_h-pip_dep+R]) sphere(r=R);
}

function pipxy(i) = [die_c[0]+PIPS5[i][0]*pip_s, die_c[1]+PIPS5[i][1]*pip_s];
// LED order west->east = LED5 LED2 LED4 LED3 LED6 = NW SW C NE SE
// PIPS5 index:            2    0    4   1   3
// [LED foot (over the die-face LED), channel waypoints ... pip]
GUIDES = [
  [ [bx(led_x[0]), by(led_y)], [[bx(led_x[0]), 33.9], pipxy(2)] ],   // NW
  [ [bx(led_x[1]), by(led_y)], [[bx(led_x[1]), 26.1], pipxy(0)] ],   // SW
  [ [bx(led_x[2]), by(led_y)], [[bx(led_x[2]), 30.0], pipxy(4)] ],   // C
  [ [bx(led_x[3]), by(led_y)], [[bx(led_x[3]), 26.1], pipxy(3)] ],   // SE
  [ [bx(led_x[4]), by(led_y)], [[43.8, 23.0], [43.8, 33.9], pipxy(1)] ]
];                                                                    // NE
function gentry(g) = [g[0][0], g[0][1] + gd_entry_dy];

module seg2d(a, b, w)
  hull() { translate(a) circle(d=w); translate(b) circle(d=w); }

// slanted capsule from the LED foot up to the channel entry
module gdrop(g, d)
  hull() {
    translate([g[0][0], g[0][1], gd_bot]) cylinder(d=d, h=0.6);
    translate([gentry(g)[0], gentry(g)[1], gd_roof-0.6]) cylinder(d=d, h=0.6);
  }

module guide_channels() {
  for (g = GUIDES) {
    // horizontal groove: lid inner face -> dish floor plane
    translate([0,0,z_lid_in-eps]) ex(gd_roof-z_lid_in+eps) {
      pts = concat([gentry(g)], g[1]);
      for (i = [0:len(pts)-2]) seg2d(pts[i], pts[i+1], gd_w);
    }
    gdrop(g, gd_bore);
  }
}
module guide_sleeves()
  for (g = GUIDES)
    intersection() {
      gdrop(g, gd_sleeve);
      translate([-1,-1,gd_bot]) cube([W+2, D+2, z_lid_in-gd_bot+eps]);
    }

// 45 deg V-relief under every groove run (LID ONLY — not part of the
// die's channel relief). The slots are open through the plate, so
// anything that crosses one at the inner face — the guide sleeves'
// bases — would otherwise print as a 2.0 mm bridge whose sag droops
// INTO the slot, exactly where the filament must later sit flush.
// A 45 deg cone swept along the path (hulled cones, mirroring seg2d)
// arches those crossings and doubles as a lead-in chamfer for filament
// insertion. Width at the inner face = gd_w exactly, so the foil-side
// groove mouth is unchanged; it cuts only air and sleeve shoulder.
// Cone top is gd_w + 0.4 and pierces 0.1 INTO the plate: at exactly gd_w
// the cone's top rim coincides with the slot walls (non-manifold seam);
// oversizing it converts that to a 0.1 x 0.1 lead-in chamfer on the
// groove mouth at the inner face. The foil spans the mouths regardless.
module gv(p) translate([p[0], p[1], z_lid_in+0.1-(gd_w+0.4)/2])
  cylinder(d1=0, d2=gd_w+0.4, h=(gd_w+0.4)/2+eps);
module guide_arches()
  for (g = GUIDES) {
    pts = concat([gentry(g)], g[1]);
    for (i = [0:len(pts)-2]) hull() { gv(pts[i]); gv(pts[i+1]); }
  }

module clamp_pillars()
  for (h = mount_holes)
    translate([bx(h[0]), by(h[1]), z_board_top+pillar_short])
      cylinder(d=pillar_od, h=head_h-pillar_short+eps);

module pillar_bores()
  for (h = mount_holes)
    translate([bx(h[0]), by(h[1]), z_board_top+pillar_short-eps])
      cylinder(d=insert_hole, h=insert_depth+eps);

// Shield ground pillars over TP8 / TP9 (foil strip + 3 mm FoF pad)
module shield_pillars()
  for (s = [[sp8_c, sp8_sz], [sp9_c, sp9_sz]])
    intersection() {
      translate([bx(s[0][0])-s[1][0]/2, by(s[0][1])-s[1][1]/2,
                 z_board_top+spillar_gap])
        cube([s[1][0], s[1][1], head_h-spillar_gap+eps]);
      translate([0,0,z_board_top]) ex(head_h+1) cav_2d(0.3);
    }

module foil_outline()
  translate([0,0,z_lid_in-eps]) ex(foil_guide_d+eps)
    difference() {
      square_zone(0); square_zone(foil_guide_w);
    }
module square_zone(i)
  translate([bx(shz[0])+i, by(shz[3])+i])
    square([shz[2]-shz[0]-2*i, shz[3]-shz[1]-2*i]);

// --- collapse button bore ---------------------------------------------
// The inner mouth flares 45 deg to clear the cap flange's print-support
// taper. SIZING IS LOAD-BEARING: the flange's flat top against the lid
// inner face is the cap's hard UP-STOP — it is what reacts the 0.10
// plunger preload and holds the cap at exactly 0.9 proud. The flare
// mouth must therefore stop 2 x 0.4 SHORT of flange_s, leaving a flat
// 0.4 annulus of inner face for the flange to land on. (The first
// KYB-26 cut used flare_s = 12.0 > flange 11.6: no land at all — the
// cap could float up ~0.2 mm on parallel 45 deg tapers, preload gone,
// 0.1 mm of face-down rattle.) The cap's taper starts at cap_taper_s,
// 0.4 inside the flare mouth for sliding clearance.
flare_s = flange_s - 0.8;          // 10.8 at the inner face: 0.4 land/side
flare_h = (flare_s - bore_s)/2;    // 0.2 -> 45 deg
cap_taper_s = flare_s - 2*cap_fit; // 10.4: cap taper start (0.2 clear/side)
module cap_bore() {
  translate([cap_c[0], cap_c[1], z_lid_in-1]) ex(lid_t+1) sq2d(bore_s, bore_r);
  hull() {
    translate([cap_c[0], cap_c[1], H-eps])       ex0() sq2d(mouth_s, bore_r+0.5);
    translate([cap_c[0], cap_c[1], H-mouth_h])   ex0() sq2d(bore_s, bore_r);
  }
  hull() {
    translate([cap_c[0], cap_c[1], z_lid_in-eps])     ex0() sq2d(flare_s, bore_r+0.2);
    translate([cap_c[0], cap_c[1], z_lid_in+flare_h]) ex0() sq2d(bore_s, bore_r);
  }
}

// --- face graphics ----------------------------------------------------
module tb(s, sz, f, sp)
  text(s, size=sz, font=f, halign="left", valign="baseline", spacing=sp);
module cut(depth) translate([0,0,H-depth]) ex(depth+eps) children();

module brand_deboss() {
  cut(deb_cyan) translate([KY_X, BASE_LK])   tb("KYBOS", KY_S, "Audiowide", KY_SP);
  cut(deb_cyan) translate([QR_X, BASE_LK])   tb("QREG-2000", QR_S, "Audiowide", QR_SP);
  cut(deb_cyan) offset(r=desc_widen) translate([DE_X, BASE_DESC])
                  tb(DESC, DE_S, "Michroma", DE_SP);
  cut(deb_dark) translate([GR_X, BASE_GRK])  tb(GREEK, GR_S, "Jura", GR_SP);
}

// =====================================================================
// [11b] DIE — the plateau, as a bonded insert (KYB-26)
// Form is the locked r6/r8 plateau, carried number-for-number. Five
// Ø1.8 light holes (see die_hole_d: 0.2 under the groove width, coaxial
// with the pips) feed each dish from the open groove slot below.
// Prints top-face on the bed.
// =====================================================================
module die()
  difference() {
    die_plateau();
    pip_dishes();
    guide_channels();  // the 0.15 roof relief along every run — see gd_roof
    for (p = PIPS5)
      translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s, H-1])
        cylinder(d=die_hole_d, h=1 + die_h - pip_dep + eps);
  }

// =====================================================================
// [12] CAP (printed, body-black) — the second plateau
// z: plateau H..H+0.9 | skirt down to z_lid_in | flange | nub | collar
// =====================================================================
z_flange_t = z_lid_in;                       // flange top, at rest
z_flange_b = z_lid_in - flange_t;
z_plunger  = z_board_top + sw_plunger_h;     // 18.30 free plunger top
z_nub_b    = z_plunger - cap_preload;        // 18.20 nub face at rest
z_case_t   = z_board_top + sw_body_h;        // 17.50 switch case top
z_collar_b = z_case_t + cap_stop;            // 17.85 hard land after travel
nub_c      = [bx(sw3_c[0]), by(sw3_c[1])];   // (64.0, 8.9): 2.6 W, 1.1 S

module cap() {
  difference() {
    union() {
      hull() {                                   // plateau, 45 deg, 0.9 proud
        translate([cap_c[0],cap_c[1],H-eps])          ex0() sq2d(cap_s, cap_r);
        translate([cap_c[0],cap_c[1],H+cap_proud-eps])
          ex0() sq2d(cap_face, cap_r-0.5);
      }
      translate([cap_c[0],cap_c[1],z_flange_b])  // skirt in the bore
        ex(H-z_flange_b) sq2d(cap_s, cap_r);
      translate([cap_c[0],cap_c[1],z_flange_b])  // retention flange
        ex(flange_t) sq2d(flange_s, cap_r+0.6);
      hull() {                                   // print-support taper: the
        // flange's up-stop face is the print's DOWN face; the 45 deg
        // back-taper from cap_taper_s supports it from 10.4 inward,
        // leaving a 0.6 mm cantilever ring (10.4 -> 11.6) instead of the
        // 0.8 all-round flat (32 mm² floating, KYB-26). It must NOT
        // start at flange_s: the matching lid flare then eats the whole
        // stop land (see cap_bore). The land's inner, taper-supported
        // edge is the working stop face; outer-ring droop only adds
        // preload margin, bounded by flange_t.
        translate([cap_c[0],cap_c[1],z_flange_t])
          ex0() sq2d(cap_taper_s, cap_r+0.2);
        translate([cap_c[0],cap_c[1],z_flange_t+(cap_taper_s-cap_s)/2])
          ex0() sq2d(cap_s, cap_r);
      }
      translate([nub_c[0],nub_c[1],z_collar_b])  // end-stop collar
        cylinder(d=collar_d, h=z_flange_b-z_collar_b+eps);
      translate([nub_c[0],nub_c[1],z_nub_b])     // contact nub
        cylinder(d=nub_d, h=z_flange_b-z_nub_b+eps);
    }
    // plunger passage: the collar's protruding 0.35 is a RING (see
    // collar_id). The disc it leaves at z_nub_b is the contact face —
    // 0.10 preload against the plunger's 18.30 free height, per SPEC §6.6.
    translate([nub_c[0],nub_c[1],z_collar_b-eps])
      cylinder(d=collar_id, h=z_nub_b-z_collar_b+eps);
    // concave finger dish
    R = (pow(cap_dish_d/2,2)+pow(cap_dish_h,2))/(2*cap_dish_h);
    translate([cap_c[0],cap_c[1],H+cap_proud-cap_dish_h+R]) sphere(r=R);
  }
}

include <occupants.scad>   // GENERATED from qreg.kicad_pcb by
                           // gen_occupants.py -- do not hand-edit

// =====================================================================
// [13] Occupants — the real contents, from qreg.kicad_pcb (SPEC §13)
// =====================================================================
// Clearance margin. fitcheck asks "does anything COLLIDE"; part="minclear"
// asks "does anything come within occ_grow of touching", which is the
// question that would have caught F1 (0.25 mm), F5 (0.24 mm) and the
// 0.30 mm over the JST plugs before a board was ever printed.
clear_margin = 0.3;
occ_grow = (part == "minclear") ? clear_margin : 0;

module bcube(x0,y0,x1,y1,h)                 // board-frame box, on the board
  translate([bx(x0)-occ_grow, by(y1)-occ_grow, z_board_top-occ_grow])
    cube([x1-x0+2*occ_grow, y1-y0+2*occ_grow, h+2*occ_grow]);

module occ_board()
  translate([bx(0), by(board_d), z_board_bot]) cube([board_w, board_d, board_t]);

module occ_components() {
  // Bodies now come from OCC_TOP, generated from the PCB. The old
  // hand-typed list had nine boxes; the board has 119 footprints, and the
  // list also carried U1 at 73.50 when the silkscreen says 73.65 (which
  // is 0.25 mm of air to the east wall, not 0.40 -- KYB fit test F1).
  for (o = OCC_TOP) bcube(o[1], o[2], o[3], o[4], o[5]);

  // 2.0 mm everything-else blanket MINUS the documented-bare zones.
  difference() {
    bcube(0,0,board_w,board_d, 2.0);
    for (h = mount_holes)
      translate([bx(h[0]), by(h[1]), z_board_top-eps])
        cylinder(d=pillar_od+1, h=2.0+2*eps);
    for (s = [[sp8_c,sp8_sz],[sp9_c,sp9_sz]])
      translate([bx(s[0][0])-s[1][0]/2-0.5, by(s[0][1])-s[1][1]/2-0.5,
                 z_board_top-eps]) cube([s[1][0]+1, s[1][1]+1, 2.0+2*eps]);
    for (lx = led_x)                        // guide sleeves: PCB rule is
      hull() {                              // nothing >1.8 mm tall within
        translate([bx(lx), by(led_y), z_board_top-eps])          // Ø4.6 of
          cylinder(d=gd_sleeve, h=2.0+2*eps);                    // an LED;
        translate([bx(lx), by(led_y)+gd_entry_dy, z_board_top-eps])
          cylinder(d=gd_sleeve, h=2.0+2*eps);       // the carve is the
      }                                     // sleeve's own OD (4.0),
                                            // inside that rule, leaning N
    translate([bx(notch[0]), by(notch[3]), z_board_top-eps])
      cube([notch[2]-notch[0], notch[3]-notch[1], 2.0+2*eps]);
  }
}

module occ_battery()
  translate([bat_c[0]-bat_w/2, bat_c[1]-bat_d/2, floor_t])
    cube([bat_w, bat_d, bat_h]);

module occ_rocker()
  translate([bx(rocker_bx)-rocker_body_w/2 - occ_grow, -occ_grow,
             rocker_zc-rocker_body_h/2 - occ_grow])
    cube([rocker_body_w + 2*occ_grow, rocker_body_d + 2*occ_grow,
          rocker_body_h + 2*occ_grow]);

// Everything BELOW the board. The hand model had none of this, which is
// exactly how J4's through-hole joints -- which land on the rocker body
// and hold the board up -- passed every gate this repo ever ran.
module occ_below()
  for (o = OCC_BOT)
    translate([bx(o[1]) - occ_grow, by(o[4]) - occ_grow,
               z_board_bot - o[5] - occ_grow])
      cube([o[3]-o[1] + 2*occ_grow, o[4]-o[2] + 2*occ_grow,
            o[5] + 2*occ_grow]);

// Terminals, per the RS601H drawing: 0.40 thick blades, 3.70 tall,
// 13.20 across, projecting 5.00 beyond the body. Modelled as their
// bounding block. rocker_wire_allow is NOT from the datasheet -- it is an
// allowance for the solder joint and the wire's first bend, and it is the
// only invented number left in this module.
rocker_term_w     = 13.2;
rocker_term_h     = 3.7;
rocker_wire_allow = 2.0;
module occ_rocker_terms()
  translate([bx(rocker_bx)-rocker_term_w/2 - occ_grow,
             rocker_body_d - occ_grow,
             rocker_zc - (rocker_term_h + 2*rocker_wire_allow)/2 - occ_grow])
    cube([rocker_term_w + 2*occ_grow,
          (rocker_depth - rocker_body_d) + rocker_wire_allow + 2*occ_grow,
          rocker_term_h + 2*rocker_wire_allow + 2*occ_grow]);

module occupants() { occ_board(); occ_components(); occ_battery();
                     occ_rocker(); occ_rocker_terms(); occ_below(); }
module ghosts() { %occ_board(); %occ_components(); %occ_battery();
                  %occ_rocker(); %occ_rocker_terms(); %occ_below(); }

// =====================================================================
// [14] FITCHECK — permanent interference regression gate (SPEC §13)
//   openscad -o /tmp/fit.stl -D 'part="fitcheck"' case.scad
// PASS = "Volumes: 1" (zero enclosed volume). Run after ANY geometry or
// board-position edit.
// =====================================================================
module fitcheck()
  intersection() { union() { base(); lid(); die(); cap(); } occupants(); }

// ---------------------------------------------------------------------
// INTERNAL gate -- occupant vs occupant.  fitcheck intersects the SHELLS
// with the occupants, so anything an occupant does to another occupant is
// invisible to it BY CONSTRUCTION.  The KCD11 is an occupant, positioned
// by the shell's wall cutout; J4's through-hole solder joints are an
// occupant too.  They collide, they held the lid open on the first
// physical build, and no run of fitcheck could ever have said so.
//   openscad -o /tmp/int.stl -D 'part="internal"' case.scad
// PASS = "Volumes: 1".
// ---------------------------------------------------------------------
module internal()
  intersection() {
    union() { occ_rocker(); occ_rocker_terms(); occ_battery(); }
    union() { occ_board(); occ_components(); occ_below(); }
  }

// =====================================================================
// [15] Output
// =====================================================================
module lid_print() translate([0,0,H]) rotate([180,0,0]) lid();
                                     // face on the bed (pivot H, not
                                     // H+die_h — the plateau is separate)
module die_print() translate([0,0,H+die_h]) rotate([180,0,0])
  translate([-die_c[0]+12, -die_c[1]+12, 0]) die();
module cap_print() translate([0,0,H+cap_proud]) rotate([180,0,0])
  translate([-cap_c[0]+8, -cap_c[1]+8, 0]) cap();

if      (part == "none")      ;   // renders nothing: lets other
                                  // files include case.scad for its
                                  // modules (see render_parts.scad)
else if (part == "base")      base();
else if (part == "lid")       lid();
else if (part == "lid_print") lid_print();
else if (part == "die")       die_print();
else if (part == "cap")       cap_print();
else if (part == "fitcheck")  fitcheck();
else if (part == "minclear")  fitcheck();   // same cut, occupants grown
else if (part == "internal")  internal();   // occupant vs occupant
else if (part == "plate") {
  base();
  translate([W+8, 0, 0]) lid_print();
  translate([W+8, D+8, 0]) cap_print();
  translate([38, -20, 0]) die_print();
}
else {                                   // "assembly"
  color([0.13,0.13,0.14]) base();
  color([0.16,0.16,0.17]) lid();
  color([0.15,0.15,0.16]) die();
  color([0.10,0.10,0.11]) cap();
  color([0.31,0.76,0.88]) translate([0,0,hg_z-0.22]) ex(0.44)
    difference() { ext_2d(hg_d-0.25); ext_2d(hg_d-0.05); }
  ghosts();
}
