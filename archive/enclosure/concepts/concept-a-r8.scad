// =====================================================================
// Kybos QREG-2000 — CONCEPT A · "SLATE" — ROUND 8: FACE BUTTON
// Owner override after the r7 renders: "the button on the top is saying
// PRESS ME and it's a no-brainer affordance." The collapse button moves
// to the TOP FACE. NW quadrant stays function-vetoed (analog sanctuary);
// hardware delivered a calibrated map. Two legal candidates, both
// composed on the grid, both renderable here.
//
// CALIBRATED FRAME (hardware sign-off): board x = model x − 3.3;
// board y = 55 − model y. In model frame:
//   sanctuary (hard veto)  x  5.3–36.3, y 32.4–53.0   (deboss text OK)
//   shield foil            x  4.8–48.8, y 25.5–53.5   (no plunger through)
//   antenna radiator       x 71.4–76.9, y 23.1–36.8   (metal ≥ 8 mm radial)
//   verified-empty board   x 66.3–73.3, y  5.0–13.0   (7×8 → 6 mm tact only)
//   LED bank (5 firmware)  x 30.3–45.3, y 21.0–24.0   (guides fan north)
//
// variant = "A"  SE front-right — OWNER-REVISED (final): the r6 calm
//   returns. Cap kisses the margin corner (x=W−5, y=5); switch at
//   board (63.3,45) in the VERIFIED zone. The quincunx-corners reflow
//   is DEAD (owner-overruled): Greek back NE (r6 keys, x=W−5,
//   cap top on y=D−5), NW EMPTY, and the whole blue band scales
//   UNIFORMLY (owner-final: "all blue letters … proportionally
//   smaller") by k = 52.6/66.6 = 0.78979 into the field x = 5 → 57.6
//   (button west flank − 4 gutter). The r6 composition — half-cap
//   ratio, same relative air, same relationships — simply shrinks.
//   Spans re-derived by measurement, not blind multiply (they agree to
//   < 10 µm: glyph metrics are linear in size):
//     KYBOS      Audiowide 3.791 / sp 1.06, X = 4.6067,
//                ink 5.00 → 26.33 (measured width 21.328, LSB 0.393)
//     QREG-2000  Audiowide 1.8955 / sp 1.20 (cap 1.868 = ½ KYBOS cap
//                RESTORED), right-keyed x = 57.6: X = 35.452,
//                ink 35.59 → 57.60 (width 22.012, LSB 0.136);
//                air after KYBOS 9.26 mm = r6's 11.73 × k
//     descriptor Michroma 0.8293 / sp 1.1499 (r6 spacing carries —
//                uniform scale re-justifies automatically): X = 4.890,
//                ink 5.00 → 57.595 (measured 52.5948 vs 52.60 target)
//   Shared baseline y = 10 stays; QREG-2000 sits on the cap's west
//   flank. HONEST FLAG: descriptor strokes ≈ 0.08–0.12 mm at 0.8293 —
//   BELOW 0.4 mm-nozzle printability even with the r6 mitigations
//   (offset-widening fills Michroma's counters before strokes reach
//   0.25). Trade for the owner at case.scad time: (a) accept a
//   dark-tier/near-invisible descriptor, (b) descriptor rides larger
//   than proportional at 1.0 / sp 0.950 (solved, same method) — the
//   minimum that survives a 0.4 nozzle with +0.12 offset and 0.12
//   layers, or (c) scale the band a touch less. Renders carry the
//   owner's proportional version; the flag rides in CONCEPTS.md.
// variant = "B"  NE + Greek swap (owner's sketch) — rendered honestly,
//   NOT recommended after hardware's ruling: the H3 clamp-boss pillar
//   (axis model (61.35, 52.45)) collides with any cap Ø ≥ ~8 near the
//   NE grid corner; board-side a B3F is flat-out blocked (H3 + antenna)
//   and even a 6×6 SMD threads three constraints at 0.1–0.4 mm margins.
//   The module-move rescue was rejected outright (zero residual margin,
//   full east-half reroute, antenna off Espressif's optimal midpoint,
//   kills candidate A + the wall fallback). Shown here at the capped
//   Ø8, kissing both margin keys — the no-margin variant.
// Cap language (both): convex dome, body-black, blank — concave pips
// display, the convex dome asks. Bore chamfer ring echoes the bevels.
//
// Interaction deltas (owner-locked): NO hold gate — press = instant
// roll (rocker handles bag safety). 3 s long-press = BLE pairing.
// Fonts: OPENSCAD_FONT_PATH=brand/fonts
// =====================================================================

variant     = "B";     // "A" | "B"
led_state   = "idle";  // off|idle|stream|roll|yes|no|charging|lowbatt
show_grid   = false;
show_finger = false;

$fn = 64;

// ---- palette ---------------------------------------------------------
C_BODY   = [0.13,0.13,0.14];
C_PLAT   = [0.20,0.20,0.22];
C_INLAY  = [0.31,0.76,0.88];
C_DARK   = [0.05,0.05,0.06];
C_DEBOSS = [0.30,0.30,0.32];
C_GUIDE  = [1.0,0.45,0.30];
C_ROCKER = [0.08,0.08,0.09];
C_CAP    = [0.10,0.10,0.11];
C_GLASS  = [0.06,0.06,0.08];
C_FINGER = [0.85,0.70,0.60,0.40];
C_LED_R  = [1.0,0.22,0.18];
C_LED_G  = [0.05,0.85,0.45];   // true emerald (locked)
C_LED_B  = [0.35,0.65,1.0];
C_LED_W  = [0.95,0.96,1.0];    // NW power + SE link (locked)

// ---- envelope (locked) -----------------------------------------------
W = 76.6;  D = 57.4;  H = 18.0;
r_pl = 3.0;
usb_z = 11.2;  rock_x = 34;
band_lo = 3.16;  band_hi = H - 2.8;  rz = (band_lo + band_hi)/2;
MARG = 5.0;  LX = MARG;  RX = W - MARG;
function bx(x) = 2.0 + x;
function by(y) = D - 2.4 - y;

// ---- face button geometry --------------------------------------------
// A: Ø10 cap kissing (x=W−5, y=5): centre (66.6, 10). Switch 6×6 at
//    board (63.3, 45) directly under the cap — verified-empty zone.
// B: Ø9 cap kissing (x=W−5, y=D−5): centre (67.1, 47.9). Switch centre
//    0.5 mm south (model (67.1, 48.9)) → env radial 8.6 mm to radiator.
cap_d  = (variant=="A") ? 10.0 : 8.0;   // B capped at Ø8 by the H3 pillar
cap_c  = (variant=="A") ? [RX-5.0, MARG+5.0] : [RX-4.0, D-MARG-4.0];
cap_proud = 1.2;

// ---- die (locked — do not touch) -------------------------------------
die_c  = [bx(35), by(25)];
die_w  = 19;  die_r = 4.0;  die_h = 0.9;
pip_s  = 3.9; pip_d = 3.2;
PIPS5  = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]];
dz = H + die_h;

// ---- lockup metrics --------------------------------------------------
BASE_LK = 10.0;  BASE_GRK = 50.81;
BAND_R  = 57.6;                // compressed band right edge (button flank − 4)
BANDK   = 52.6/66.6;           // uniform band scale, 0.78979 (owner-final)
// A = r6 band scaled by BANDK into 5→57.6; B (record) = r6 full-width
KY_S  = (variant=="A") ? 3.791  : 4.8;
KY_SP = 1.06;
KY_X  = (variant=="A") ? 4.6067 : (LX - 0.498);
QR_S  = (variant=="A") ? 1.8955 : 2.4;    // cap 1.868 = ½ KYBOS (restored)
QR_SP = 1.20;
QR_X  = (variant=="A") ? 35.452 : 43.557; // right-key BAND_R (measured)
BASE_QR = BASE_LK;             // one rail, both variants
// Greek: dark tier, NOT part of the band scale — r6 NE keys (A), NW (B)
GR_S = 1.7;   GR_SP = 1.25;
GR_X = (variant=="A") ? 47.040 : (LX - 0.06);
// descriptor: A = 0.8293 at the r6 spacing (uniform scale re-justifies
// to 5→57.6 automatically, measured 52.5948); B = r6 full-justify
DE_S    = (variant=="A") ? 0.8293 : 1.05;
DE_SP   = 1.1499;
DE_X    = (variant=="A") ? 4.890 : (LX - 0.1395);
BASE_DESC = 5.0;
DESC = "DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR";
GREEK = "ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ";

// ---- helpers ---------------------------------------------------------
module rrect(w,d,r) translate([r,r]) offset(r=r) square([w-2*r,d-2*r],center=false);
module ex0() linear_extrude(0.01) children();
module ring2d(inset, wdt) difference() {
  translate([inset,inset])         rrect(W-2*inset,       D-2*inset,       max(r_pl-inset,0.5));
  translate([inset+wdt,inset+wdt]) rrect(W-2*(inset+wdt), D-2*(inset+wdt), max(r_pl-inset-wdt,0.5));
}
module hgroove_cut(z0, ht, depth)
  translate([0,0,z0]) linear_extrude(ht) ring2d(-0.3, depth+0.3);
module tb(s, sz, f, sp) text(s, size=sz, font=f, halign="left", valign="baseline", spacing=sp);
module mark(c) color(c) translate([0,0,H+0.02]) linear_extrude(0.06) children();

// ---- face button ------------------------------------------------------
// A (locked): beveled-SQUARE plateau cap — the die's kin. 10×10 r2.1,
//   45° bevel, 0.9 proud (exactly the die plateau's relief), blank face
//   with a Ø6 concave dish: the little die shows "1", the big die
//   answers. Chamfered square counterbore mouth echoes the bevel stack.
// B (record only): convex dome Ø8 (H3-capped).
module capsq(s, r) translate([-s/2, -s/2]) rrect(s, s, r);
module face_btn_cut() translate([cap_c[0], cap_c[1], 0]) {
  if (variant=="A") {
    hull() {   // chamfered mouth
      translate([0,0,H+0.01]) linear_extrude(0.01) capsq(12.4, 2.6);
      translate([0,0,H-0.9])  linear_extrude(0.01) capsq(10.8, 2.3);
    }
    translate([0,0,H-2.0]) linear_extrude(2.1) capsq(10.8, 2.3);
  } else {
    translate([0,0,H-0.85]) cylinder(d1=cap_d+0.8, d2=cap_d+2.4, h=0.9);
    translate([0,0,H-2.0])  cylinder(d=cap_d+0.8, h=2.1);
  }
}
module face_btn() color(C_CAP) translate([cap_c[0], cap_c[1], 0]) render() {
  if (variant=="A") {
    difference() {
      union() {
        hull() {   // the small plateau: 10.0 -> 8.2 face, 45°, 0.9 proud
          translate([0,0,H-0.01]) linear_extrude(0.01) capsq(10.0, 2.1);
          translate([0,0,H+0.89]) linear_extrude(0.01) capsq(8.2, 1.6);
        }
        translate([0,0,H-1.2]) linear_extrude(1.3) capsq(10.0, 2.1);  // skirt in bore
      }
      translate([0,0,H+0.9+12.51]) sphere(r=12.85);   // Ø6 dish, ~0.35 deep
    }
  } else {
    cr = (pow(cap_d/2,2) + pow(cap_proud,2)) / (2*cap_proud);
    intersection() {
      translate([0,0,H+cap_proud-cr]) sphere(r=cr);
      translate([0,0,H-0.5]) cylinder(d=cap_d, h=cap_proud+0.6);
    }
    translate([0,0,H-0.5]) cylinder(d=cap_d, h=0.5);
  }
}
// ghost finger (user's-eye render): two translucent segments from SE
module finger() color(C_FINGER) translate([cap_c[0], cap_c[1], H+1.3]) {
  rotate([0,44,-22]) translate([0,0,3]) hull() { sphere(r=4.6); translate([0,0,13]) sphere(r=5.4); }
  rotate([0,64,-22]) translate([0,0,14]) hull() { sphere(r=5.4); translate([0,0,20]) sphere(r=6.4); }
}

// ---- hifi body (locked) ----------------------------------------------
module body_hifi() {
  translate([2.9,2.9,0])      linear_extrude(0.01) rrect(W-5.8,D-5.8,max(r_pl-2.9,0.5));
  hull() {
    translate([2.9,2.9,0])    ex0() rrect(W-5.8,D-5.8,max(r_pl-2.9,0.5));
    translate([2.2,2.2,0.7])  ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  }
  translate([2.2,2.2,0.7]) linear_extrude(0.26) rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  hull() {
    translate([2.2,2.2,0.96]) ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
    translate([0,0,3.16])     ex0() rrect(W,D,r_pl);
  }
  translate([0,0,3.16]) linear_extrude(band_hi-3.16) rrect(W,D,r_pl);
  hull() {
    translate([0,0,band_hi])      ex0() rrect(W,D,r_pl);
    translate([2.2,2.2,H-0.61])   ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  }
  translate([2.2,2.2,H-0.61]) linear_extrude(0.26) rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  hull() {
    translate([2.2,2.2,H-0.35])   ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
    translate([2.9,2.9,H-0.01])   ex0() rrect(W-5.8,D-5.8,max(r_pl-2.9,0.5));
  }
}

// ---- assembly --------------------------------------------------------
difference() {
  color(C_BODY) body_hifi();
  color(C_DARK) translate([-0.1, by(27)-5, usb_z-2.1]) cube([5.5, 10, 4.2]);
  color(C_DARK) translate([bx(rock_x)-6.85, -0.4, rz-4.6]) cube([13.7, 3.2, 9.2]);
  color(C_DARK) translate([W/2-16, D/2-10, -0.1]) cube([32, 20, 0.5]);
  color(C_DARK) hgroove_cut(0.49*H - 0.5, 1.0, 0.7);
  color(C_DARK) face_btn_cut();
}
color(C_INLAY) translate([0,0,0.49*H - 0.22]) linear_extrude(0.44) ring2d(0.55, 0.2);
face_btn();
if (show_finger) finger();

// ---- die plateau (locked geometry) + glassy pips ---------------------
difference() {
  color(C_PLAT) hull() {
    translate([die_c[0]-die_w/2, die_c[1]-die_w/2, H-0.01])
      ex0() rrect(die_w, die_w, die_r);
    translate([die_c[0]-die_w/2+die_h, die_c[1]-die_w/2+die_h, H+die_h-0.01])
      ex0() rrect(die_w-2*die_h, die_w-2*die_h, die_r-0.5);
  }
  color(C_GLASS) for (p=PIPS5)
    translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s, dz-0.55]) cylinder(d=pip_d, h=1);
}
module pipfill(px,py,c) color(c)
  translate([die_c[0]+px*pip_s, die_c[1]+py*pip_s, dz-0.5]) cylinder(d=pip_d-0.4, h=0.45);
module pips_state(s) {
  if (s=="idle") {
    pipfill(0,0, C_LED_B*0.55);
    pipfill(-1,-1,C_GLASS); pipfill(1,1,C_GLASS); pipfill(-1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else if (s=="stream") {
    pipfill(0,0, C_LED_B);  pipfill(1,-1, C_LED_W);
    pipfill(-1,-1,C_GLASS); pipfill(1,1,C_GLASS); pipfill(-1,1,C_GLASS);
  } else if (s=="roll") {
    pipfill(-1,-1, C_LED_R); pipfill(1,1, C_LED_G*0.45); pipfill(0,0, C_LED_B*0.18);
    pipfill(-1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else if (s=="yes") {
    pipfill(1,1, C_LED_G);  pipfill(0,0, C_LED_B*0.18);
    pipfill(-1,-1,C_GLASS); pipfill(-1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else if (s=="no") {
    pipfill(-1,-1, C_LED_R); pipfill(0,0, C_LED_B*0.18);
    pipfill(1,1,C_GLASS); pipfill(-1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else if (s=="charging") {
    pipfill(-1,1, C_LED_W); pipfill(0,0, C_LED_B*0.55);
    pipfill(-1,-1,C_GLASS); pipfill(1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else if (s=="lowbatt") {
    pipfill(-1,1, C_LED_W*0.7); pipfill(0,0, C_LED_B*0.35);
    pipfill(-1,-1,C_GLASS); pipfill(1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else {
    for (p=PIPS5) pipfill(p[0],p[1], C_GLASS);
  }
}
pips_state(led_state);

// ---- nameplate (per variant) -----------------------------------------
mark(C_INLAY)  translate([KY_X, BASE_LK])   tb("KYBOS",     KY_S, "Audiowide", KY_SP);
mark(C_INLAY)  translate([QR_X, BASE_QR])   tb("QREG-2000", QR_S, "Audiowide", QR_SP);
mark(C_INLAY)  translate([DE_X, BASE_DESC]) tb(DESC,        DE_S, "Michroma",  DE_SP);
mark(C_DEBOSS) translate([GR_X, BASE_GRK])  tb(GREEK,       GR_S, "Jura",      GR_SP);

// ---- alignment grid overlay ------------------------------------------
module gl_h(y) color(C_GUIDE) translate([2.0, y-0.06, H+0.12]) linear_extrude(0.02) square([W-4.0, 0.12]);
module gl_v(x) color(C_GUIDE) translate([x-0.06, 2.0, H+0.12]) linear_extrude(0.02) square([0.12, D-4.0]);
if (show_grid) {
  gl_v(LX); gl_v(RX);  gl_h(MARG); gl_h(D-MARG);
  gl_v(die_c[0]-die_w/2); gl_v(die_c[0]+die_w/2);
  gl_h(die_c[1]-die_w/2); gl_h(die_c[1]+die_w/2);
  gl_h(BASE_LK); gl_h(BASE_DESC); gl_h(BASE_GRK);
  if (variant=="A") gl_v(BAND_R);   // compressed band right edge
  // button key cross
  gl_v(cap_c[0]); gl_h(cap_c[1]);
}

// ---- rocker + USB dressing -------------------------------------------
color(C_ROCKER) translate([bx(rock_x)-7.5, -1.0, rz-4.6-0.65]) cube([15, 1.6, 10.5]);
color(C_ROCKER) translate([bx(rock_x)-5.5, -3.4, rz-2.7]) rotate([8,0,0]) cube([11, 3.2, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, usb_z-1.6]) cube([1.0, 9, 3.2]);
