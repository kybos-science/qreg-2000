// =====================================================================
// Kybos QREG-2000 — rev B enclosure, ENGINEERING MODEL
//
// Rationale: SPEC.md. Board->enclosure contract:
// ../docs/REVB-INTERFACE.md (that file wins on every board number).
// ---------------------------------------------------------------------
// COORDINATE CONVENTION
//   MODEL frame: x = 0 WEST outer face, +x east
//                y = 0 SOUTH outer face, +y NORTH
//                z = 0 BOTTOM outer face, +z up
//   BOARD frame: origin at the board's NW corner, +x east (0..96),
//                +y south (0..68), NE corner chamfered 26 x 26.
//   Conversion:  model x = board x + x_off ;  model y = y_datum - board y
//
//   The y axis is flipped so the MODEL frame is right-handed.
//
// PARTS, all printed support-free:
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
//   stemgauge part="stemgauge" keycap leg coupon: three chips, one, two and
//                             three notches = thin, nominal, thick legs
//
// Fonts: OPENSCAD_FONT_PATH=../brand/fonts
// =====================================================================

// Every target the dispatcher at the foot of this file accepts:
part = "assembly";   // PRINTABLE : base|top|top_print|cap|cap_print|tile
                     //             |tile_print|die|die_print|gauge|capgauge|stemgauge
                     // VIEWS     : assembly|exploded|section|plate|base_lit
                     // GATES     : fitcheck|internal|minclear|captravel|shellclash
                     //             |probes|manifest
                     // INCLUDE   : none  (suppresses the dispatch entirely)

$fa = 3; $fs = 0.4;
eps = 0.01;

// ---------------------------------------------------------------------
// [0] The three open variables the owner is choosing between
// ---------------------------------------------------------------------
rocker_mode  = "e";      // "e" — EAST wall (SHIPPING);  "sw"|"c"|"se" — south
                         // Seat is model y 34.0 (rk_e_y). SPEC.md 6.3.
under_scheme = "cyan";   // "cyan" (cyan floors on black) | "white"
                         //   (white face, black floors) — a filament
                         //   swap either way; affects render colour only
sw3_prop     = true;     // true  = SW3 at board (86.59,60), ask A1' <- SHIPPING
                         //         REQUIRED by cap_style="tight".
                         // false = SW3 wherever the BOARD file has it.
// FLAG DEFAULTS: every OPEN board ask is off. A1' is approved and the
// shipping face requires it, so it is on.
a3_piezo     = false;    // false = BZ1 as built at (32,60)  <- SHIPPING
                         // true  = BZ1 at board (81.5,60), ask A3
a4_rt1       = false;    // false = RT1 where the BOARD says  <- SHIPPING
                         // true  = RT1 at board (45,37), ask A4 (granted)

// THE COLLAPSE KEYCAP'S TREATMENT. Each style names ONE datum and derives
// the cap's face from it; no style types a keycap dimension.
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
cap_style = "tight";    // asbuilt|corner45|baseline|diekey|tight
dot_fallback_ring = false;   // true swaps the filled dot for a 0.90 ring

// The board occupant model, generated from the PCB. Included HERE, above
// [2], because [2] reads rt1/bz1/j3/j4 out of its OCC_ANCHOR table.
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

// --- BOTTOM: foot, step land, flare -----------------------------------
// A foot inset 2.9, a 45 deg flare to a 0.26 mm step land at inset 1.1,
// then 45 deg out to full width at 3.16. The step land stays body-dark.
ins_foot = 2.9;
ins_land = 1.1;
bev_lo_2 = 0.26;                       // step land height
bev_lo_1 = ins_foot - ins_land;        // 1.80, held at 45 deg
band_lo  = ins_foot + bev_lo_2;        // 3.16 — straight wall starts here

// --- TOP: the face comes OUT. A stepped, proud deck. -------------------
// Read from the top down: the face's own 45 deg bevel, a brim, then an
// undercut into a neck, then a 45 deg flare onto the body. Every facet is
// exactly 45 deg, so the shell prints FACE DOWN with no support: going up
// from the bed the part only ever widens at 45 or narrows.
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
// --- BOARD THICKNESS. THE GOVERNING INPUT IS THE RANGE, NOT THE NUMBER.
// The board is 1.60 NOMINAL and 1.44 .. 1.76 DELIVERED (+-10 %, the usual
// fabricator tolerance above 1.0 mm), and the whole range has to fit.
// No fabricator delivers the midpoint. MANUFACTURING-OPTIONS A.3.1.
board_t_nom = 1.60;
board_t_tol = 0.10;                              // fraction of nominal
board_t_min = board_t_nom * (1 - board_t_tol);   // 1.44
board_t_max = board_t_nom * (1 + board_t_tol);   // 1.76
// The case is cut for ONE thickness, and it is the nominal, because the
// nominal is the midpoint of the delivered range and so minimises the worst
// deviation the case ever has to absorb.
board_t = board_t_nom;                           // 1.60
// The board THIS RUN models, which is a different question from the board
// the case was cut for. Defaults to nominal; the tolerance gates override
// it (-D board_t_as=1.44 and -D board_t_as=1.76) to put a REAL board inside
// a NOMINAL case. Sweeping board_t instead moves the case and the board
// together, so it cannot show a mismatch between them.
board_t_as = board_t;
dz_board   = board_t_as - board_t;   // 0 on every export; -0.16 .. +0.16
head_h  = 8.70;        // mated JST 5.75 + 2.95 of wire dressing (2.79 at the
                       // thickest board). It keeps H at 24.60 and the seam
                       // at exactly half of it, asserted below.
face_t  = 1.6;         // NOT 1.2 — a 1.2 mm plate over a 101 mm span is a
                       // drum. +0.4 on H, bought back four times over.

z_seam      = floor_t + bay_h - 0.40;      // 12.30  PARTING PLANE
z_board_bot = floor_t + bay_h;             // 12.70  the bay floor: the board
                                           //        SITS here at any thickness
z_board_top = z_board_bot + board_t;       // 14.30  DESIGN datum (nominal)
// The two other board tops the case has to answer to. Anything that must
// stand CLEAR OF the board for every board references _max; anything that
// models where components actually are references _as.
z_board_top_max = z_board_bot + board_t_max;   // 14.46  thickest delivered
z_board_top_as  = z_board_bot + board_t_as;    // this run's board
z_face_in   = z_board_top + head_h;        // 23.00
H           = z_face_in + face_t;          // 24.60
band_hi     = H - deck_h;                  // 18.30  straight wall ends
cav_neck    = ins_neck + wall;             // 4.20   cavity inset under the
                                           //        deck's neck
// seam / H = 0.5000 exactly -> the brand's 49->51 % chrome horizon, built.
// ASSERTED, not commented: the seam is set from below (floor + bay) and H
// from above (board + head + face), so any change to the board thickness
// budget slides the horizon off centre without touching this line.
assert(abs(z_seam/H - 0.5) < 0.0005,
  str("THE CHROME HORIZON HAS MOVED. z_seam/H = ", z_seam/H,
      " where the brand wants 0.5000 (brand/README.md, the 49->51 % break). ",
      "z_seam is ", z_seam, " and H is ", H, ". Spend it in head_h."));

// ---------------------------------------------------------------------
// [2] Board in the case
// ---------------------------------------------------------------------
board_w = 96; board_d = 68; ch = 26;       // NE chamfer legs
gap_n = 0.30;                              // FROZEN, set by the receptacle
// The two numbers the whole face hangs on, read from the board file: the
// LED5/3/4/2/6 footprint origins in schematics/qreg.kicad_pcb, and
// REVB-INTERFACE.md 3.
pip_p = 17.00;                             // quincunx pitch, from the board
pip_c = [50.50, 37.80];                    // board frame -> model (53.7, 39.7)
// x_off puts the board's quincunx centre on the face's CENTRE:
//
//     x_off = W/2 - pip_c[0] = 53.70 - 50.50 = 3.20
//
// This is board-side ask A8, granted. It leaves a 1.60 mm west gap (no
// aperture, no port and no antenna behind that wall) and a 6.60 mm east
// gap, which is the radiator's air to the wall against a 3.0 mm
// dielectric target.
x_off   = W/2 - pip_c[0];                  // 3.20
y_datum = D - wall - gap_n;                // 77.50 = board y 0, NORTH edge
function bx(x) = x + x_off;
function by(y) = y_datum - y;

// Board features, board frame, all from ../docs/REVB-INTERFACE.md 3
H1 = [3,3]; H2 = [3,65]; H3 = [93,32]; H4 = [93,65]; H5 = [63,4.5];
// The south-east closure screw is OFF the board: H4's lid pillar (OD 5.6)
// would land where the corner keycap has to go. se_post sits in the case
// corner outside the board outline, merged into the corner walls; H4 keeps
// a plain support boss in the BASE only.
se_post = [104.0, 3.4];                    // MODEL frame, outside the board
holes3  = [H1,H2,H3];                      // closure, through the board
holes4  = [H1,H2,H3,H4];                   // base support bosses
post_nm = [70,20];                         // NON-METALLIC support post
tp8 = [30,3]; tp9 = [4,32];                // shield GND anchors
// Shield foil east edge, frozen on the board side (REVB-INTERFACE.md 3):
// sanctuary east 38.00 + 1.50 of foil overlap. The west pip apertures
// reach board x 42.00 - pip_d/2 = 40.30, and an aperture may not open onto
// the foil because THE SHIELD MAY NOT HAVE A HOLE, so 0.80 mm of clear
// board separates them.
foil_e = 39.50;
foil = [1.5,1.5,foil_e,41.5];              // foil patch, board frame
pips  = [[pip_c[0]-pip_p/2, pip_c[1]-pip_p/2],
         [pip_c[0]+pip_p/2, pip_c[1]-pip_p/2],
         [pip_c[0],         pip_c[1]      ],
         [pip_c[0]-pip_p/2, pip_c[1]+pip_p/2],
         [pip_c[0]+pip_p/2, pip_c[1]+pip_p/2]];
// SW3's seat. 60.25 is the hard limit on board y: the Choc's F.Fab is
// +7.75 mm and the board edge is at y 68. The false branch reads the
// board rather than a literal.
sw3_a1    = [86.59, 60.00];                // A1', approved and now REQUIRED
sw3_board = occ_anchor("SW3");             // where the PCB has it TODAY
sw3   = sw3_prop ? sw3_a1 : sw3_board;     // collapse keyswitch, Kailh Choc
// A1' is a rigid translation of one footprint at unchanged orientation, so
// [11] applies the same shift to every SW3 body and solder joint by name.
sw3_shift = [sw3[0] - sw3_board[0], sw3[1] - sw3_board[1]];   // board frame
a1_landed = abs(sw3_shift[0]) < 0.005 && abs(sw3_shift[1]) < 0.005;
// Fires on EVERY run, including every render, while the enclosure is
// ahead of the board.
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
// A4: RT1 at board (45, 37) puts the thermal pad over the MIDDLE of the
// cell rather than near its edge. The false branch READS THE BOARD, so a
// board move makes this flag a no-op instead of a second source of truth.
rt1   = a4_rt1 ? [45,37] : occ_anchor("RT1");   // thermistor, BACK side
// Piezo BZ1, BACK side: Same Sky CPT-9019S-SMT-TR, the part on the PCBWay
// BOM. Body 9.0 x 9.0 x 1.9 mm, +-0.5; the two solder pads reach 10.0 mm
// east-west. bz_sz is the envelope of body tolerance and pads.
bz1    = a3_piezo ? [81.5,60] : occ_anchor("BZ1");
bz_sz  = [10.0, 9.5, 2.4];

// Cell pocket, board frame. Covers RT1 and clears the rocker's intrusion,
// the collapse key's reaction post, the Ø4 support column and the piezo
// collar. SPEC.md 8.
cell_x0 = 10; cell_y0 = 17; cell_w = 50; cell_d = 34; cell_t = 8.0;
pad_t   = 2.5;                             // thermal gap pad over RT1
// A printed plinth under the pocket holds the board-to-cell gap at
// 1.60 mm whatever cell is fitted, so the pad always works at ~36 %
// compression. One number follows cell_t.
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
// SPEC.md 9.
rk_bez   = [15.00, 10.50]; rk_bez_t = 1.50;
// Occupant uses the datasheet MINIMUM body width (13.70 +0/-0.1). At the
// maximum the body is a designed light interference in a 13.65 cut-out,
// which is how a snap-in rocker retains.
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
// The rocker seat is (wall, position along that wall), not an x. Every
// piece of rocker geometry — the cut-out, the retention buttress, the plug
// notch, the occupant and its disconnect cradle — is written ONCE in a
// local frame and placed by rk_place().
rk_e_y = 34.0;                 // EAST seat, model y. Window is 32.6..35.4.
rk_wall = rocker_mode == "e" ? "e" : "s";
// Rocker CENTRE, model x, for the south-wall seats. The "se" seat is
// measured against H4's boss:
//
//   rk_x(se) <= bx(93) - boss_od/2 - rk_body[0]/2 - 1.0
//             = 96.20 - 3.30 - 6.80 - 1.00 = 85.10        -> 85.0
//
// which leaves 1.05 mm of air between the switch body and the boss.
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

// The rocker seat and the sounder position are chosen by two different
// variables and can land on top of each other: a south-wall rocker at the
// west needs board ask A3 (BZ1 -> board 81.5, SPEC.md 8).
assert(rk_wall != "s" ||
       vent_hi < rk_x - rk_bez[0]/2 - 1.5 || vent_lo > rk_x + rk_bez[0]/2 + 1.5,
  str("SOUTH WALL CONFLICT — the piezo vent laps the rocker. Vent x ",
      vent_lo, "..", vent_hi, " against a bezel at ", rk_x - rk_bez[0]/2,
      "..", rk_x + rk_bez[0]/2, ", from BZ1 at board ", bz1,
      " and rocker_mode=\"", rocker_mode, "\". The two events belong at the",
      " two ends of a 107 mm wall. Either the board takes ask A3 (BZ1 ->",
      " board 81.5) or the rocker leaves this seat. SPEC.md 8 A3."));

// A1' brings the collapse key's Ø8.0 reaction post south to model y 17.50,
// 2.70 mm inside a south-wall rocker's 16.70 mm intrusion, so the "se"
// seat cannot be built with it. The shipping seat is "e". SPEC 6.5, 6.3.
rk_s_reach = rk_body_d + rk_term_l;                 // 16.70 behind the face
assert(rk_wall != "s"
       || by(sw3[1]) - 4.0 >= rk_s_reach
       || abs(bx(sw3[0]) - rk_x) >= 4.0 + rk_body[0]/2,
  str("SOUTH SEAT CONFLICT — the collapse key's reaction post is inside the ",
      "rocker's intrusion. Post Ø8.0 at model (", bx(sw3[0]), ", ",
      by(sw3[1]), ") reaches south to ", by(sw3[1]) - 4.0,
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
// PIP APERTURE. A bore, and deliberately NOT rescaled with the pitch:
// growing it spends the aperture's 0.80 mm clearance to the shield foil
// and the optical margin both. The mark sets what you SEE (the crown).
pip_d    = 3.4;        // pip aperture through face AND plateau

// ---- THE DIE PLATEAU. A separate part. -------------------------------
// It cannot be integral to the top shell: the shell prints FACE DOWN, so a
// plateau proud of the face would leave the whole face field hanging on a
// 36.28 mm horizontal overhang. As its own part it prints TOP FACE DOWN
// and never exceeds 45 deg. KYB-26. It presses together; nothing is glued.
// TWO facets: a 0.40 mm VERTICAL riser at the face, which throws a hard
// dark line all the way round and makes the plateau read as an object
// sitting on the face, then 45 deg above it. 2.00 mm proud, the highest
// thing on the object.
plat_riser = 0.40;     // vertical, at the face
plat_bev   = 1.60;     // 45 deg, above it
plat_h   = plat_riser + plat_bev;    // 2.00 proud of the face

// ---- THE PLATEAU IS THE BRAND MARK, AT THE BOARD'S PITCH -------------
// brand/kybos-mark-mono.svg is a 144-unit die face: rect 144 x 144 rx 26,
// four Ø22 pips on a 74 pitch. The plateau is that mark, sized so the
// mark's pitch equals the BOARD's pitch; everything else follows from the
// same four ratios:
//
//     ratio                mark/144    x plat_top
//     pitch / face          0.51389      17.00
//     face  = pitch/0.51389              33.08
//     pip Ø / face          0.15278       5.05
//     corner r / face       0.18056       5.97
//     pip edge -> face edge 0.16667       5.51
//
// One deliberate departure from the mark: its CENTRE element is a Ø15 dot
// inside two orbiting ellipses, not a fifth Ø22 pip. The plateau gives all
// five pips the same crown. Open in SPEC 11.
mark_face = 144; mark_pitch = 74; mark_pip = 22; mark_r = 26;
plat_top = pip_p * mark_face / mark_pitch;        // 33.08 top face, square
plat_r   = plat_top * mark_r   / mark_face;       //  5.97 corner radius
mark_pip_d = plat_top * mark_pip / mark_face;     //  5.05 the mark's pip
// 33.08 x 33.08 top face, 36.28 at the riser. Its south neighbour is the
// face's horizon rule, which moves for it — see hz_y.
plat_base = plat_top + 2*plat_bev;                 // 36.28 at the riser top
// pip crown: the pip does not stop at the plateau, it stands 0.4 proud of
// it with a 45 deg chamfer, so each pip is a small object rather than a hole
// with light behind it.
pip_crown_d = mark_pip_d;   // 5.05 — the mark's own pip, at the new size
pip_crown_h = 0.40;         // how far the crown stands proud of the plateau
// The crown is a truncated cone, 45 deg over its whole proud height, so
// its top face follows from how far it stands proud and is never typed.
pip_top_d   = pip_crown_d - 2*pip_crown_h;         // 4.25, the lit face
// THE TILE IS TRAPPED BETWEEN THE FACE AND THE PLATEAU. Its web lies on the
// face in a recess in the plateau's underside, its pips rise through the
// plateau and its light stubs drop through the face. It goes on from
// OUTSIDE, before the plateau, and the plateau's snap legs hold it.
tile_clr    = 0.20;         // stub in the face's bore, per side
tile_pip_clr = 0.175;       // pip in the plateau's bore, per side
tile_web_clr = [0.15, 0.10];  // web in its recess: per side, and in depth
// Direct light between pips is limited by the face's bore and the stub in
// it; the web is a conduction path, broken by the sawtooth below. Neither is
// measured. Open in SPEC 11.
// The plateau's four snap legs, plateau-local and proportional to the
// plateau, so they cannot drift out of their clearances when the pitch
// moves. Clearance to the tile's diagonal web arms, to the nearest pip
// crown and to the shield foil's east edge is checked by the minclear
// gate, as is each leg staying under the flat top face and not the bevel.
leg_u = plat_top/30;
plat_legs = [[-5*leg_u,-12.5*leg_u],[5*leg_u,-12.5*leg_u],
             [-5*leg_u, 12.5*leg_u],[5*leg_u, 12.5*leg_u]];
// Each leg is a cantilever that bends in Y, so Y is its THIN axis, and it is
// rooted in a relief in the plateau's underside so that 3.1 mm of it can
// bend. Driving the barb through the slot deflects it 0.15 mm: 2.3 % strain.
plat_leg  = [3.00, 1.00];      // leg section, [x, y]
plat_leg_l = 3.20;             // through the 1.6 face + 1.6 of engagement
plat_leg_fit = 0.10;           // leg to slot, per side, on the bending axis
plat_barb = 0.25;
plat_barb_in = 0.80;           // the barb's lead-in length
plat_moat = [3.80, 2.40, 1.20];  // root relief, [x, y, depth]
cap_sz   = [20, 18];   // collapse keycap (printed), up from the stock
cap_gap  = 0.35;       // THE SLIDING GAP, per side. See [4c].
cap_prd  = 1.2;        // proud of the face

// ---- [4c] THE KAILH CHOC v1, AS THE CAP HAS TO MEET IT ---------------
// Kaihua drawing CPG135001D01 rev A0, 2017.03.31:
//
//   housing      5.00 mm above the PCB, plus a 0.50 rim round the stem well
//   stem         3.00 mm proud of the 5.00 surface
//   travel       3.00 +0/-0.5 mm; actuation 1.50 +-0.5
//   keycap mount TWO SLOTS IN THE STEM, 1.20 x 3.00 each, on 5.70 centres.
//                The switch is female; the keycap carries the two legs.
//   underside    centre post O3.20 and two side posts O1.80 on 11.00
//                centres, all 2.65 below the seating plane; pins 3.00
choc_h      = 5.00;
choc_rim    = 0.50;
choc_stem_h = 3.00;
choc_trav   = 3.00;
choc_act    = 1.50;
choc_slot   = [1.20, 3.00];              // ONE slot: [along pitch, across]
choc_pitch  = 5.70;                      // slot centres
choc_post_l = 2.65;                      // posts, below the seating plane
// NOMINAL-BOARD figures: they define the CAP, which is a printed part cut
// once. Where the switch actually ends up on a delivered board is these
// plus dz_board, and that displacement is applied where it belongs — to
// the cap's placement and to the occupants, not to the cap's own geometry.
choc_top    = z_board_top + choc_h;      // 19.30  housing top
choc_stem_z = choc_top + choc_stem_h;    // 22.30  stem top, AT REST

// ---- THE PLUG -------------------------------------------------------
// The cap is the size of its aperture and slides inside it rather than
// overhanging it as a top hat, so THE APERTURE WALL IS THE BEARING.
cap_wall   = 1.20;     // plug side wall. Hollow: a solid 24.6 sq x 4.8 slug
cap_skin   = 1.20;     // top skin, and cut_cyan 0.60 leaves 0.60 under it
cap_leg    = [1.10, 2.80];  // ONE leg, in a 1.20 x 3.00 slot. SET FROM THE
                       //   COUPON, part="stemgauge": it is a friction fit
cap_leg_l  = 3.20;     // leg length below the stem's top face
cap_leg_tip = 0.50;    // lead-in taper at the leg's free end
cap_boss_w = 0.70;     // boss margin round the legs
cap_bot    = 21.00;    // the plug's underside, and it is DERIVED-CHECKED
                       //   below against the travel, not chosen freely
cap_guide_z0 = 20.20;  // guide collar bottom. See the engagement block.
cap_collar_w = 1.20;   // collar wall, outboard of the aperture
cap_boss_z0  = choc_stem_z;             // 22.30  the boss RESTS ON the stem
cap_low      = cap_boss_z0 - cap_leg_l;  // 19.10  the leg tips, lowest point
cap_boss     = [choc_pitch + choc_slot[0] + 2*cap_boss_w,
                choc_slot[1] + 2*cap_boss_w];       // 8.30 x 4.40
// THE COLLAPSE KEY'S REACTION POST. Bored at the top because the switch's
// centre post comes through the board: 2.65 long against 1.44..1.76 of
// board, so up to 1.21 mm of it stands below the underside.
sw3_post_od   = 8.0;
sw3_post_bore = 4.8;
sw3_post_deep = 2.0;
assert(sw3_post_deep >= choc_post_l - board_t_min + 0.5,
  str("THE CHOC'S CENTRE POST BOTTOMS IN THE REACTION POST. It stands ",
      choc_post_l - board_t_min, " mm below the thinnest board and the bore ",
      "is ", sw3_post_deep, " deep."));
tile_web = 0.8;        // translucent quincunx tile: web thickness
tile_arm = 5.0;        // web arm width
// ---- THE CROSSTALK BARRIER ------------------------------------------
// The web joins all five pips in one 0.8 mm PETG slab, and a slab is a
// planar waveguide: light entering through an EDGE (the pip shaft) within
// +-50.44 deg of the slab plane is trapped by TIR and delivered to its
// neighbours. A sawtooth of 45 deg faces cut into the web breaks that
// path — a 45 deg face either turns a guided ray out through the slab's
// far surface or refracts it into the groove's air gap, where it diverges
// faster than 0.8 mm of slab can re-collect it. A sawtooth and not one
// wide trench, because the land under a flat-bottomed trench is itself a
// clean waveguide. Roughly 90 % of the guided cross-web path, ESTIMATED
// and not measured: SPEC 7.7 has the print test that would measure it.
// The tile prints CROWN-DOWN, so this is a notch in the part's print-TOP
// face: self-supporting at any face angle, and 0.55 mm clear of the web's
// 12 mm bridge on the other side.
// The root carries a DESIGNED 0.30 mm flat, because a 0.4 mm nozzle puts
// one there whether it is drawn or not.
tile_gv_n     = 3;     // teeth per barrier
tile_gv_d     = 0.55;  // depth from the web's inner face; land = 0.25
tile_gv_face  = 45;    // face angle to the web plane, degrees (= beta)
tile_gv_root  = 0.30;  // designed flat root, ~one extrusion width
tile_gv_pitch = 1.80;  // 1.40 tooth + 0.40 of full-thickness web between
tile_gv_len   = 7.0;   // spans the 5.0 arm and overruns it both sides
// field = (n-1)*pitch + root + 2*d/tan(face) = 5.00 mm, centred midway
// between two pips 12.02 mm apart, so it clears each Ø3.25 shaft by 1.88.

// Wordmark bottom-left on ONE shared baseline with QREG-2000 at exactly
// half the cap height; Greek inscription top-right, right-keyed. The
// diagonal between them is the composition, and the collapse key in the
// south-east corner closes the triangle.
nm_x   = 6.5;                    // nameplate left margin
// "tight" wants the cap's south margin to equal the face's own edge inset
// (ins_face), so the key stands off the face edge by exactly as much as
// the face stands off the body edge. The cap's south flank sits on the
// strapline baseline, so that baseline must land at 2*ins_face and the
// whole bottom-left block moves by the difference. Nothing else moves:
// bl_desc 5.20 still leaves 2.60 mm under the strapline to the face edge.
bl_desc0 = 6.60;                 // the strapline baseline, undropped
lk_drop  = cap_style == "tight" ? bl_desc0 - 2*ins_face : 0;   // 1.40 or 0
bl_lock = 12.0 - lk_drop;        // the shared wordmark baseline
grk_r  = W - ins_face - 7.0;     // Greek is RIGHT-keyed, not left-set
bl_grk = 70.0;
cap_kyb = 5.96; cap_qrg = cap_kyb/2; cap_grk = 3.06;   // true mm
qrg_x  = 42.8;                   // KYBOS ends 39.7; rev A's 2.25 mm gap
                                 // scaled to this canvas is 3.1
// The face's horizon groove sits in the 3.60 mm band between the
// wordmark's cap top (17.96) and the plateau's riser (21.56): the rule is
// 0.70 of it and the remaining 2.90 splits evenly. Only the band's LOWER
// bound moves with the lockup — the plateau does not move — so the groove
// takes half the drop.
hz_y   = 19.75 - lk_drop/2;      // = (17.96 + 21.56)/2, the band's centre
hz_w   = 0.7; hz_d = 0.60;       // 0.60 deep so its floor takes the cyan
type_fat = 0.10;   // 2D offset that fattens every cut so a 0.4 mm nozzle
                   // can actually form the deboss floor
// THE DESCRIPTOR IS ON THE FACE, set in Audiowide, which is the
// wordmark's own face. At tier 1 (the brand's designated tight-space
// string, 30 characters) and cap 2.10 it runs 67.4 mm from the nameplate
// margin and its strokes finish at 0.60 mm after type_fat, against a
// 0.45 mm printable floor. Tier 2 stays on the underside, where it is
// legally required anyway.
cap_desc = 2.10; bl_desc = bl_desc0 - lk_drop;  // true mm; strokes 0.60
desc_txt = "QUANTUM RANDOM EVENT GENERATOR";
// cap height -> font size. MEASURED off the TTFs in brand/fonts
// (openscad -o svg of "H" at size 200, viewBox height / 200):
//     Audiowide 0.9750   Michroma 1.0450   Jura 0.9000
// so every "cap" number in this file is a true millimetre cap height.
fs_audio = 1/0.975; fs_michr = 1/1.045; fs_jura = 1/0.900;
// THESE TWO ARE ABSOLUTE PRINT HEIGHTS, NOT JUST DEPTHS, and the layer
// height has to divide them. cut_cyan 0.60 is 6 layers at 0.10 and 7.5 at
// 0.08 -- which is why 0.08 is refused. See docs/print-profile.md 1.
cut_cyan = 0.60;       // deboss depth that prints CYAN (swap at Z 0.60,
                       //   back to body colour at Z 0.80)
cut_dark = 0.45;       // deboss depth that stays body colour. OWNER
                       //   APPROVED, up from 0.25. Well under cut_cyan,
                       //   so no swap touches it and it stays body colour.
                       //   NOT a swap height, so it need not fall on a
                       //   layer -- 0.45 does not. SPEC.md 11

// ---------------------------------------------------------------------
// [4b] THE COLLAPSE KEYCAP, SOLVED FROM A DATUM
//
// The face's drawn corner is the top edge of the deck, inset ins_face from
// the body: (face_e, face_s) = (104.80, 2.60), plan radius 0.40. It is the
// only datum on this face that survives board ask A1', which slides the
// key along a corner ray. Named datums:
face_e = W - ins_face;                 // 104.80  face top edge, east
face_s = ins_face;                     //   2.60  face top edge, south
sw3_mx = bx(sw3[0]); sw3_my = by(sw3[1]);        // the key's centre, model
//
// A SQUARE cap has equal margins east and south exactly when the key's
// centre is equidistant from the two face edges:
//     as built  (85.70, 22.50)   east 19.10   south 19.90   differ 0.80
//     A1'       (89.79, 17.50)   east 15.01   south 14.90   differ 0.11
// so at A1' — and only at A1' — a square key sits on the corner's 45 deg
// diagonal, 0.11 mm being inside the 0.20 mm XY tolerance this process
// holds.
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
// Corner radius from the MARK's own 26/144 ratio, the same the plateau
// uses.
// THE APERTURE IS DERIVED FROM THE CAP, not from cap_sz: on a plug the
// hole is the cap plus the sliding gap, and that is the ONLY place the
// gap may be spent — it is a bearing clearance, not a static one.
cap_ap = [cap_w + 2*cap_gap, cap_d + 2*cap_gap];    // 25.30 sq at "tight"

// The plug does not cover its sliding gap; the gap is the line you see.
// What has to be checked instead is the LAND: the ring of face plate
// between the hole and the start of the deck's 45 deg bevel, which is
// thinner than the cap's own margin and has to stay printable.
cap_land_e = (W - ins_face) - (bx(sw3[0]) + cap_ap[0]/2);
cap_land_s = (by(sw3[1]) - cap_ap[1]/2) - ins_face;
assert(cap_style == "asbuilt" || (cap_land_e >= wall && cap_land_s >= wall),
  str("THE APERTURE HAS EATEN THE FACE'S EDGE. The land between the hole ",
      "and the deck bevel is ", cap_land_e, " mm east and ", cap_land_s,
      " mm south, against a ", wall, " mm minimum (one wall thickness). ",
      "The cap is ", cap_w, " x ", cap_d, " and the hole is ", cap_ap[0],
      " x ", cap_ap[1], "."));
// AND THE REGISTRATION RULE, CHECKED RATHER THAN COMMENTED: the key
// stands off the face edge by exactly as much as the face stands off the
// body edge, which is why cap_d is 2*(sw3_my - bl_desc).
assert(cap_style != "tight"
       || abs((by(sw3[1]) - cap_d/2) - 2*ins_face) < 0.01,
  str("THE KEY HAS LEFT ITS DATUM. Its south flank is at model y ",
      by(sw3[1]) - cap_d/2, ", which puts its margin to the face edge at ",
      by(sw3[1]) - cap_d/2 - ins_face, " mm where the rule wants ",
      ins_face, ". SPEC 7.6."));


cap_cr = cap_style == "asbuilt" ? 0 : cap_w * mark_r / mark_face;
// PROFILE. "slab" is the as-built single 23 deg chamfer. "deck" is the
// PLATEAU's own two-facet profile one step down: a vertical riser that
// throws a hard dark line all the way round, then 45 deg — the same
// chamfer the deck, the plateau and the feet all use.
cap_riser = 0.40;                       // as plat_riser
cap_bev   = cap_prd - cap_riser;        // 0.80, at 45 deg

// THE BEARING, AND THE TRAVEL.
// The bore the plug slides in is CONTINUOUS: the guide collar from
// cap_guide_z0 up to the face plate's inner plane, then the face plate's
// own 1.60 mm aperture wall. The plug's full-width section runs cap_bot to
// H + cap_riser. Engagement is the overlap of the two, and it is worst at
// FULL PRESS, when the plug's top has dropped to H + cap_riser - choc_trav.
cap_bore  = [cap_guide_z0, H];                       // 20.20 .. 24.60
//
// AND THE BOARD MOVES THE PLUG BUT NOT THE BORE. The collar and the
// aperture are lid features, cut at nominal. The plug is pushed onto a
// switch that stands on the DELIVERED board, so the whole cap rides up and
// down with dz_board while the bore does not, and the engagement follows the
// board's thickness 1:1.
//
// Engagement as a FUNCTION of the board's deviation, so it can be asked the
// question at both ends of the range on every run, nominal ones included.
function cap_eng0_at(d) = min(H + cap_riser + d, H)
                        - max(cap_bot + d, cap_guide_z0);
function cap_eng1_at(d) = min(H + cap_riser + d - choc_trav, H)
                        - max(cap_bot + d - choc_trav, cap_guide_z0);
cap_eng_0 = cap_eng0_at(dz_board);
cap_eng_1 = cap_eng1_at(dz_board);
// The worst full-press engagement anywhere in the delivered range. Both
// ends are evaluated because "worst" is an argument, not an observation:
// the thin board is worst here, but a future change to cap_bot moves the
// governing term to the other max() branch and would flip it.
cap_eng_1_lo  = cap_eng1_at(board_t_min - board_t);
cap_eng_1_hi  = cap_eng1_at(board_t_max - board_t);
cap_eng_1_min = min(cap_eng_1_lo, cap_eng_1_hi);
// 1.40 mm at full press is the figure SPEC 7.6.3 asks for, and it is a
// MINIMUM, not a target: landing on it is landing on the failure boundary.
assert(cap_style == "asbuilt" || cap_eng_1_min >= 1.40 - 1e-9,  // float slack
  str("THE PLUG COCKS. Worst-case guide engagement at full press is ",
      cap_eng_1_min, " mm, under 1.40, over a board of ", board_t_min,
      "..", board_t_max, " mm (thin board ", cap_eng_1_lo, ", thick board ",
      cap_eng_1_hi, "). The bore is ", cap_bore[0], "..", cap_bore[1],
      " and the plug's full-width section is ", cap_bot, "..",
      H + cap_riser, ". LOWER cap_guide_z0 — raising cap_bot cannot help ",
      "while the plug's skirt at full press (", cap_bot - choc_trav,
      ") is already below the collar."));
// AND THE MARGIN IS ITSELF A REQUIREMENT. A design that satisfies the line
// above with 0.00 mm to spare satisfies it until the first time anything
// else moves, which is what happened here. 0.15 mm is one 45 deg layer of
// slop and it is what MANUFACTURING-OPTIONS A.3.1 asks for.
cap_eng_margin = 0.15;
assert(cap_style == "asbuilt" || cap_eng_1_min >= 1.40 + cap_eng_margin,
  str("THE PLUG CLEARS ITS MINIMUM WITH NO MARGIN. Worst-case engagement ",
      cap_eng_1_min, " mm against 1.40 + ", cap_eng_margin, " required. ",
      "At 1.40 exactly, every board thinner than nominal cocks the key."));
// THE THING THE COLLAR REACHES PAST. At 20.20 its
// bottom is BELOW J4's mated top on a thick board (z_board_top_max + 5.75 =
// 20.21), so the clearance that keeps them apart is the one in PLAN. It is
// read out of occupants.scad — the generated file — rather than typed, so a
// board that moves J4 east fails here instead of in somebody's hands.
function occ_box(ref) = [for (o = OCC_TOP) if (o[0] == ref) o][0];
j4_box    = occ_box("J4");
j4_top_as = z_board_top_max + j4_box[5];                      // 20.21
collar_x0 = bx(sw3[0]) - (cap_ap[0] + 2*cap_collar_w)/2;      // 75.94
j4_plan   = collar_x0 - bx(j4_box[3]);                        //  0.64
assert(cap_style == "asbuilt"
       || j4_plan >= 0.40 || cap_guide_z0 >= j4_top_as + 0.20,
  str("THE KEYCAP COLLAR AND J4 ARE FIGHTING. The collar's west face is at ",
      "model x ", collar_x0, ", J4's east face at ", bx(j4_box[3]),
      " — ", j4_plan, " mm apart in plan — and the collar's underside is ",
      cap_guide_z0, " against J4's mated top at ", j4_top_as,
      " on the thickest board. One of those two has to be a clearance."));
// THE SWITCH MUST BOTTOM ON ITS OWN STOP. At full press the plug's skirt is
// at cap_bot - choc_trav and the housing top is choc_top: if that goes
// negative the ENCLOSURE is the travel stop and the switch never actuates.
// (The skirt is 24.60 sq around a ~15 mm housing, so it passes OUTSIDE it —
// this margin is the one that matters for anything the skirt could land on,
// and part="captravel" checks the shells for real.)
assert(cap_style == "asbuilt" || cap_bot - choc_trav > choc_top - 3.0,
  str("The plug's skirt reaches model z ", cap_bot - choc_trav,
      " at full press, against a Choc housing top at ", choc_top, "."));
// At full press the stem top is level with the 5.00 housing surface and the
// rim round it stands 0.50 higher, so the boss has to hang below the cap's
// top skin by more than the rim.
assert(cap_style == "asbuilt"
       || (H + cap_prd - cap_skin) - cap_boss_z0 >= choc_rim + 0.5,
  "The cap's top skin lands on the switch housing before the switch bottoms.");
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
// The horizon rule's east terminus. "asbuilt" measures to the APERTURE;
// every other style measures to the visible cap edge.
hz_gap = cap_mark == "rule" ? 1.2 : 3.5;
hz_end = cap_style == "asbuilt"
           ? bx(sw3[0]) - (cap_sz[0]+2*cap_gap)/2 - 3.5
           : sw3_mx - cap_w/2 - hz_gap;

// underside
reg_r  = [12, 20, 96, 56];       // regulatory panel  84 x 36 (min 45 x 30).
                                 // The descriptor needs 63 mm on its
                                 // longest line at a printable cap height.
bb_r   = [24, 58, 56, 76];       // Birth Byte plate seat 32 x 18
feet   = [[14,10],[93.4,10],[14,70],[93.4,70]];
foot_d = 8.0; foot_h = 0.6;

// fasteners
insert_hole = 3.2; insert_depth = 4.2;
boss_od = 6.6; pillar_od = 5.6; pillar_short = 0.15;
// The underside of every clamp pillar. Referenced to the THICKEST board so
// pillar_short is a guaranteed minimum gap rather than a nominal one.
z_pil = z_board_top_max + pillar_short;      // 14.61
hook_clr = 0.10;   // board capture hooks, above the thickest board
csink_d = 4.2; csink_h = 1.0; screw_clear = 2.4;
// CLOSURE SCREWS ARE M2 x 16 COUNTERSUNK, a stocked length. The heads sit
// csink_rec into the bosses, which puts the tip csink_rec + 16 up: 2.99 mm
// into a 4.0 mm insert and 1.21 mm short of the bottom of its bore. It also
// lifts the south-east head clear of the foot's 45 deg flare. H5, inside,
// is M2 x 6.
csink_rec = 1.60; screw_l = 16;
screw_grip = csink_rec + screw_l - z_pil;
assert(screw_grip >= 2.0 && screw_grip <= insert_depth - 0.3,
  str("THE CLOSURE SCREWS ARE THE WRONG LENGTH: ", screw_grip,
      " mm into a bore ", insert_depth, " deep. Too long jacks the case open."));

clear_margin = 0.3;    // the minclear gate's dilation

// =====================================================================
// [5] Helpers
// =====================================================================
module rrect(x0,y0,x1,y1,r)
  hull() for (p = [[x0+r,y0+r],[x1-r,y0+r],[x0+r,y1-r],[x1-r,y1-r]])
    translate(p) circle(r=r);

// The plan corner radius must be a TRUE offset of r_pl, or every facet of
// the bevel stack lands on a different corner arc and the stack ceases to
// be parallel to itself. The floor is 0.1, which is still a real arc at
// $fs 0.4.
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
  // bottom stack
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

// The plug's overmold may be 12.35 x 6.50 and a full mate brings it to about
// 0.45 mm from the receptacle's front face, which stands 0.90 mm inside the
// outer wall. The outer 0.60 mm of wall is relieved so the overmold enters
// it; 1.00 mm of wall stays round the shell opening.
usb_relief = [13.0, 6.9, 0.60];
module usb_cut() {
  // 10.2 x 3.7 round a receptacle 3.16 tall. The receptacle rides the
  // DELIVERED board and the cut is in the lid at nominal, so the gap is
  // 0.27 mm a side at nominal and 0.11 at either extreme.
  zc = z_board_top + 1.58;
  translate([bx(usb_x), D+1, zc]) rotate([90,0,0]) {
    translate([-5.1,-1.85,0]) cube([10.2,3.7,wall+2]);
    translate([-usb_relief[0]/2,-usb_relief[1]/2,0])
      cube([usb_relief[0], usb_relief[1], 1+usb_relief[2]]);
  }
}

// =====================================================================
// [8] BASE — floor, bay, cell pocket, rocker notch, underside marking
// =====================================================================
// HOLLOW FIRST, THEN FURNISH. bay_furniture() is clipped to the same
// cav_2d(0) footprint that cavity() is cut with, so unioning it into the
// shell before subtracting cavity() erases all of it.
//
// THE PLUG REBATE MUST STAY ON THE INSIDE OF THE FIX. cav_2d(-0.15) is
// LARGER than cav_2d(0), so as a global cut it is the same bug one order
// smaller: it would shave the top 2.60 mm off every boss. It is a rebate
// in the shell's rim and it cuts the shell only.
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
        // the top 2.2 mm. Rim left 1.45 mm = 3 perimeters at 0.4 plus a bead
        // -- BUT ONLY BELOW THE REVEAL. The seam's V takes 0.60 off the
        // outside over the last 0.60 mm of height, so the rim tapers 1.45 ->
        // 0.85 and the MATING FACE is 0.85 mm wide, not 1.45. Still two
        // perimeters, and measured: SPEC 12.1.
        translate([0,0,z_seam-2.2]) ex(3.0) cav_2d(-0.15);
      }
      bay_furniture();
    }
    rocker_cut();
    vent_cut();
    floor_screws();
    under_marks();
    duct_bore();
    bcyl(sw3, sw3_post_bore, sw3_post_deep+1, z_board_bot-sw3_post_deep);
  }
}

// EVERY PIECE OF BAY FURNITURE SINKS eps INTO THE FLOOR. A piece starting
// at exactly floor_t meets the shell across a coincident face, which CGAL
// treats as two volumes touching rather than one solid, and the part then
// exports as two shells.
bay_z0 = floor_t - eps;
module bay_furniture() {
  intersection() {
    translate([0,0,bay_z0]) ex(bay_h+eps) cav_2d(0);
    union() {
      // M2 bosses, floor -> board underside
      for (p = holes4) bcyl(p, boss_od, bay_h+eps, bay_z0);
      // non-metallic support column under the reserved post
      // Ø4.0: REVB-INTERFACE 3 reserves a Ø4 keep-clear here and the
      // top shell's half of this post is also 4.0.
      bcyl(post_nm, 4.0, bay_h+eps, bay_z0);
      // south-east closure post, outside the board outline
      translate([se_post[0],se_post[1],bay_z0]) cylinder(d=boss_od, h=bay_h+eps);
      // reaction post under the collapse key: press force goes
      // cap -> stem -> switch -> board -> post -> floor -> desk, so the
      // board works in compression, never in bending.
      // Annular at the top: it bears round the switch's centre post.
      bcyl(sw3, sw3_post_od, bay_h+eps, bay_z0);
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

// Rib height follows cell_lift: the cell sits on the plinth, so the ribs
// must reach cell_lift + cell_t and stand 0.60 mm proud of it.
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

duct_w = vent_pitch + vent_d + 0.40;   // 7.40
duct_h = 4.80;                         // the vents top out 4.65 above the floor
module duct() {
  // PROVISIONAL with the piezo. Collar seals to the board underside with a
  // foam ring — made by closing the case, same as the shield contact.
  difference() {
    union() {
      translate([bx(bz1[0])-bz_sz[0]/2-1.9, by(bz1[1])-bz_sz[1]/2-1.9, bay_z0])
        cube([bz_sz[0]+3.8, bz_sz[1]+3.8, bay_h+eps]);
      hull() {
        bcyl(bz1, 7.0, duct_h+1.0+eps, bay_z0);
        translate([vent_x-duct_w/2-1, wall, bay_z0])
          cube([duct_w+2, 3, duct_h+1.0+eps]);
      }
    }
    // ID clears the sounder's envelope with 0.3 per side; the collar tops
    // out level with the board underside and seals to it with a foam ring,
    // so the acoustic seal is made by closing the case — the same event
    // that makes the shield contact.
    // The cut must overshoot the collar at BOTH ends (bay_h + 2*eps), or
    // a 0.01 mm film of plastic caps the acoustic chamber.
    translate([bx(bz1[0])-bz_sz[0]/2-0.3, by(bz1[1])-bz_sz[1]/2-0.3, floor_t-eps])
      cube([bz_sz[0]+0.6, bz_sz[1]+0.6, bay_h+2*eps]);
  }
}
// The channel takes in the whole of the two inner vent holes; the outer pair
// ventilates the bay. It stops AT the cavity's wall plane: the outside of the
// shell is a 45 deg flare down here, so a bore that enters the wall comes out
// through it.
module duct_bore()
  hull() {
    bcyl(bz1, 5.0, duct_h, floor_t+eps);
    translate([vent_x-duct_w/2, wall, floor_t+eps]) cube([duct_w, 3, duct_h]);
  }

// MODEL frame, because one of the two follows the rocker and the rocker is
// not guaranteed to be on the south wall. The rocker's sits just inboard of
// its own terminals, wherever those are.
// Derived from rk_place()'s own origin, which is the wall's OUTER face at
// x = W — not the cavity's inner face at W - wall. SPEC 6.3a.
// The SOUTH-wall seats' cradle sits at by(56): its body spans y 18.00 to
// 25.00, clear of the rocker's terminal blades (y 10.20..16.70) by 1.30,
// and merged into the cell ribs at 24.30.
cradle_rk = rk_wall == "e"
  ? [W - rk_body_d - rk_term_l - 6, rk_u]           // (84.70, 34.00)
  : [rk_x + 6, by(56)];
// The cell's cradle: south-west raceway, between H2's boss and the piezo
// collar, and clear of the lead labyrinth to its north.
cradle_cell = [18.0, 11.5];
assert(cradle_cell[0] + 5 + 2.0 <= bx(bz1[0]) - bz_sz[0]/2 - 1.9 || a3_piezo,
  "THE CELL'S CONNECTOR CRADLE IS INSIDE THE PIEZO COLLAR.");
module disconnect_cradles()
  for (p = [cradle_cell, cradle_rk])
    translate([p[0], p[1], bay_z0]) difference() {
      translate([-5,-3.5,0]) cube([10,7,4.5]);
      translate([-4,-2.5,1.2]) cube([8,5,5]);
    }

module floor_screws() {
  for (p = holes3) {
    bcyl(p, screw_clear, floor_t+bay_h+board_t_max+1, -eps);
    translate([bx(p[0]),by(p[1]),-eps]) screw_head();
  }
  translate([se_post[0],se_post[1],-eps]) {
    cylinder(d=screw_clear, h=z_seam+2);
    screw_head();
  }
}
module screw_head() {
  cylinder(d=csink_d, h=csink_rec+eps);
  translate([0,0,csink_rec]) cylinder(d1=csink_d, d2=screw_clear, h=csink_h);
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

// Underside relief, extruding UPWARD into the floor. The underside type is
// MIRRORED IN X, which is what reads when a wide flat instrument is turned
// over about its NORTH-SOUTH axis — the natural way to flip a 107 x 79
// object. The bottom-view render uses the matching camera (rot 0,180,0);
// the two must always agree.
// Depth 0.4 puts every floor at 0.40 mm of print height: one filament swap
// -- AT A LAYER HEIGHT THAT DIVIDES 0.40, WHICH 0.15 DOES NOT (2.67). 0.10
// divides it, and also cut_cyan's 0.60 and the seam's 11.70, which is why
// the profile is 0.10. SPEC.md 9 #37, docs/print-profile.md 1.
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
        // Hollow only up to the face's inner plane, and NECK IT under
        // the deck: above band_hi the exterior walks in to inset ins_neck,
        // so the cavity has to walk in with it or the shell goes to zero
        // thickness. The transition is a 45 deg cone that parallels the
        // exterior flare, so nothing inside overhangs.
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
plug_boss_clr = 0.40;
module plug()
  difference() {
    union() {
      translate([0,0,z_seam-2.0]) linear_extrude(2.4)
        difference() { cav_2d(0); cav_2d(0.8); }
      // The ring's root on the wall, a 45 deg gusset. The lid prints face
      // down, so without it the ring starts as a 0.80 mm ledge in the air.
      difference() {
        translate([0,0,z_seam+0.02]) linear_extrude(1.18) cav_2d(-0.2);
        translate([0,0,z_seam]) linear_extrude(0.41) cav_2d(0.8);
        hull() {
          translate([0,0,z_seam+0.4]) linear_extrude(eps) cav_2d(0.8);
          translate([0,0,z_seam+1.2]) linear_extrude(eps) cav_2d(0);
        }
      }
    }
    // No ring under the board. The north gap is 0.30 mm and the ring is 0.80,
    // so it stops where the board is and the board lifts straight in. The
    // north wall still registers east of the chamfer.
    translate([0,0,z_seam-3]) linear_extrude(8) offset(delta=gap_n) board_2d();
    // the plug descends 2.0 below the seam and would otherwise sit inside
    // the rocker body (which reaches model y 69.2) and inside the wire
    // corridor. Notch it at both; 2 x 20 mm out of a 373 mm run.
    rk_place() translate([-rk_bez[0]/2 - 1, wall-1, z_seam-2.1])
      cube([rk_bez[0]+2, 4, 4]);
    translate([corr_x0 - 1, wall-1, z_seam-2.1]) cube([22, 4, 4]);
    // the base's bosses stand 0.40 mm above the seam, and the ones at H1 and
    // in the south-east corner reach into this ring's band
    for (c = concat([for (p = holes4) [bx(p[0]), by(p[1])]], [se_post]))
      translate([c[0], c[1], z_seam-2.1])
        cylinder(d=boss_od + 2*plug_boss_clr, h=2.6);
  }

// EVERY PIECE OF FURNITURE IS CLIPPED TO body(), NOT TO A CONSTANT PRISM.
// Above band_hi the shell walks in to inset 2.60 for the deck's neck, so
// anything standing near a wall up there falls outside a constant-inset
// prism and bursts through the neck. Clipping to body() finishes each post
// flush with whatever facet it reaches.
module face_furniture() {
  intersection() {
    body();
    translate([0,0,z_seam-2.0]) ex(H) cav_2d(-0.3);
    union() {
      // EVERY PILLAR THAT MUST NOT TOUCH THE BOARD IS REFERENCED TO THE
      // THICKEST BOARD, not the nominal one. pillar_short is the preload
      // gap the closure screws pull out; at z_board_top it was 0.15 mm and
      // a +10 % board is +0.16, so the nominal reference put these into
      // the board by 0.01 mm on the thick half of a run. From _max the gap
      // is 0.15 at the worst board and 0.47 at the thinnest, and it is a
      // gap at every board in between.
      for (p = holes3)
        bcyl(p, pillar_od, z_face_in-z_pil+0.4, z_pil);
      // H5: board-only retention. Reachable only with the base off, which
      // is the point — the board stays married to the top shell.
      bcyl(H5, pillar_od, z_face_in-z_pil+0.4, z_pil);
      // south-east closure post, top half
      translate([se_post[0],se_post[1],z_pil])
        cylinder(d=pillar_od, h=z_face_in-z_pil+0.4);
      // non-metallic post over the reserved (70,20): the one support
      // permitted inside the 44.88 mm no-fastener run round the chamfer
      bcyl(post_nm, 4.0, z_face_in-z_pil+0.4, z_pil);
      // shield ground pillars -> 3.0 mm FoF pads -> TP8 / TP9. These stay
      // on the NOMINAL board on purpose: the pad is 3.0 mm of conductive
      // foam and the 1.50 mm standoff is a 50 % compression. Referenced to
      // the nominal it runs 1.34 .. 1.66 (45 .. 55 %) across the range,
      // centred; referenced to _max it would run 1.66 .. 1.98 and start
      // losing contact force at the thin end, which is the end where a
      // shield ground failing open is invisible.
      for (p = [tp8,tp9]) bcyl(p, 5.0, z_face_in-(z_board_top+1.5)+0.4, z_board_top+1.5);
      // THE KEYCAP GUIDE COLLAR — half of a bearing, not a loose skirt.
      // It runs from cap_guide_z0 to the face plate's inner plane and the
      // plate's own 1.60 mm aperture wall continues it, so the plug slides
      // in one 4.40 mm bore. It is bored to cap_ap, the aperture, so the
      // collar and the hole can never disagree.
      //
      // Its height is set by the plug's engagement: 1.80 mm nominal at full
      // press, 1.64 at the thinnest board. It clears J4 in PLAN, by 0.64 mm,
      // which is asserted above.
      translate([bx(sw3[0]), by(sw3[1]), cap_guide_z0])
        linear_extrude(z_face_in - cap_guide_z0 + 0.40)
        difference() {
          cap_plan(-cap_gap-cap_collar_w);
          cap_plan(-cap_gap);
        }
      // two capture hooks so the board does not fall out of the top shell
      // when the base is lifted off. They are RIBS OFF THE CAVITY WALL.
      // Also on the thickest board, plus hook_clr: a hook whose underside
      // is at the NOMINAL board top is 0.16 mm inside a +10 % board and the
      // lid does not close on it. Landing it exactly ON z_board_top_max
      // would be a coincident-plane contact at the thick extreme, which is
      // two Nef volumes and a fitcheck that fails on a touch (SPEC 9 #23),
      // so the hook carries 0.10 mm of its own. It is a retention ledge
      // with 0.10 .. 0.42 mm of play, which is what a retention ledge is.
      for (yy=[20,50])
        translate([wall-0.5, by(yy)-4, z_board_top_max + hook_clr]) hull() {
          cube([bx(1.2)-wall+0.5, 8, 1.2]);
          // 45 deg root: the lid prints face down and this faces the bed
          cube([0.5, 8, 1.2 + bx(1.2) - wall]);
        }  // reaches board x 1.2 only —
                       // just inside the 1.5 mm inset of the parts blanket
      // Two snap bumps across the seam in the NE. That corner carries no
      // fastener and can carry none: the board perimeter from (65.95, 0)
      // round the chamfer to (96.00, 30.05) is 44.88 mm of no-metal run.
      // These are bumps ON THE PLUG WALL, non-metallic, and the nearest is
      // 19.1 mm from the radiator.
      snap_bumps();
    }
  }
}

module snap_bumps()
  for (p=[[bx(80), D-wall-0.5],[W-wall-0.5, by(14)]])
    translate([p[0], p[1], z_seam-1.9]) cylinder(d=2.6, h=1.5);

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
  // Height is DERIVED: the block must stop below the terminals (which
  // start at rk_cz - rk_term[1]/2) and must still overlap the body, whose
  // underside is rk_cz - rk_body[1]/2.
  z_top = rk_cz - rk_term[1]/2 - 0.30;      // clear under the terminals
  rk_place() translate([-5, y_rear + 0.2, bay_z0])
    cube([10, 1.6, z_top - bay_z0]);
}

module face_cuts() {
  // five pip apertures, straight Ø3.4 bores for the tile's light stubs
  for (p = pips) bcyl(p, pip_d, face_t+2, z_face_in-1);
  // four slots for the plateau's snap legs. Placed east of the shield
  // foil's east edge and off the tile's diagonal web arms — both checked
  // by the minclear gate, neither by eye.
  for (l = plat_legs)
    translate([bx(pip_c[0])+l[0], by(pip_c[1])+l[1], z_face_in-1])
      linear_extrude(face_t+2)
        square([plat_leg[0]+0.30, plat_leg[1]+2*plat_leg_fit], center=true);
  // COLLAPSE KEY APERTURE — cap_plan(-cap_gap), so the hole is the cap's
  // OWN outline offset by the gap and not a square: on a plug the gap IS
  // the visible line, so it has to be even all the way round.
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
    bcyl(p, insert_hole, insert_depth, z_pil-eps);
  translate([se_post[0],se_post[1],z_pil-eps])
    cylinder(d=insert_hole, h=insert_depth);
  face_type();
}

// THE INTERIOR ANTENNA LEGEND. The keep-out is annotated on the face
// plate's INNER surface so nobody optimises it away (REVB-INTERFACE 6.4
// asks for exactly this), and an interior label MAY NEVER REACH THE
// OUTSIDE OF THE OBJECT.
//
//   1. TWO LINES, 23.9 mm long, at cap 2.60 (which is what keeps
//      Michroma's 0.129 x cap stem printable) and at -45 deg. The angle
//      parallels the board's NE chamfer, board (70,0)->(96,26), which is
//      the edge the ESP32 module's antenna overhangs.
//   2. A CLIP. The prism is intersected with the face plate's own interior
//      footprint less 1.0 mm, so no edit to the string, the cap height or
//      the anchor can breach the skin. The clip is the permanent fix.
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
    // the horizon, interrupted by the collapse key's west flank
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

// THE HORIZON IS A PHYSICAL, COLOURED, CONTINUOUS BAND, and it is free
// because of where the seam already is.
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
// 373 mm perimeter. What is cyan above Z 11.70 and NOT visible: the base's
// boss tops and the top shell's registration plug.
//
// This swap needs no swap BACK, which is what makes it the cheap one;
// cut_cyan's does. Six pauses across the two shells -- 0.60/0.80/11.70 on
// the top shell, 0.40/0.70/11.70 on the base -- and the layer height that
// lets every one land on a layer is 0.10. SPEC.md 9 #36, #37.
z_swap = z_seam - reveal;                  // 11.70 on BOTH prints
// Drawn as the two reveal facets themselves, outset 0.05 mm — NOT as an
// intersection with body(), which put two coincident surfaces in the
// preview and speckled the whole elevation with depth fighting.
module seam_ink() color("#4FC3E0") {
  frus(z_swap,  z_seam,        -0.05,        reveal-0.05);
  frus(z_seam,  z_seam+reveal,  reveal-0.05, -0.05);
}

// render-only: the swapped filament sitting in the deboss floors, so a
// picture can show a colour that in reality comes from a pause at Z 0.60.
// SPLIT IN TWO, AND THE SPLIT IS THE POINT. The two ink layers on this
// face are not the same material and must not travel together:
// type_cyan() sits in a cut_cyan 0.60 mm deboss, BELOW the Z 0.60 swap,
// and prints Quantum Cyan; type_dark() sits in a cut_dark 0.45 mm deboss,
// ABOVE it, and prints in BODY COLOUR, reading by shadow alone. The Greek
// line is the only thing on cut_dark.
module face_ink() { face_ink_cyan(); face_ink_dark(); }
// what the swap at Z 0.60 actually lays into the deboss floors
module face_ink_cyan()
  color("#4FC3E0") translate([0,0,H-cut_cyan]) ex(cut_cyan-0.12) type_cyan();
// the Greek's BODY-COLOUR floor. For case.scad's own preview only — it must
// never be exported into the cyan group. See render_parts.scad.
module face_ink_dark()
  color("#0a0a0c") translate([0,0,H-cut_dark]) ex(cut_dark-0.08) type_dark();
// THE HAIRLINE. Render-only, and it is a by-product of the swap back to
// body colour rather than anything anyone chose.
//
// cut_cyan's floor is at print Z 0.60 and the swap has to be reversed or
// the whole shell comes out cyan (SPEC 9 #36). Between 0.60 and the
// reversal the top shell's outer boundary is ON THE DECK'S 45 deg FACE
// BEVEL, which runs print 0 -> 1.40, so the swap band paints a ring round
// the face. There is no vertical facet below 1.40 to hide it on: it can
// only be sized.
//
// bevel_back is the print Z of the swap back. 0.70 / 0.80 / 0.90 are one,
// two and three layers of cyan in the glyph floors and a 0.10 / 0.20 /
// 0.30 mm ring on the bevel. 0.80 SHIPS (SPEC 11, docs/print-profile.md 2).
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
                              H+cap_prd-cut_cyan+dz_board]) linear_extrude(cut_cyan-0.12)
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
//                  every clearance the occupant currently holds — and
//                  still report PASS. So: rocker_art() appears in
//                  assembly() and exploded(), and render_parts.scad takes
//                  the same solids split into rocker_body() /
//                  rocker_pad() / rocker_ink(). All FOUR appear in NO
//                  gate, and all four must stay out of occ_all(),
//                  shells() and probes().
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
// DERIVED FROM THOSE. 10.20 starts at the PANEL face; 6.50 starts at the
// BODY's bottom face; 16.70 starts at the bezel's TOP face. The chain that
// closes is:
//        1.50  bezel, proud of the panel
//      + 8.70  body, panel face to the body's bottom face   (11.70-1.50-1.50)
//      + 1.50  terminal shoulders                           (6.50-5.00)
//      + 5.00  bare blade beyond the shoulders              (16.70-11.70)
//      = 16.70 from the bezel top face  == the drawing's own 16.70
// so the real intrusion BEHIND THE PANEL is 15.20, not 16.70. The occupant
// models 16.70 behind the panel and is therefore 1.50 mm conservative.
// THAT IS LEFT EXACTLY AS IT IS: the error is in the safe direction, the
// gates are green against the pessimistic figure, and shrinking an
// occupant to match a drawing is how a gate stops checking.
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
//                   the paddle. 0.25 a side is the smallest gap that
//                   survives the moulding tolerance of both parts (about
//                   +-0.08 mm each on a 6 mm ABS feature) plus the swing,
//                   and it is also the smallest that resolves as a dark
//                   line in the east crop at 21.4 px/mm — which is the cue
//                   that the paddle is a separate part that moves. STILL
//                   A GUESS: no RS601HL has been on a caliper here.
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
rka_pad_w    =  5.90;            // GUESS, argued above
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
// The drawing shows the switch OFF: the half that is pressed IN is the
// circle's, and a pressed circle is IEC 60417-5008, OFF. Every marketing
// frame shows this product LIT, so the render mirrors the drawn profile
// and shows the BAR pressed: IEC 60417-5007, ON.
//
// rka_bar_south places the bar at the south end of the east wall. The east
// wall is seen from +x, so north falls on the viewer's RIGHT and the bar
// lands on the left — the side an I/O rocker conventionally carries it.
// Nothing electrical depends on this: the RS601HL is a 2-pole ON-OFF wired
// to J4 through two leads and it has no preferred hand.
//
// The two rest positions of a rocker ARE mirror images of each other, so
// "on" is the drawn silhouette mirrored in u. The SYMBOLS are not mirrored
// with it: they are printed on the paddle and stay on their own half while
// it rocks. That is why rka_marks() takes the flip and re-derives the film
// from the flipped surface, instead of the paddle and its marks sharing
// one mirror().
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
// translated along -y: a translated copy makes a shell whose thickness is
// t/cos(slope), which blows up where the section turns towards the panel
// normal, and the paddle's raised end turns hard. offset() in 2D is uniform
// everywhere on the profile by construction. The prism is clipped to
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
// view. See tools/render.py.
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

// cap_part() is the PRINTED OBJECT, cut at the nominal board, and it is
// what cap_print() exports. cap() is that part WHERE IT ACTUALLY SITS: the
// plug is pushed onto a switch standing on the delivered board, so the whole
// thing rides up and down with dz_board while the lid's bore does not. On
// every export dz_board is 0 and cap() and cap_part() are the same solid.
// The two legs, hanging from z = 0. stemgauge() prints the same module.
module cap_legs(leg)
  for (sx = [-1, 1]) translate([sx*choc_pitch/2, 0, 0]) hull() {
    translate([0,0,-(cap_leg_l - cap_leg_tip)])
      linear_extrude(cap_leg_l - cap_leg_tip + 0.20) square(leg, center=true);
    translate([0,0,-cap_leg_l]) linear_extrude(eps)
      square([leg[0]-0.50, leg[1]-0.60], center=true);
  }
module cap() translate([0,0,dz_board]) cap_part();
module cap_part() {
  // "asbuilt" is a top hat, kept as the reference shape. Every other style
  // is a plug: the size of its aperture, sliding inside it.
  fw = cap_w; fd = cap_d;
  translate([bx(sw3[0]), by(sw3[1]), 0]) {
    if (cap_style == "asbuilt") difference() {
      hull() {
        translate([0,0,H-face_t]) linear_extrude(eps)
          square([fw, fd], center=true);
        translate([0,0,H+cap_prd-eps]) linear_extrude(eps)
          square([fw-2*cap_prd, fd-2*cap_prd], center=true);
      }
      // THE DIMPLE. r 8.75 centred 8.40 above the top face meets that
      // face on a Ø4.90 circle and is 0.35 mm deep. It is the one feature
      // on this part that cannot print cleanly — the key prints TOP FACE
      // DOWN, so the dimple is a void in the first layers of the show
      // surface and has to be bridged. Kept in "asbuilt" only.
      translate([0,0,H+cap_prd+8.4]) sphere(r=8.75);   // shallow dish
    }
    // ---- THE PLUG ---------------------------------------------------
    // Nothing wider than cap_plan(0) may start below H: it would stand inside
    // the face plate. part="captravel" checks it.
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
      // ---- THE CHOC MOUNT ---------------------------------------------
      // A boss hung from the top skin whose underside rests on the stem's
      // top face, and TWO LEGS that push into the stem's slots. The boss
      // overlaps the skin by 0.20: coincident-plane contact is two Nef
      // volumes, not one.
      translate([0,0,cap_boss_z0])
        linear_extrude(H + cap_prd - cap_skin - cap_boss_z0 + 0.20)
          square(cap_boss, center=true);
      translate([0,0,cap_boss_z0]) cap_legs(cap_leg);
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
// has one chamfer used at two scales.
// A TRUE offset: the corner ARC grows with the inset, the corner CENTRE
// does not move.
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
          linear_extrude(plat_leg_l + plat_moat[2] + 0.10)
            square(plat_leg, center=true);
        // barb: a long lead-in below, a 45 deg shoulder above that ends
        // 0.05 mm under the face's inner plane
        zb = z_face_in - 0.05 - plat_barb - plat_barb_in;
        hull() for (k = [[0,0],[sgn*plat_barb, plat_barb_in],
                         [0, plat_barb_in + plat_barb]])
          translate([l[0], l[1] + sgn*(plat_leg[1]/2 - eps) + k[0], zb + k[1]])
            cube([plat_leg[0], eps, eps], center=true);
      }
    }
    // five straight bores for the tile's pips, and the web's recess. Printed
    // top face down the recess opens upward: no bridge, no support.
    for (q = pip_local()) translate([q[0], q[1], 0]) {
      translate([0,0,H-1])
        cylinder(d=pip_crown_d-0.15+2*tile_pip_clr, h=plat_h+2);
    }
    translate([-bx(pip_c[0]), -by(pip_c[1]), H-1])
      linear_extrude(1+tile_web+tile_web_clr[1])
        offset(r=tile_web_clr[0]) tile_web_2d();
    for (l = plat_legs) difference() {
      translate([l[0], l[1], H-1]) linear_extrude(1+plat_moat[2])
        square([plat_moat[0], plat_moat[1]], center=true);
      translate([l[0], l[1], H-2]) linear_extrude(4)
        square(plat_leg, center=true);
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
    translate([0,0,H-eps]) linear_extrude(eps)
      square([w, tile_gv_len], center=true);
    translate([0,0,H+tile_gv_d]) linear_extrude(eps)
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
    translate([0,0,H]) linear_extrude(tile_web) tile_web_2d();
    for (p = pips) {
      // light stub, down through the face to its inner plane
      bcyl(p, pip_d-2*tile_clr, face_t+eps, z_face_in);
      tile_pip(p);
    }
  }
  tile_grooves();
}
// one pip: a cylinder through the plateau, then a 45 deg chamfer over its
// whole proud height to the lit face, which is the bed surface in print
module tile_pip(p) {
  bcyl(p, pip_crown_d-0.15, plat_h, H);
  bcyl_cone(p, pip_crown_d-0.15, pip_top_d-0.15, pip_crown_h, H+plat_h);
}
module bcyl_cone(p,d1,d2,h,z)
  translate([bx(p[0]),by(p[1]),z]) cylinder(d1=d1,d2=d2,h=h);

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
// wall is not a footprint. Declared below, by hand, from the datasheet
// cited in [3] — and therefore ABLE TO DRIFT, which is disclosed in
// docs/EU-COMPLIANCE.md 4.5.
// =====================================================================
// (the `include` itself is at the TOP of this file, not here: [2] reads its
// board anchors out of OCC_ANCHOR via occ_anchor(), and OpenSCAD resolves
// an included file's variables at the point the include appears.)

// `internal` is occupant-vs-occupant, so an EMPTY occupants.scad passes it
// perfectly — nothing can collide with nothing. These asserts are the model
// refusing to run against a file that has silently lost the parts the
// design turns on. Named parts, not just a count, because a truncated file
// can have the right length.
function occ_has(list, ref) = len([for (o = list) if (o[0] == ref) 1]) > 0;

// BOARD ANCHORS ARE READ FROM THE BOARD, not typed here: the generator
// emits OCC_ANCHOR for every footprint on both sides and this looks them
// up, so a board move either propagates or fails loudly.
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

// THE OCCUPANTS SIT ON THE BOARD THAT ARRIVED, not on the one the case was
// cut for. Everything below reads z_board_top_as / board_t_as, so a gate run
// with -D board_t_as=1.76 puts a thick board in a nominal case — which is
// the situation that ships, and the one a board_t sweep cannot produce.
module occ_board()
  translate([0,0,z_board_bot]) linear_extrude(board_t_as) board_2d();

// U1's generated occupant is the BOUNDING BOX of a part rotated 45 degrees,
// so it overstates the module by up to 3.6 mm on the diagonal — enough to
// paint the reserved support post at (70,20) as a collision, when the
// interface doc measures 3.04 mm of real clearance to the module body.
// Drawn here as the true rotated square plus the radiator quad instead.
u1_c    = [79.288, 16.712];        // REVB-INTERFACE 2, FROZEN
u1_side = 17.25/sqrt(2);           // 12.198, the square before rotation
radiator = [[78.58,8.09],[87.91,17.42],[91.84,13.49],[82.51,4.16]];
module occ_u1() {
  translate([bx(u1_c[0]), by(u1_c[1]), z_board_top_as]) rotate([0,0,45])
    linear_extrude(2.6) square([u1_side, u1_side], center=true);
  translate([0,0,z_board_top_as]) linear_extrude(1.0)
    polygon([for (p = radiator) [bx(p[0]), by(p[1])]]);
}

// A1' MOVED BY NAME. gen_occupants.py reads the PCB, so until the PCB
// takes A1' every SW3 body and solder joint in occupants.scad sits where
// the board has it. A1' is a rigid footprint translation at unchanged
// orientation, so applying the same translation to SW3's occupants is
// exact, and it is a NO-OP once sw3_shift is [0,0]. Without this the gates
// are a false pass: the furniture moved and the thing it clears did not.
module sw3_move()
  translate([sw3_shift[0], -sw3_shift[1], 0]) children();

module occ_components() {
  occ_u1();
  for (o = OCC_TOP) if (o[0] != "U1")
    if (o[0] == "SW3") sw3_move()
      translate([bx(o[1]), by(o[4]), z_board_top_as])
        cube([o[3]-o[1], o[4]-o[2], o[5]]);
    else
      translate([bx(o[1]), by(o[4]), z_board_top_as])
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
    translate([0,0,z_board_top_as]) linear_extrude(2.0)
      offset(r=-1.5) board_2d();
    for (p = concat(holes4,[H5,post_nm])) bcyl(p, boss_od+0.6, 6, z_board_top_as-1);
    for (p = [tp8,tp9])  bcyl(p, 6.0, 6, z_board_top_as-1);
    for (p = pips)       bcyl(p, 5.0, 6, z_board_top_as-1);
    translate([bx(sw3[0]),by(sw3[1]),z_board_top_as-1])
      cube([17,17,6], center=false);
  }
}

// The keycap's stem socket necessarily interpenetrates the switch it rides
// on: a designed interference, subtracted BY NAME so it is visible in the
// source rather than fudged into a height.
module stem_clearance()
  translate([bx(sw3[0])-4.5, by(sw3[1])-3.5, z_board_top_as+2.5])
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
// see the banner over rocker_art().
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
// With the rocker on the east wall the pair also crosses the bay
// diagonally, from the rocker's own disconnect cradle down to the raceway,
// through the most congested part of the case — between the cell pocket's
// east ribs, SW3's reaction post and H4's boss. Modelled as a hull between
// the two ends rather than a bounding box: the box would swallow the
// reaction post and report a collision the real wire does not have.
module occ_wire_corridor() {
  translate([corr_x0, wall+0.05, z_board_bot - 2.0])
    cube([20, by(board_d) - wall - 0.05, 6]);
  // The run starts at the cradle's WEST FACE, not at its centre.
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
// SHELL AGAINST SHELL. fitcheck intersects the UNION of the shells with the
// occupants, so two shells sharing space is invisible to it. Every pair of
// printed parts that meet is intersected here. The lid is lifted 0.02 mm so
// that the seam, where the shells butt, is a gap and not a shared plane, and
// the snap bumps' designed 0.15 mm of interference is subtracted by name.
// The witness cube works as captravel()'s does: 12 facets is a PASS.
module shellclash() {
  translate([-20,-20,0]) cube(1);
  lift = 0.02;
  difference() {
    intersection() { base(); translate([0,0,lift]) top(); }
    translate([0,0,lift]) minkowski() { snap_bumps(); cube(0.02, center=true); }
  }
  intersection() { top(); translate([0,0,lift]) { tile(); die(); } }
  intersection() { tile(); translate([0,0,lift]) die(); }
}
module minclear() intersection() { shells(); minkowski() {
    occ_all(); sphere(r=clear_margin, $fn=8); } }

// =====================================================================
// [12b] LIVENESS — the converse of fitcheck, and the reason it exists
//
// Every gate in this file is a PRESENCE test: does A collide with B. But
// OpenSCAD's failure mode is ABSENCE, so an emptier model scores BETTER —
// fitcheck gets cleaner as geometry disappears.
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
  [bx(sw3[0])-3.2, by(sw3[1]),    probe_z],                 //  7 SW3 reaction post
  [bx(cell_x0-1.2), by(cell_y0+cell_d/2), floor_t+2.0],     //  8 cell rib, west
  [bx(cell_x0+cell_w/2), by(cell_y0-1.2), floor_t+2.0],     //  9 cell rib, north
  [bx(bz1[0])+bz_sz[0]/2+1.1, by(bz1[1])+3, floor_t+2.0],   // 10 piezo collar, east wall
  cradle_probe,                                             // 11 cell disconnect cradle
  cradle_rk_probe,                                          // 12 rocker disconnect cradle
];
cradle_probe    = [cradle_cell[0], cradle_cell[1], bay_z0+0.6];
cradle_rk_probe = [cradle_rk[0],   cradle_rk[1],         bay_z0+0.6];
// PROBE 13, the rocker buttress, is placed THROUGH rk_place() rather than
// as a computed point. A witness you have to re-derive by hand can lie in
// either direction; one that rides the same transform cannot.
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
// disappears the number moves to the seam and the check fails.
module manifest() {
  echo(str("MANIFEST base ",  z_board_bot,              " ", 1));
  echo(str("MANIFEST top ",   H - (z_seam - 2.0),       " ", 1));
  echo(str("MANIFEST die ",   plat_h + plat_leg_l,      " ", 1));
  // the cap is exported PRINT-SIDE-DOWN (cap_print), so like the tile its
  // manifest height is the part's own height, not its assembly altitude
  // NOT cap_bot: the legs hang 1.90 mm BELOW the plug's skirt.
  echo(str("MANIFEST cap ",   H + cap_prd - cap_low,    " ", 1));
  // the tile is exported PRINT-SIDE-DOWN, so its manifest height is the
  // part's own height and not its altitude in the assembly
  echo(str("MANIFEST tile ",  H + plat_h + pip_crown_h - z_face_in, " ", 1));
  echo(str("MANIFEST gauge ", 9.0,                      " ", 2));
  echo(str("MANIFEST capgauge ", face_t,                " ", 1));
  echo(str("MANIFEST stemgauge ", 2.0 + cap_leg_l,      " ", 3));
  echo(str("PROBES ", len(probe_pts()) + 1));   // +1 = the rk_place()'d one
}

// =====================================================================
// [13] Output
// =====================================================================
// A PREVIEW OF THE PARTS SIDE BY SIDE, NOT A BUILD PLATE: the colour plan
// puts the shells and the cap on plates that pause for cyan and the die,
// tile and gauge on plates that do not, so a real unit is FOUR plates.
// docs/print-profile.md has the split.
// Every *_print part is rotate([180,0,0]), which MIRRORS Y: each one comes
// out spanning -depth..0, not 0..depth. Offsets here add that depth back,
// so a cell's translate is where the part's SOUTH edge lands.
//   base    Y   0.00 ..  79.40      top   Y -79.40 .. 0
//   cap     Y -29.80 ..  -5.20      die   Y -57.84 .. -21.56
//   tile    Y -50.70 .. -28.70      gauge Y -20.00 .. -4.95  (X -30..14.65)
module plate() {
  // Each *_print part is rotate([180,0,0]), which mirrors Y, so a part's
  // own bbox is not at the origin. Offsets place a part's SOUTH-WEST
  // corner at the cell coordinate; they are its measured local minimum
  // subtracted. Cells are 8 mm apart.
  //   part   local X            local Y            cell
  //   base     0.00..107.40       0.00.. 79.40     (  0.0,   0.0)
  //   top      0.00..107.40     -79.40..  0.00     (  0.0,  87.4)
  //   die     35.56.. 71.84     -57.84..-21.56     (115.4,   0.0)
  //   tile    42.70.. 64.70     -50.70..-28.70     (115.4,  44.3)
  //   cap     77.49..102.09     -29.80.. -5.20     (115.4,  74.3)
  //   gauge  -30.00.. 14.65     -20.00.. -4.95     (115.4, 106.9)
  base();
  translate([  0.00, 166.80, 0]) top_print();
  translate([ 79.84,  57.84, 0]) die_print();
  translate([ 72.70,  94.98, 0]) tile_print();
  translate([ 37.91, 104.08, 0]) cap_print();
  translate([145.40, 126.88, 0]) gauge();
}

// the plateau prints TOP FACE DOWN: its A-surface is a bed surface and
// every other facet either narrows or widens at exactly 45 deg.
module die_print() translate([0,0,H+plat_h]) rotate([180,0,0]) die();
module top_print() translate([0,0,H]) rotate([180,0,0]) top();
// The tile prints CROWN-DOWN and is exported that way, so host/stlcheck.py
// — the only automated printability check in this repo — reads it in the
// orientation it is printed in: zero overhang over 45 deg.
module tile_print() translate([0,0,H+plat_h+pip_crown_h]) rotate([180,0,0]) tile();
// The cap prints TOP FACE DOWN: its show surface is the bed plane and its
// deboss lands at the same PRINT z as the shell's, so the Z 0.60 swap
// colours it (SPEC 7.6.1). Exported that way it is 497.5 mm2 of bed
// contact against 20.0 mm2 floating, and that 20.0 is the cyan mark's own
// bridged floor at Z+0.60. The 93 mm2 stlcheck calls "overhang > 45" is
// the 45.000 deg bevel's tessellated corner ARCS; the flats are exactly
// 45. As a plug the part stands H + cap_prd - cap_bot = 4.80 mm.
module cap_print() translate([0,0,H+cap_prd]) rotate([180,0,0]) cap_part();

// =====================================================================
// THE SLIDING-GAP COUPON — the one number here that has to be MEASURED
// =====================================================================
// cap_gap is 0.35 mm per side and it is a BEARING clearance, not a static
// one: the plug slides in this hole for the life of the product. Three
// things eat it and only one is under this file's control:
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

// THE LEG COUPON. The legs are a friction fit in a moulded slot, so their
// thickness is measured on a switch and not calculated. Three chips printed
// legs up, as the cap is; 1, 2 and 3 notches are 1.00, 1.10 and 1.20 mm.
// Push each into SW3. Take the thickest that seats by hand without force and
// set cap_leg[0] to it.
stem_gauge_t = [1.00, 1.10, 1.20];
module stemgauge()
  for (i = [0:len(stem_gauge_t)-1]) translate([7 + i*18, 5, 0]) {
    difference() {
      translate([-7,-5,0]) cube([14, 10, 2.0]);
      for (n = [0:i]) translate([-5.5 + n*2.4, -5.5, -1]) cube([1.2, 1.7, 4]);
    }
    translate([0,0,2.0]) rotate([180,0,0]) cap_legs([stem_gauge_t[i], cap_leg[1]]);
  }

// =====================================================================
// THE TRAVEL GATE — "the switch bottoms out on ITS OWN stop"
// =====================================================================
// Intersects the cap at rest AND the cap pushed all the way down with the
// shells. Both must be EMPTY: the switch has to bottom out on ITS OWN
// stop, never on the face plate. A real intersection and not an assert,
// because an assert can only check the numbers someone thought to write
// down.
//
// The switch housing is in it, as the 15.00 square it is in plan, because the
// plug comes down round it. The stem well is left out: the boss and the legs
// belong there.
//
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
// THE COUNT IS TRIANGLES, NOT "Volumes:". OpenSCAD only prints the Volumes
// block when the result goes down the CGAL Nef path, and a lone cube does
// not: it takes the polyset path and prints no Volumes line at all. The
// exported mesh is the artefact both branches actually differ in.
//
// base() IS DELIBERATELY NOT IN THE INTERSECTION -- it is 4.35 mm of
// daylight and an assert. The plug's lowest point at full press is
// cap_low - choc_trav = 16.10; base()'s highest is z_board_bot =
// 12.70. Unioning two big Nef solids to prove that gap doubled this gate's
// runtime for nothing.
assert(cap_style == "asbuilt" || cap_low - choc_trav > z_board_bot + 2.0,
  str("The plug reaches model z ", cap_low - choc_trav,
      " at full press and the BASE tops out at ", z_board_bot,
      ". captravel() only intersects top(); it has to stay that way for a ",
      "reason, and this margin is the reason."));
module choc_housing()
  translate([bx(sw3[0]), by(sw3[1]), z_board_top_as]) difference() {
    linear_extrude(choc_h + choc_rim) square(15.0, center=true);
    translate([0, -0.6, -1]) linear_extrude(choc_h + 3)
      square([10.6, 6.0], center=true);
  }
module captravel() {
  translate([-20,-20,0]) cube(1);          // the witness
  intersection() {
    union() { cap(); translate([0,0,-choc_trav]) cap(); }
    union() { top(); choc_housing(); }
  }
}

module exploded() {
  color("#4a4d55") base();
  translate([0,0, 26]) color("#5a5d66") top();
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
// "base_lit" adds the render-only ink layer and must never be exported to
// STL -- it ships 172 loose glyph solids sitting in the marking recesses.
if      (part == "base")      base();
else if (part == "base_lit") { color(under_scheme=="white" ? "#e9ecec":"#1b1b1e")
                               base(); under_ink(); }
else if (part == "top")       top();
else if (part == "top_print") top_print();
else if (part == "cap")       cap();
else if (part == "cap_print") cap_print();
else if (part == "captravel") captravel();
else if (part == "capgauge")  capgauge();
else if (part == "stemgauge") stemgauge();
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
else if (part == "shellclash") shellclash();
else if (part == "minclear")  minclear();
else if (part == "probes")    probes();
else if (part == "manifest")  manifest();
// AN EXPLICIT NO-OP, and it is not decoration. Any file that INCLUDES this
// one to reuse its modules -- render_parts.scad does -- has to be able to
// turn the dispatch off, and without a part name that matches nothing the
// final `else` below renders the WHOLE ASSEMBLY inside every one of
// render_parts.scad's material groups.
else if (part == "none")      ;      // include-only. See render_parts.scad.
else                          assembly();
