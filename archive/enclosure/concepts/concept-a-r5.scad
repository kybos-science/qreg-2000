// =====================================================================
// Kybos QREG-2000 — CONCEPT A · "SLATE" — ROUND 5: type, cyan, datums
// LOCKED baseline (rounds 2-4): A2 stack, hifi body (stacked bevels),
// frame = none (nothing enclosed), die = bare plateau, nameplate =
// lockup + descriptor + Greek deboss. Massing / CMF study.
//
// Round-5 axes:
//  lockup: the typographic system for KYBOS + QREG-2000 + descriptor.
//   "r4"     round-4 reference (Liberation Sans, the "crammed" one)
//   "solo"   ONE face: Michroma everywhere (Eurostile-lineage, brand)
//   "pair"   Michroma display + Share Tech Mono data line  << reco
//   "stack"  Orbitron display, QREG-2000 as its own spaced line below
//   "wide"   Zen Dots display + extreme-tracked QREG line (Y2K max)
//   "tech"   Audiowide display + IBM Plex Mono data line
//   "chakra" Chakra Petch SemiBold + Chakra Petch tracked (one family,
//            two voices)
//   Fonts: brand/fonts/*.ttf (all SIL OFL 1.1) — render with
//   OPENSCAD_FONT_PATH=brand/fonts
//  cyan_mode: which recesses get the Quantum Cyan swap layer.
//   "policy" lockup + descriptor + horizon cyan; Greek + pips dark
//            (brand rule: Greek = engraving only, never cyan; unlit
//            pips = sculpture, not indicators). Lid = ONE swap: dark
//            marks are debossed SHALLOWER (0.25 vs 0.6) so their floors
//            print before the swap layer — depth IS the color selector.
//   "mid"    only the lockup cyan; descriptor joins Greek in dark
//            shallow deboss. Same ONE swap.
//   "all"    every recess cyan incl. Greek, USB label and the two unlit
//            pip wells. Pip wells sit on the plateau (different floor
//            height when the lid prints face-down) -> needs a SECOND
//            swap band on the lid (3 swaps total with the tub horizon).
//            Also makes the relief pips read as dead LEDs — rendered so
//            the owner can see why the rule exists.
//  bottom_style: is the bottom beveled too?
//   "flat"   0.8 mm chamfer only (round-4 current): max bed contact
//   "sym"    mirrored stack: 45-deg bevel (0.7) + step land + 45-deg
//            chamfer — the section reads as a faceplate extrusion.
//            Prints support-free (all bottom overhangs <= 45 deg);
//            first-layer footprint shrinks 76.6x57.4 -> 72.2x53.0
//            (still plenty of bed contact); elephant-foot risk moves
//            onto the bevel edge — add 0.2 chamfer relief at slicing.
//  rock_zc: rocker cutout CENTER z. -1 = auto = centered in the
//           straight-wall band (the only fully-flat zone). The KCD11
//           snap cutout is 13.7 x 9.2 into a 1.6 wall (1-3 mm legal).
//           Band: flat 0.8..15.2 -> auto 8.0 | sym 3.16..15.2 -> 9.18.
//           USB-C is NOT free: shell center z = 11.2 comes from the
//           board stack (1.6+6.4+1.6 board top + 1.6). Datum rule:
//           free wall features center on the straight band; the USB
//           mouth keeps the board's datum and is exempt.
//  show_grid: true overlays the face alignment grid (guide lines):
//           5 mm margin ring; lockup+descriptor left-key to x=5;
//           Greek right-keys to x=W-5 and top-keys to y=D-5 line;
//           die field (board-centred square) between; step-land frame
//           sits at inset 2.2..2.9, cleared by the 5 mm margin.
//
// Shared facts unchanged — see CONCEPTS.md rounds 2-4.
// Model frame: y = 0 at SOUTH exterior face, +y north, z up.
// =====================================================================

lockup       = "pair";   // r4 | solo | pair | stack | wide | tech | chakra
cyan_mode    = "policy"; // policy | mid | all
bottom_style = "flat";   // flat | sym
rock_zc      = -1;       // rocker center z; -1 = band-centred
show_grid    = false;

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
c_usb   = (cyan_mode=="all") ? C_INLAY  : C_DEBOSS;
c_pip   = (cyan_mode=="all") ? C_INLAY  : C_PIPOFF;

// ---- envelope (hifi, locked) -----------------------------------------
W = 76.6;  D = 57.4;  H = 18.0;
r_pl = 3.0;  ch_b = 0.8;
usb_z = 11.2;                          // board-datum, not free
rock_x = 34;
band_lo = (bottom_style=="sym") ? 3.16 : ch_b;
band_hi = H - 2.8;
rz = (rock_zc < 0) ? (band_lo + band_hi)/2 : rock_zc;

MARG = 5.0;                            // face alignment margin
LX = MARG;  RX = W - MARG;

function bx(x) = 2.0 + x;
function by(y) = D - 2.4 - y;

// ---- die (locked) ----------------------------------------------------
die_c  = [bx(35), by(25)];
die_w  = 19;  die_r = 4.0;  die_h = 0.9;
pip_s  = 3.9; pip_d = 3.2;
PIPS5  = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]];
dz = H + die_h;

// ---- helpers ---------------------------------------------------------
module rrect(w,d,r) translate([r,r]) offset(r=r) square([w-2*r,d-2*r],center=false);
module ex0() linear_extrude(0.01) children();
module ring2d(inset, wdt) difference() {
  translate([inset,inset])         rrect(W-2*inset,       D-2*inset,       max(r_pl-inset,0.5));
  translate([inset+wdt,inset+wdt]) rrect(W-2*(inset+wdt), D-2*(inset+wdt), max(r_pl-inset-wdt,0.5));
}
module hgroove_cut(z0, ht, depth)
  translate([0,0,z0]) linear_extrude(ht) ring2d(-0.3, depth+0.3);

module tf(s, sz, f, ha="left", sp=1.1)
  text(s, size=sz, font=f, halign=ha, valign="center", spacing=sp);
module mark(c) color(c) translate([0,0,H+0.02]) linear_extrude(0.06) children();

// ---- hifi body -------------------------------------------------------
module body_hifi() {
  if (bottom_style=="sym") {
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
  } else {
    hull() {
      translate([0,0,ch_b])       ex0() rrect(W,D,r_pl);
      translate([ch_b,ch_b,0])    ex0() rrect(W-2*ch_b,D-2*ch_b,max(r_pl-ch_b,0.5));
    }
    translate([0,0,ch_b]) linear_extrude(band_hi-ch_b) rrect(W,D,r_pl);
  }
  hull() {                                                         // top wide 45 chamfer
    translate([0,0,band_hi])      ex0() rrect(W,D,r_pl);
    translate([2.2,2.2,H-0.61])   ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  }
  translate([2.2,2.2,H-0.61]) linear_extrude(0.26) rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  hull() {                                                         // top small bevel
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
}
color(C_INLAY) translate([0,0,0.49*H - 0.22]) linear_extrude(0.44) ring2d(0.55, 0.2);

// ---- die plateau -----------------------------------------------------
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
pip(-1,-1, C_LED_R);
pip( 0, 0, C_LED_B);
pip( 1, 1, C_LED_G);

// ---- nameplate: lockup variants (all key to the grid) ---------------
DESC = "DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR";
LSB  = "Liberation Sans:style=Bold";

if (lockup=="r4") {              // round-4 reference — the "crammed" one
  mark(C_INLAY) translate([LX, 11.4]) tf("KYBOS", 5.2, LSB, "left", 1.28);
  mark(C_INLAY) translate([37, 10.2]) tf("QREG-2000", 2.8, LSB, "left", 1.35);
  mark(c_desc)  translate([LX,  6.4]) tf(DESC, 1.45, LSB, "left", 1.1);
}
if (lockup=="solo") {            // ONE face: Michroma
  mark(C_INLAY) translate([LX, 11.6]) tf("KYBOS", 4.2, "Michroma", "left", 1.0);
  mark(C_INLAY) translate([40, 10.6]) tf("QREG-2000", 2.2, "Michroma", "left", 1.3);
  mark(c_desc)  translate([LX,  6.0]) tf(DESC, 1.3, "Michroma", "left", 1.02);
}
if (lockup=="pair") {            // Michroma + Share Tech Mono
  mark(C_INLAY) translate([LX, 11.6]) tf("KYBOS", 4.2, "Michroma", "left", 1.0);
  mark(C_INLAY) translate([40, 10.8]) tf("QREG-2000", 2.6, "Share Tech Mono", "left", 1.35);
  mark(c_desc)  translate([LX,  6.0]) tf(DESC, 1.6, "Share Tech Mono", "left", 1.12);
}
if (lockup=="stack") {           // Orbitron; QREG as its own spaced line
  mark(C_INLAY) translate([LX, 12.6]) tf("KYBOS", 5.6, "Orbitron", "left", 1.08);
  mark(C_INLAY) translate([LX,  7.8]) tf("QREG-2000", 2.2, "Share Tech Mono", "left", 1.9);
  mark(c_desc)  translate([LX,  4.4]) tf(DESC, 1.35, "Share Tech Mono", "left", 1.12);
}
if (lockup=="wide") {            // Zen Dots + extreme tracking
  mark(C_INLAY) translate([LX, 12.4]) tf("KYBOS", 4.4, "Zen Dots", "left", 1.12);
  mark(C_INLAY) translate([LX,  7.6]) tf("QREG-2000", 1.9, "Share Tech Mono", "left", 2.7);
  mark(c_desc)  translate([LX,  4.2]) tf(DESC, 1.3, "Share Tech Mono", "left", 1.1);
}
if (lockup=="tech") {            // Audiowide + IBM Plex Mono
  mark(C_INLAY) translate([LX, 11.8]) tf("KYBOS", 4.8, "Audiowide", "left", 1.06);
  mark(C_INLAY) translate([37.5, 10.7]) tf("QREG-2000", 2.6, "IBM Plex Mono", "left", 1.3);
  mark(c_desc)  translate([LX,  6.0]) tf(DESC, 1.5, "IBM Plex Mono", "left", 1.1);
}
if (lockup=="chakra") {          // Chakra Petch, two voices
  mark(C_INLAY) translate([LX, 11.8]) tf("KYBOS", 5.0, "Chakra Petch:style=SemiBold", "left", 1.1);
  mark(C_INLAY) translate([32.5, 10.6]) tf("QREG-2000", 2.6, "Chakra Petch", "left", 1.6);
  mark(c_desc)  translate([LX,  6.0]) tf(DESC, 1.5, "Chakra Petch", "left", 1.15);
}

// Greek tagline: right-keys to RX, top-keys near the 5 mm margin line
color(c_greek) translate([RX, 51.5, H+0.02]) linear_extrude(0.06)
  tf("ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ", 1.7, LSB, "right", 1.25);

// USB label
color(c_usb) translate([0.02, by(27), usb_z+3.8])
  rotate([90,0,-90]) linear_extrude(0.05)
    text("USB-C", size=1.8, font=LSB, halign="center", valign="center", spacing=1.2);

// ---- alignment grid overlay -----------------------------------------
module gl_h(y) color(C_GUIDE) translate([2.0, y-0.06, H+0.12]) linear_extrude(0.02) square([W-4.0, 0.12]);
module gl_v(x) color(C_GUIDE) translate([x-0.06, 2.0, H+0.12]) linear_extrude(0.02) square([0.12, D-4.0]);
if (show_grid) {
  gl_v(LX); gl_v(RX);                 // margin verticals: all text keys here
  gl_h(MARG); gl_h(D-MARG);           // margin horizontals
  gl_v(die_c[0]-die_w/2); gl_v(die_c[0]+die_w/2);   // die field
  gl_h(die_c[1]-die_w/2); gl_h(die_c[1]+die_w/2);
  gl_h(51.5);                         // Greek line center
  gl_h(11.8); gl_h(6.0);              // KYBOS line + descriptor line centers
}

// ---- rocker + USB cavity (render dressing) ---------------------------
color(C_ROCKER) translate([bx(rock_x)-7.5, -1.0, rz-4.6-0.65]) cube([15, 1.6, 10.5]);
color(C_ROCKER) translate([bx(rock_x)-5.5, -3.4, rz-2.7]) rotate([8,0,0]) cube([11, 3.2, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, usb_z-1.6]) cube([1.0, 9, 3.2]);
