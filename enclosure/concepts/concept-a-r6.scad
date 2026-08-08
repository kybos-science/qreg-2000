// =====================================================================
// Kybos QREG-2000 — CONCEPT A · "SLATE" — ROUND 6: THE LOCKED DESIGN
// Everything below is an owner decision, final:
//   body    = hifi stacked bevels, A2 under-board stack, 76.6x57.4x18.0
//   bottom  = SYMMETRIC bevel stack (mirrored 45 + step land)
//   die     = bare plateau 19x19x0.9, chamfered, quincunx pips (locked,
//             "delicious" — geometry untouchable)
//   framing = none ("nothing enclosed")
//   type    = KYBOS in Audiowide 4.8 left-keyed to x=5;
//             QREG-2000 in Audiowide 2.4 (exactly HALF the KYBOS cap)
//             right-keyed to x=W-5, shared baseline (one rail, two
//             masses, ~11.7 mm of air between them);
//             descriptor in Michroma 1.05 JUSTIFIED x=5 -> x=W-5:
//             spacing 1.1499 solved so the ink fills 66.60 mm exactly
//             (widths measured from OpenSCAD SVG exports; width is
//             linear in spacing: W(s)=A+B*s, solved for 66.6);
//             Greek in Jura 1.7, spacing 1.25, right-keyed to x=W-5,
//             cap line touching y=D-5.
//   cyan    = "policy": depth selects color. 0.6 mm deboss floors print
//             Quantum Cyan (lockup + descriptor + horizon), 0.25 mm
//             floors print before the swap and stay dark (Greek, pips).
//             Lid = 1 swap, tub = 1 swap.
//   rocker  = KCD11 centred on the straight-wall band: z = 9.18
//   USB-C   = mouth at board-stack z = 11.2 (exempt from the band rule)
//             and NO text label — no port labels anywhere (policy).
// Fonts: OPENSCAD_FONT_PATH=brand/fonts
// Model frame: y = 0 at SOUTH exterior face, +y north, z up.
// =====================================================================

cyan_mode = "policy";  // policy | mid | all  (page/mockup shows the trade)
show_grid = false;
step_cyan = false;     // OPEN (round 6 follow-up): top step reveal in cyan?
                       // The 0.26 mm reveal between the wide 45 chamfer and
                       // the small top bevel (z = H-0.61..H-0.35). With the
                       // lid-tub parting line AT the step (the 1-swap
                       // architecture), coloring it costs ZERO extra swaps:
                       // the single lid swap just moves 0.25 mm earlier
                       // (deep-deboss floors stay cyan; side effect: the top
                       // 0.25 mm of the deep deboss groove walls also print
                       // cyan). Recommendation: false — the horizon groove
                       // is the one sanctioned line; the step reads best as
                       // a shadow gap. Rendered both ways for the owner.

$fn = 64;

// ---- palette ---------------------------------------------------------
C_BODY   = [0.13,0.13,0.14];
C_PLAT   = [0.20,0.20,0.22];
C_INLAY  = [0.31,0.76,0.88];   // Quantum Cyan #4FC3E0
C_DARK   = [0.05,0.05,0.06];
C_PIPOFF = [0.09,0.09,0.10];
C_DEBOSS = [0.30,0.30,0.32];
C_GUIDE  = [1.0,0.45,0.30];    // grid overlay only (not a product color)
C_LED_R  = [1.0,0.25,0.2];
C_LED_G  = [0.3,0.95,0.45];
C_LED_B  = [0.35,0.7,1.0];
C_ROCKER = [0.08,0.08,0.09];

c_desc  = (cyan_mode=="mid") ? C_DEBOSS : C_INLAY;
c_greek = (cyan_mode=="all") ? C_INLAY  : C_DEBOSS;
c_pip   = (cyan_mode=="all") ? C_INLAY  : C_PIPOFF;

// ---- envelope (hifi + sym bottom, locked) ----------------------------
W = 76.6;  D = 57.4;  H = 18.0;
r_pl = 3.0;
usb_z = 11.2;                          // board-datum, exempt from band rule
rock_x = 34;
band_lo = 3.16;  band_hi = H - 2.8;    // straight-wall band (sym bottom)
rz = (band_lo + band_hi)/2;            // rocker centre z = 9.18 (locked)

MARG = 5.0;                            // face alignment margin
LX = MARG;  RX = W - MARG;

function bx(x) = 2.0 + x;
function by(y) = D - 2.4 - y;

// ---- die (locked — do not touch) -------------------------------------
die_c  = [bx(35), by(25)];
die_w  = 19;  die_r = 4.0;  die_h = 0.9;
pip_s  = 3.9; pip_d = 3.2;
PIPS5  = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]];  // quincunx: +-3.9 corners + centre
dz = H + die_h;

// ---- lockup metrics (solved, see header) -----------------------------
BASE_LK   = 10.0;    // KYBOS + QREG-2000 shared baseline
BASE_DESC = 5.0;     // descriptor baseline ON the y=5 margin line
BASE_GRK  = 50.81;   // Greek baseline: cap top (1.588) touches y = D-5
KY_S = 4.8;   KY_SP = 1.06;   KY_X = LX - 0.498;      // ink 5.00 -> 32.01
QR_S = 2.4;   QR_SP = 1.20;   QR_X = 43.557;          // ink 43.73 -> 71.60
DE_S = 1.05;  DE_SP = 1.1499; DE_X = LX - 0.140;      // ink 5.00 -> 71.60
GR_S = 1.7;   GR_SP = 1.25;   GR_X = 47.040;          // ink -> 71.60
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

module tb(s, sz, f, sp)               // baseline-anchored text
  text(s, size=sz, font=f, halign="left", valign="baseline", spacing=sp);
module mark(c) color(c) translate([0,0,H+0.02]) linear_extrude(0.06) children();

// ---- hifi body, symmetric bevels (locked) ----------------------------
module body_hifi() {
  translate([2.9,2.9,0])      linear_extrude(0.01) rrect(W-5.8,D-5.8,max(r_pl-2.9,0.5));
  hull() {                                                       // bottom small bevel (45)
    translate([2.9,2.9,0])    ex0() rrect(W-5.8,D-5.8,max(r_pl-2.9,0.5));
    translate([2.2,2.2,0.7])  ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  }
  translate([2.2,2.2,0.7]) linear_extrude(0.26) rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6)); // land
  hull() {                                                       // bottom 45 chamfer
    translate([2.2,2.2,0.96]) ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
    translate([0,0,3.16])     ex0() rrect(W,D,r_pl);
  }
  translate([0,0,3.16]) linear_extrude(band_hi-3.16) rrect(W,D,r_pl);
  hull() {                                                       // top wide 45 chamfer
    translate([0,0,band_hi])      ex0() rrect(W,D,r_pl);
    translate([2.2,2.2,H-0.61])   ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  }
  translate([2.2,2.2,H-0.61]) linear_extrude(0.26) rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  hull() {                                                       // top small bevel
    translate([2.2,2.2,H-0.35])   ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
    translate([2.9,2.9,H-0.01])   ex0() rrect(W-5.8,D-5.8,max(r_pl-2.9,0.5));
  }
}

// ---- assembly --------------------------------------------------------
difference() {
  color(C_BODY) body_hifi();
  color(C_DARK) translate([-0.1, by(27)-5, usb_z-2.1]) cube([5.5, 10, 4.2]);   // USB mouth (no label)
  color(C_DARK) translate([bx(rock_x)-6.85, -0.4, rz-4.6]) cube([13.7, 3.2, 9.2]);
  color(C_DARK) translate([W/2-16, D/2-10, -0.1]) cube([32, 20, 0.5]);          // Birth Byte recess
  color(C_DARK) hgroove_cut(0.49*H - 0.5, 1.0, 0.7);
}
color(C_INLAY) translate([0,0,0.49*H - 0.22]) linear_extrude(0.44) ring2d(0.55, 0.2);
if (step_cyan)                          // A/B dressing: the step reveal, cyan
  color(C_INLAY) translate([0,0,H-0.61]) linear_extrude(0.26) ring2d(2.14, 0.12);

// ---- die plateau (locked geometry) -----------------------------------
difference() {
  color(C_PLAT) hull() {
    translate([die_c[0]-die_w/2, die_c[1]-die_w/2, H-0.01])
      ex0() rrect(die_w, die_w, die_r);
    translate([die_c[0]-die_w/2+die_h, die_c[1]-die_w/2+die_h, H+die_h-0.01])
      ex0() rrect(die_w-2*die_h, die_w-2*die_h, die_r-0.5);
  }
  color(c_pip) for (p=PIPS5)
    translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s, dz-0.55]) cylinder(d=pip_d, h=1);
}
module pip(px,py,c) color(c)
  translate([die_c[0]+px*pip_s, die_c[1]+py*pip_s, dz-0.5]) cylinder(d=pip_d-0.4, h=0.45);
pip(-1,-1, C_LED_R);   // SW = CHRG
pip( 0, 0, C_LED_B);   // C  = STATUS
pip( 1, 1, C_LED_G);   // NE = FULL

// ---- nameplate: THE lockup (locked) ----------------------------------
mark(C_INLAY) translate([KY_X, BASE_LK])   tb("KYBOS",     KY_S, "Audiowide", KY_SP);
mark(C_INLAY) translate([QR_X, BASE_LK])   tb("QREG-2000", QR_S, "Audiowide", QR_SP);
mark(c_desc)  translate([DE_X, BASE_DESC]) tb(DESC,        DE_S, "Michroma",  DE_SP);
mark(c_greek) translate([GR_X, BASE_GRK])  tb(GREEK,       GR_S, "Jura",      GR_SP);
// NOTE: no USB label, no port labels of any kind — product policy.

// ---- alignment grid overlay -----------------------------------------
module gl_h(y) color(C_GUIDE) translate([2.0, y-0.06, H+0.12]) linear_extrude(0.02) square([W-4.0, 0.12]);
module gl_v(x) color(C_GUIDE) translate([x-0.06, 2.0, H+0.12]) linear_extrude(0.02) square([0.12, D-4.0]);
if (show_grid) {
  gl_v(LX); gl_v(RX);                 // margin verticals: all text keys here
  gl_h(MARG); gl_h(D-MARG);           // margin horizontals
  gl_v(die_c[0]-die_w/2); gl_v(die_c[0]+die_w/2);   // die field
  gl_h(die_c[1]-die_w/2); gl_h(die_c[1]+die_w/2);
  gl_h(BASE_LK); gl_h(BASE_DESC);     // lockup + descriptor baselines
  gl_h(BASE_GRK);                     // Greek baseline
}

// ---- rocker + USB cavity (render dressing) ---------------------------
color(C_ROCKER) translate([bx(rock_x)-7.5, -1.0, rz-4.6-0.65]) cube([15, 1.6, 10.5]);
color(C_ROCKER) translate([bx(rock_x)-5.5, -3.4, rz-2.7]) rotate([8,0,0]) cube([11, 3.2, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, usb_z-1.6]) cube([1.0, 9, 3.2]);
