// =====================================================================
// Kybos QREG-2000 — CONCEPT A · "SLATE" (round 2, owner-selected)
// Massing / CMF study. NOT print-ready engineering — evocative geometry
// at honest external dimensions. Renders via preview (colors).
//
// Round-2 changes (design review):
//   * Battery is now the 602540 protected cell: 6.0 x 25 x 40 mm,
//     ~600 mAh, JST-PH pigtail. Two variants below.
//   * The five die pips ARE the status interface: a subtly raised
//     die-face plateau replaces the CHRG/FULL capsule, the STATUS port
//     and all their labels. Three pips are lit by the real board LEDs
//     through printed/bent clear-filament light guides (no respin);
//     two pips are concave black relief, completing the quincunx.
//     die_mode="full" mocks the future five-firmware-LED die
//     (REQUIRES A DIGITAL-SIDE BOARD REV — future option only).
//   * RST/BOOT are OFF the face: under-lid rescue tools (4 screws off).
//   * No window anywhere: the RF shield is fully internal (product
//     policy). Copper foil on lid inner face + foam to TP8/TP9 as ever.
//
// VARIANT A1 — thin bay (battery beside the board, south bay):
//   Stack: 1.6 floor + 1.6 standoff + 1.6 PCB + 6.8 (JST 6.0+0.8)
//          + 1.6 lid                                = 13.2 external
//   Bay: cell lies flat, 6.0 thick -> 1.6+6.0+0.4 = 8.0 top, ceiling
//        11.6 -> 3.6 mm spare. (Bay accepts up to an 8 mm cell with
//        ZERO external change: 1.6+8+0.4 = 10.0 < 11.6.)
//   Footprint: x = 1.6+0.4+70+3.0+1.6              = 76.6
//              y = 2.0+0.4+50+1.6 rib+25.8 bay+2.0 = 81.8
//   EXTERNAL: 76.6 x 81.8 x 13.2 mm
//
// VARIANT A2 — under-board stack (original small footprint):
//   Stack: 1.6 floor + 6.4 bay (6.0 cell + 0.4) + 1.6 PCB
//          + 6.8 + 1.6 lid                          = 18.0 external
//   Footprint: 76.6 x (2.0+0.4+50+3.0 raceway+2.0) = 57.4
//   EXTERNAL: 76.6 x 57.4 x 18.0 mm
//
// LIGHT-GUIDE MAPPING (no-respin default) — and its defense:
//   SW pip     = CHRG (red)    : charge starts the story, bottom-left
//   CENTER pip = STATUS (blue) : the heartbeat at the die's heart;
//                                firmware-driven, can be driven brighter
//   NE pip     = FULL (green)  : the charge diagonal completes
//   Lit diagonal reads as die-face "3"; NW/SE stay as concave black
//   relief pips — real sculpture, not fake indicators — completing the
//   Superposition Five. Guides: 1.75 mm clear filament, heat-bent,
//   seated in printed channel clips on the lid underside, LED->pip runs
//   ~25-30 mm. VERIFY brightness on first build; fallback = slide die_c
//   toward the charger LEDs (STATUS alone survives a long run because
//   firmware sets its drive current).
//
// CMF: matte black (PolyTerra Charcoal / black PETG). Graphics = 0.6 mm
// recessed pockets floored in Quantum Cyan by a filament swap while the
// lid prints face-down. With the raised die (0.9 proud), the swap layer
// sits at pocket-floor height: the die's own pips stay black-in-black
// (premium, like a real black die) and the swap shows on the lid edge
// as a cyan hairline ring at the parting line — the horizon line,
// physically real. Screws: 4 x M2 from below into inserts in the lid
// pillars. Antenna edge plastic-only; all metal >8 mm away. No respin.
//
// Model frame: y = 0 at SOUTH exterior face, +y north, z up.
// Board top-left (board frame 0,0) sits at model (2.0, D-2.4).
// =====================================================================

variant  = "A1";       // "A1" thin bay | "A2" under-board stack
die_mode = "norespin"; // "norespin" 3 guided pips | "full" 5 fw LEDs (future, needs board rev)

$fn = 48;

// ---- palette ---------------------------------------------------------
C_BODY   = [0.13,0.13,0.14];   // matte black
C_PLAT   = [0.20,0.20,0.22];   // die plateau (catches light slightly)
C_INLAY  = [0.31,0.76,0.88];   // Quantum Cyan #4FC3E0
C_DARK   = [0.05,0.05,0.06];
C_PIPOFF = [0.09,0.09,0.10];   // unlit relief pip
C_LED_R  = [1.0,0.25,0.2];
C_LED_G  = [0.3,0.95,0.45];
C_LED_B  = [0.35,0.7,1.0];
C_AMBER  = [1.0,0.686,0.235];  // Indicator Amber #FFAF3C (full mode)
C_ROCKER = [0.08,0.08,0.09];

// ---- envelope --------------------------------------------------------
W = 76.6;
D = (variant=="A1") ? 81.8 : 57.4;
H = (variant=="A1") ? 13.2 : 18.0;
r_pl = 3.0;  ch_t = 1.0;  ch_b = 0.8;

// z of USB plug-shell center: board_top + 1.6
usb_z = (variant=="A1") ? 6.4 : 11.2;
// rocker x centre (board frame): A1 = bay SE corner wall; A2 = under J4
rock_x = (variant=="A1") ? 63 : 34;

function bx(x) = 2.0 + x;
function by(y) = D - 2.4 - y;

// die plateau centre = board-field centre, board (35,25)
die_c = [bx(35), by(25)];
die_w   = 19;     // plateau square
die_r   = 4.0;    // plateau corner radius
die_h   = 0.9;    // proud of the face
pip_s   = 3.9;    // quincunx half-pitch
pip_d   = 3.2;

// ---- helpers ---------------------------------------------------------
module rrect(w,d,r) translate([r,r]) offset(r=r) square([w-2*r,d-2*r],center=false);

module slab() {
  hull() {
    translate([0,0,ch_b])        linear_extrude(0.01) rrect(W,D,r_pl);
    translate([ch_b,ch_b,0])     linear_extrude(0.01) rrect(W-2*ch_b,D-2*ch_b,max(r_pl-ch_b,0.5));
  }
  translate([0,0,ch_b]) linear_extrude(H-ch_b-ch_t) rrect(W,D,r_pl);
  hull() {
    translate([0,0,H-ch_t])      linear_extrude(0.01) rrect(W,D,r_pl);
    translate([ch_t,ch_t,H-0.01]) linear_extrude(0.01) rrect(W-2*ch_t,D-2*ch_t,max(r_pl-ch_t,0.5));
  }
}

module t(s, sz, ha="left", sp=1.15)
  text(s, size=sz, font="Liberation Sans:style=Bold",
       halign=ha, valign="center", spacing=sp);

module inlay() color(C_INLAY) translate([0,0,H+0.02]) linear_extrude(0.06) children();

// ---- body ------------------------------------------------------------
difference() {
  color(C_BODY) slab();
  // USB-C, west wall (board y~27)
  color(C_DARK) translate([-0.1, by(27)-5, usb_z-2.1]) cube([3.0, 10, 4.2]);
  // rocker aperture, south wall: 13.7 x 9.2
  color(C_DARK) translate([bx(rock_x)-6.85, -0.4, 2.0]) cube([13.7, 3.0, 9.2]);
}

// ---- die-face plateau (the status interface) -------------------------
// raised die face, chamfered edge; pips are concave like a real die
difference() {
  color(C_PLAT) hull() {
    translate([die_c[0]-die_w/2, die_c[1]-die_w/2, H-0.01])
      linear_extrude(0.01) rrect(die_w, die_w, die_r);
    translate([die_c[0]-die_w/2+die_h, die_c[1]-die_w/2+die_h, H+die_h-0.01])
      linear_extrude(0.01) rrect(die_w-2*die_h, die_w-2*die_h, die_r-0.5);
  }
  // five concave pip recesses
  color(C_PIPOFF) for (p=[[-1,-1],[1,1],[-1,1],[1,-1],[0,0]])
    translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s, H+die_h-0.55])
      cylinder(d=pip_d, h=1);
}
// lit pips (flush clear guide ends, shown lit)
module pip(px,py,c) color(c)
  translate([die_c[0]+px*pip_s, die_c[1]+py*pip_s, H+die_h-0.5]) cylinder(d=pip_d-0.4, h=0.45);
if (die_mode=="norespin") {
  pip(-1,-1, C_LED_R);   // SW = CHRG
  pip( 0, 0, C_LED_B);   // CENTER = STATUS heartbeat
  pip( 1, 1, C_LED_G);   // NE = FULL
} else {                 // "full": five firmware LEDs — FUTURE, NEEDS BOARD REV
  for (p=[[-1,-1],[1,1],[-1,1],[1,-1],[0,0]]) pip(p[0],p[1], C_AMBER);
}

// ---- inlay graphics (recessed cyan, layer-swap) ----------------------
// hairline frame around the electronics field
inlay() difference() {
  translate([bx(1), by(50.6)]) square([68, 51.2]);
  translate([bx(1)+0.5, by(50.6)+0.5]) square([67, 50.2]);
}
// engraved ring around the die plateau (names it as the instrument)
inlay() translate(die_c) difference() { circle(d=die_w+6.4); circle(d=die_w+5.2); }

if (variant=="A1") {
  // nameplate facia on the battery deck (south field)
  inlay() translate([bx(4), 22]) t("KYBOS", 6.4, "left", 1.28);
  inlay() translate([bx(4), 14.5]) t("QREG-2000", 3.6, "left", 1.3);
  inlay() translate([bx(4), 8.4]) t("QUANTUM RANDOM EVENT GENERATOR", 2.1, "left", 1.18);
  inlay() translate([bx(4), 4.4]) t("LI-PO 3.7V INSIDE - NO USER PARTS", 1.7, "left", 1.15);
} else {
  // A2: nameplate inside the field, SW corner
  inlay() translate([bx(4), 13.6]) t("KYBOS", 5.0, "left", 1.28);
  inlay() translate([bx(4), 8.6]) t("QREG-2000", 2.8, "left", 1.3);
}

// USB label debossed on the wall
color([0.35,0.35,0.37]) translate([0.02, by(27), usb_z+3.8])
  rotate([90,0,-90]) linear_extrude(0.05)
    text("USB-C", size=1.8, font="Liberation Sans:style=Bold",
         halign="center", valign="center", spacing=1.2);

// ---- rocker + USB cavity (render dressing) ---------------------------
color(C_ROCKER) translate([bx(rock_x)-7.5, -1.0, 1.5]) cube([15, 1.6, 10.5]);
color(C_ROCKER) translate([bx(rock_x)-5.5, -3.4, 3.4]) rotate([8,0,0]) cube([11, 3.2, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, usb_z-1.6]) cube([1.0, 9, 3.2]);
