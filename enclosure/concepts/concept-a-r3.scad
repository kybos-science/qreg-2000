// =====================================================================
// Kybos QREG-2000 — CONCEPT A · "SLATE" — ROUND 3 variation matrix
// Baseline: variant A2 (under-board battery stack), owner-selected.
//   EXTERNAL 76.6 x 57.4 x 18.0 mm
//   Stack: 1.6 floor + 6.4 bay (602540 cell 6.0 + 0.4) + 1.6 PCB
//          + 6.8 (JST 6.0 + 0.8) + 1.6 lid = 18.0
// Massing / CMF study. NOT print-ready engineering — evocative geometry
// at honest external dimensions. Preview renders (colors).
//
// Round-3 brief: A1 dropped; iterate (1) the die surround, (2) the
// wordmark treatment, (3) box-level detail — from near-minimal to more
// expressive — without losing round 2's cleanness. All marks remain
// printed relief / layer-swap inlay: no stickers on A-surfaces (policy;
// the one sanctioned sticker stays the Birth Byte plate, underside).
//
// PARAMS ----------------------------------------------------------------
//  die_style:
//   "flush"   pips cut directly into the lid face — no plateau, no ring
//   "plateau" raised 19x19x0.9 die plateau, chamfered, NO surround
//   "ring"    plateau + cyan hairline circle inlay (round-2 current)
//   "plinth"  two-tier: 26x26x0.5 square plinth under the die plateau
//   "well"    chamfered square recess, die face sunk 1.1 into the lid
//  word_style:
//   "corner"  KYBOS / QREG-2000 lockup, SW corner (round-2 current)
//   "spine"   vertical wordmark spine along the east edge, reads S->N
//   "wall"    KYBOS debossed on the south wall; face keeps only
//             QREG-2000 microcaps (deboss = printed relief, no color)
//   "plate"   full-width instrument nameplate strip: rule + KYBOS +
//             QREG-2000 + canonical descriptor; Greek tagline debossed
//             dark on the north strip (engraving-equivalent only — never
//             cyan, per brand rules)
//  box_style:
//   "clean"   round-2 slab: chamfered edges, hairline field frame
//   "horizon" + ONE physical horizon groove around all four walls at
//             49% of height, floor shown Quantum Cyan (filament swap in
//             the tub print). Brand: the 49->51% break made physical.
//   "ribbed"  horizon + stepped lid reveal + grip-rib grooves on E/W
//             walls (south end, clear of USB) + corner foot pads
//
// Shared facts unchanged from CONCEPTS.md: board 70x50x1.6 top-only;
// USB-C west wall (board y~27); KCD11 rocker 13.7x9.2 south wall;
// antenna east edge plastic-only (no metal within 8 mm — rib grooves
// thin the wall to 0.9 there: plastic, allowed); copper-foil shield on
// lid inner face + conductive foam to TP8(29,2)/TP9(2,16); M2 clamp
// stack through (3,3)(3,47)(58,2.5)(45,47), screws from below into lid
// pillars; RST/BOOT under-lid; no windows (product policy).
// Die LED mapping (no-respin): SW=CHRG red, CENTER=STATUS blue,
// NE=FULL green; NW/SE concave relief. Future 5-LED mock: concept-a.scad
// die_mode="full" (needs digital-side board rev — not rev A).
//
// Model frame: y = 0 at SOUTH exterior face, +y north, z up.
// Board top-left (board frame 0,0) sits at model (2.0, D-2.4).
// =====================================================================

die_style  = "ring";    // flush | plateau | ring | plinth | well
word_style = "corner";  // corner | spine | wall | plate
box_style  = "clean";   // clean | horizon | ribbed

$fn = 48;

// ---- palette ---------------------------------------------------------
C_BODY   = [0.13,0.13,0.14];   // matte black
C_PLAT   = [0.20,0.20,0.22];   // die plateau (catches light slightly)
C_PLINTH = [0.165,0.165,0.18]; // plinth tier, between body and plateau
C_INLAY  = [0.31,0.76,0.88];   // Quantum Cyan #4FC3E0
C_DARK   = [0.05,0.05,0.06];
C_PIPOFF = [0.09,0.09,0.10];   // unlit relief pip
C_DEBOSS = [0.30,0.30,0.32];   // uncolored relief marks (walls, Greek)
C_LED_R  = [1.0,0.25,0.2];
C_LED_G  = [0.3,0.95,0.45];
C_LED_B  = [0.35,0.7,1.0];
C_ROCKER = [0.08,0.08,0.09];

// ---- envelope (A2 fixed) ---------------------------------------------
W = 76.6;  D = 57.4;  H = 18.0;
r_pl = 3.0;  ch_t = 1.0;  ch_b = 0.8;
usb_z  = 11.2;   // USB plug-shell center z (board_top + 1.6)
rock_x = 34;     // rocker x centre, board frame

function bx(x) = 2.0 + x;
function by(y) = D - 2.4 - y;

// ---- die geometry ----------------------------------------------------
die_c    = [bx(35), by(25)];   // board-field centre
die_w    = 19;    die_r = 4.0;
die_h    = 0.9;                // plateau proud height (plateau/ring)
plinth_w = 26;    plinth_h = 0.5;  die_h2 = 0.8;   // plinth tiers
well_d   = 1.1;                // well sink depth
pip_s    = 3.9;   pip_d = 3.2;
PIPS5    = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]];

// die-face top surface z, per style
dz = (die_style=="flush")  ? H
   : (die_style=="well")   ? H - well_d
   : (die_style=="plinth") ? H + plinth_h + die_h2
   :                         H + die_h;

// ---- helpers ---------------------------------------------------------
module rrect(w,d,r) translate([r,r]) offset(r=r) square([w-2*r,d-2*r],center=false);

module slab() {
  hull() {
    translate([0,0,ch_b])         linear_extrude(0.01) rrect(W,D,r_pl);
    translate([ch_b,ch_b,0])      linear_extrude(0.01) rrect(W-2*ch_b,D-2*ch_b,max(r_pl-ch_b,0.5));
  }
  translate([0,0,ch_b]) linear_extrude(H-ch_b-ch_t) rrect(W,D,r_pl);
  hull() {
    translate([0,0,H-ch_t])       linear_extrude(0.01) rrect(W,D,r_pl);
    translate([ch_t,ch_t,H-0.01]) linear_extrude(0.01) rrect(W-2*ch_t,D-2*ch_t,max(r_pl-ch_t,0.5));
  }
}

module t(s, sz, ha="left", sp=1.15)
  text(s, size=sz, font="Liberation Sans:style=Bold",
       halign=ha, valign="center", spacing=sp);

module inlay() color(C_INLAY) translate([0,0,H+0.02]) linear_extrude(0.06) children();

// perimeter ring in plan, from `inset` inward by `wdt` (inset may be <0)
module ring2d(inset, wdt) difference() {
  translate([inset,inset])         rrect(W-2*inset,       D-2*inset,       max(r_pl-inset,0.5));
  translate([inset+wdt,inset+wdt]) rrect(W-2*(inset+wdt), D-2*(inset+wdt), max(r_pl-inset-wdt,0.5));
}
module hgroove_cut(z0, ht, depth)
  translate([0,0,z0]) linear_extrude(ht) ring2d(-0.3, depth+0.3);

module pip_cuts(z)   // concave recesses, all five
  color(C_PIPOFF) for (p=PIPS5)
    translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s, z-0.55]) cylinder(d=pip_d, h=1);

// ---- body ------------------------------------------------------------
difference() {
  color(C_BODY) slab();
  // USB-C, west wall (board y~27)
  color(C_DARK) translate([-0.1, by(27)-5, usb_z-2.1]) cube([3.0, 10, 4.2]);
  // rocker aperture, south wall: 13.7 x 9.2
  color(C_DARK) translate([bx(rock_x)-6.85, -0.4, 2.0]) cube([13.7, 3.0, 9.2]);
  // Birth Byte plate locating recess, underside (all variants)
  color(C_DARK) translate([W/2-16, D/2-10, -0.1]) cube([32, 20, 0.5]);

  // box-level details
  if (box_style=="horizon" || box_style=="ribbed")
    color(C_DARK) hgroove_cut(0.49*H - 0.5, 1.0, 0.7);   // THE horizon line
  if (box_style=="ribbed") {
    color(C_DARK) hgroove_cut(H-2.2, 0.5, 0.5);          // stepped lid reveal
    for (yy=[9.4,12.6,15.8,19.0]) {                      // grip ribs, E/W walls
      color(C_DARK) translate([-0.3,   yy-0.9, 2.2]) cube([0.9, 1.8, H-4.6]);
      color(C_DARK) translate([W-0.6,  yy-0.9, 2.2]) cube([0.9, 1.8, H-4.6]);
    }
  }

  // die styles that cut INTO the lid
  if (die_style=="flush") pip_cuts(dz);
  if (die_style=="well") {
    color(C_PLAT) hull() {
      translate([die_c[0]-11.2, die_c[1]-11.2, H-0.2])
        linear_extrude(0.35) rrect(22.4, 22.4, 4.6);
      translate([die_c[0]-9.8, die_c[1]-9.8, H-well_d])
        linear_extrude(0.01) rrect(19.6, 19.6, 4.0);
    }
    pip_cuts(dz);
  }
}

// horizon groove floor: Quantum Cyan band (filament swap in the tub print)
if (box_style=="horizon" || box_style=="ribbed")
  color(C_INLAY) translate([0,0,0.49*H - 0.22]) linear_extrude(0.44) ring2d(0.55, 0.2);

// foot pads (ribbed only)
if (box_style=="ribbed")
  color(C_DARK) for (fp=[[7,7],[W-7,7],[7,D-7],[W-7,D-7]])
    translate([fp[0], fp[1], -0.7]) cylinder(d=8, h=0.8);

// ---- die-face styles built ON the lid --------------------------------
if (die_style=="plateau" || die_style=="ring") {
  difference() {
    color(C_PLAT) hull() {
      translate([die_c[0]-die_w/2, die_c[1]-die_w/2, H-0.01])
        linear_extrude(0.01) rrect(die_w, die_w, die_r);
      translate([die_c[0]-die_w/2+die_h, die_c[1]-die_w/2+die_h, H+die_h-0.01])
        linear_extrude(0.01) rrect(die_w-2*die_h, die_w-2*die_h, die_r-0.5);
    }
    pip_cuts(dz);
  }
}
if (die_style=="plinth") {
  color(C_PLINTH) hull() {
    translate([die_c[0]-plinth_w/2, die_c[1]-plinth_w/2, H-0.01])
      linear_extrude(0.01) rrect(plinth_w, plinth_w, die_r+1.0);
    translate([die_c[0]-plinth_w/2+0.4, die_c[1]-plinth_w/2+0.4, H+plinth_h-0.01])
      linear_extrude(0.01) rrect(plinth_w-0.8, plinth_w-0.8, die_r+0.7);
  }
  difference() {
    color(C_PLAT) hull() {
      translate([die_c[0]-die_w/2, die_c[1]-die_w/2, H+plinth_h-0.01])
        linear_extrude(0.01) rrect(die_w, die_w, die_r);
      translate([die_c[0]-die_w/2+die_h2, die_c[1]-die_w/2+die_h2, H+plinth_h+die_h2-0.01])
        linear_extrude(0.01) rrect(die_w-2*die_h2, die_w-2*die_h2, die_r-0.5);
    }
    pip_cuts(dz);
  }
}

// lit pips (flush clear guide ends, shown lit) — no-respin mapping
module pip(px,py,c) color(c)
  translate([die_c[0]+px*pip_s, die_c[1]+py*pip_s, dz-0.5]) cylinder(d=pip_d-0.4, h=0.45);
pip(-1,-1, C_LED_R);   // SW = CHRG
pip( 0, 0, C_LED_B);   // CENTER = STATUS heartbeat
pip( 1, 1, C_LED_G);   // NE = FULL

// die surround inlay (ring style only)
if (die_style=="ring")
  inlay() translate(die_c) difference() { circle(d=die_w+6.4); circle(d=die_w+5.2); }

// ---- face graphics (recessed cyan, layer-swap) -----------------------
// hairline frame around the electronics field — all variants
inlay() difference() {
  translate([bx(1), by(50.6)]) square([68, 51.2]);
  translate([bx(1)+0.5, by(50.6)+0.5]) square([67, 50.2]);
}

// ---- wordmark treatments ---------------------------------------------
if (word_style=="corner") {          // round-2 current
  inlay() translate([bx(4), 13.6]) t("KYBOS", 5.0, "left", 1.28);
  inlay() translate([bx(4),  8.6]) t("QREG-2000", 2.8, "left", 1.3);
}
if (word_style=="spine") {           // vertical spine, east edge, reads S->N
  inlay() translate([bx(62),   8]) rotate(90) t("KYBOS", 5.6, "left", 1.3);
  inlay() translate([bx(56.2), 8]) rotate(90) t("QREG-2000", 2.4, "left", 1.4);
}
if (word_style=="wall") {            // KYBOS debossed on the south wall
  inlay() translate([bx(4), 8.6]) t("QREG-2000", 2.6, "left", 1.35);
  color(C_DEBOSS) translate([bx(13.5), 0.12, 9.5]) rotate([90,0,0])
    linear_extrude(0.2) t("KYBOS", 4.6, "center", 1.3);
}
if (word_style=="plate") {           // full-width instrument nameplate strip
  inlay() translate([bx(3), 15.6]) square([62, 0.5]);            // hairline rule
  inlay() translate([bx(3), 11.4]) t("KYBOS", 5.2, "left", 1.28);
  inlay() translate([bx(35), 10.2]) t("QREG-2000", 2.8, "left", 1.35);
  inlay() translate([bx(3),  6.4]) t("DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR", 1.45, "left", 1.1);
  // Greek tagline: engraving-equivalent deboss only, never cyan (brand rule)
  color(C_DEBOSS) translate([bx(66), 52, H+0.02]) linear_extrude(0.06)
    t("ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ", 1.7, "right", 1.25);
}

// USB label debossed on the wall (all variants)
color(C_DEBOSS) translate([0.02, by(27), usb_z+3.8])
  rotate([90,0,-90]) linear_extrude(0.05)
    text("USB-C", size=1.8, font="Liberation Sans:style=Bold",
         halign="center", valign="center", spacing=1.2);

// ---- rocker + USB cavity (render dressing) ---------------------------
color(C_ROCKER) translate([bx(rock_x)-7.5, -1.0, 1.5]) cube([15, 1.6, 10.5]);
color(C_ROCKER) translate([bx(rock_x)-5.5, -3.4, 3.4]) rotate([8,0,0]) cube([11, 3.2, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, usb_z-1.6]) cube([1.0, 9, 3.2]);
