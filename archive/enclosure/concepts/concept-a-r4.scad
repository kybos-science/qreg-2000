// =====================================================================
// Kybos QREG-2000 — CONCEPT A · "SLATE" — ROUND 4: form language
// Baseline locked by rounds 2–3: variant A2 (under-board battery),
// die = plateau (no ring), wordmark = PLATE (rule + KYBOS + QREG-2000 +
// canonical descriptor + Greek deboss). Massing / CMF study, NOT
// print-ready engineering. Preview renders (colors).
//
// Round-4 brief:
//  (1) plate framing: the owner loves the plate but doubts "the outer
//      outline" — iterate only the FRAMING; lockup/descriptor/Greek
//      stay constant.
//  (2) body form language: "Y2K + Apple" — pillowed surfaces, big
//      radii, compound bevels, lozenge plans, bezel splits — exploiting
//      what FDM gives for free. All support-free in the established
//      orientations (lid face-down, tub flat), A2 internals legal.
//
// PARAMS ----------------------------------------------------------------
//  body_style:
//   "slab"    round-2/3 reference: flat tile, 0.8/1.0 chamfers, r3 plan
//   "pillow"  Apple-2000 soap: r12 plan, barreled walls (max girth at
//             45% height), crowned shoulder (6 mm wide, 1.6 rise) into a
//             flat 64.6 x 45.4 graphics field; underside pillowed with a
//             flat landing pad (footprint inset 1.6). Same 18.0 height.
//   "hifi"    stacked bevels: straight wall, wide 45-deg chamfer into a
//             step land into a small top bevel — Y2K hi-fi faceplate.
//   "capsule" lozenge plan, r15 fully-radiused ends. COSTS +5.4 mm
//             length (W=82) so the board corners stay inside the shell
//             (checked: corner sits 0.65 mm inside the r15 boundary).
//   "bezel"   two-tone split: tub wraps UP around the lid — a 2.6 mm
//             proud graphite rim (filament swap at the tub parting
//             line), lid field nested inside. External height 19.2
//             (+1.2). The round-3 horizon groove idea, evolved.
//  frame_style (plate framing; lockup constant):
//   "none"    bare typographic stack — no rule, no outline
//   "rule"    top hairline rule only (classic instrument)
//   "band"    rule above AND below the nameplate strip
//   "bleed"   rule runs edge-to-edge, dying into the case sides
//   "box"     round-3 current: full field frame + rule
//   "ticks"   corner registration ticks + rule
//
// Derived: horizon wall groove (round-3) kept on straight-walled bodies
// (slab/hifi/capsule); dropped on pillow (barrel) and bezel (the rim IS
// the horizon statement).
//
// Shared facts unchanged (see CONCEPTS.md): board 70x50x1.6 top-only;
// USB-C west wall (board y~27); KCD11 rocker 13.7x9.2 south wall;
// antenna east edge plastic-only; copper shield on lid inner face +
// foam to TP8/TP9; M2 stack (3,3)(3,47)(58,2.5)(45,47) from below;
// RST/BOOT under lid; no windows. Die LED mapping: SW=CHRG red,
// CENTER=STATUS blue, NE=FULL green; NW/SE concave relief.
//
// Model frame: y = 0 at SOUTH exterior face, +y north, z up.
// Board top-left (board 0,0) sits at model ((W-76.6)/2 + 2, D-2.4).
// =====================================================================

body_style  = "slab";   // slab | pillow | hifi | capsule | bezel
frame_style = "rule";   // none | rule | band | bleed | box | ticks

$fn = 64;

// ---- palette ---------------------------------------------------------
C_BODY   = [0.13,0.13,0.14];
C_PLAT   = [0.20,0.20,0.22];
C_RIM    = [0.21,0.21,0.24];   // bezel rim: graphite second tone
C_INLAY  = [0.31,0.76,0.88];   // Quantum Cyan #4FC3E0
C_DARK   = [0.05,0.05,0.06];
C_PIPOFF = [0.09,0.09,0.10];
C_DEBOSS = [0.30,0.30,0.32];
C_LED_R  = [1.0,0.25,0.2];
C_LED_G  = [0.3,0.95,0.45];
C_LED_B  = [0.35,0.7,1.0];
C_ROCKER = [0.08,0.08,0.09];

// ---- envelope --------------------------------------------------------
W = (body_style=="capsule") ? 82 : 76.6;
D = 57.4;
H = 18.0;                                  // bezel adds a +1.2 rim above
r_pl = (body_style=="capsule") ? 15 : (body_style=="pillow") ? 12 : 3.0;
ch_t = 1.0;  ch_b = 0.8;
usb_z  = 11.2;
rock_x = 34;
horizon = (body_style=="slab" || body_style=="hifi" || body_style=="capsule");

function bx(x) = (W-76.6)/2 + 2 + x;
function by(y) = D - 2.4 - y;

// ---- die (locked: plateau, no surround) ------------------------------
die_c  = [bx(35), by(25)];
die_w  = 19;  die_r = 4.0;  die_h = 0.9;
pip_s  = 3.9; pip_d = 3.2;
PIPS5  = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]];
dz = H + die_h;

// Greek tagline drops below the pillow shoulder / capsule corner arcs
greek_y = (body_style=="pillow" || body_style=="capsule") ? 48.5 : 52;

// ---- helpers ---------------------------------------------------------
module rrect(w,d,r) translate([r,r]) offset(r=r) square([w-2*r,d-2*r],center=false);
module ex0() linear_extrude(0.01) children();

module ring2d(inset, wdt) difference() {
  translate([inset,inset])         rrect(W-2*inset,       D-2*inset,       max(r_pl-inset,0.5));
  translate([inset+wdt,inset+wdt]) rrect(W-2*(inset+wdt), D-2*(inset+wdt), max(r_pl-inset-wdt,0.5));
}
module hgroove_cut(z0, ht, depth)
  translate([0,0,z0]) linear_extrude(ht) ring2d(-0.3, depth+0.3);

module t(s, sz, ha="left", sp=1.15)
  text(s, size=sz, font="Liberation Sans:style=Bold",
       halign=ha, valign="center", spacing=sp);
module inlay() color(C_INLAY) translate([0,0,H+0.02]) linear_extrude(0.06) children();

// ---- body forms ------------------------------------------------------
module body_slab() {           // rounds 2-3 reference
  hull() {
    translate([0,0,ch_b])         ex0() rrect(W,D,r_pl);
    translate([ch_b,ch_b,0])      ex0() rrect(W-2*ch_b,D-2*ch_b,max(r_pl-ch_b,0.5));
  }
  translate([0,0,ch_b]) linear_extrude(H-ch_b-ch_t) rrect(W,D,r_pl);
  hull() {
    translate([0,0,H-ch_t])       ex0() rrect(W,D,r_pl);
    translate([ch_t,ch_t,H-0.01]) ex0() rrect(W-2*ch_t,D-2*ch_t,max(r_pl-ch_t,0.5));
  }
}
module body_pillow() {         // barrel walls + crowned shoulder + landing pad
  hull() {
    translate([1.6,1.6,0])        ex0() rrect(W-3.2,D-3.2,r_pl-1.6);   // flat landing pad
    translate([0,0,H*0.45])       ex0() rrect(W,D,r_pl);               // max girth
  }
  hull() {
    translate([0,0,H*0.45])       ex0() rrect(W,D,r_pl);
    translate([6,6,H-0.01])       ex0() rrect(W-12,D-12,max(r_pl-6,3)); // flat graphics field
  }
}
module body_hifi() {           // straight wall -> wide 45 chamfer -> step -> small bevel
  hull() {
    translate([0,0,ch_b])         ex0() rrect(W,D,r_pl);
    translate([ch_b,ch_b,0])      ex0() rrect(W-2*ch_b,D-2*ch_b,max(r_pl-ch_b,0.5));
  }
  translate([0,0,ch_b]) linear_extrude(H-2.8-ch_b) rrect(W,D,r_pl);
  hull() {
    translate([0,0,H-2.8])        ex0() rrect(W,D,r_pl);
    translate([2.2,2.2,H-0.61])   ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  }
  translate([2.2,2.2,H-0.61]) linear_extrude(0.26) rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
  hull() {
    translate([2.2,2.2,H-0.35])   ex0() rrect(W-4.4,D-4.4,max(r_pl-2.2,0.6));
    translate([2.9,2.9,H-0.01])   ex0() rrect(W-5.8,D-5.8,max(r_pl-2.9,0.5));
  }
}
module body_bezel() {          // slab + proud graphite rim wrapping the lid
  body_slab();
}
module body() {
  if (body_style=="pillow")      body_pillow();
  else if (body_style=="hifi")   body_hifi();
  else                           body_slab();   // slab, capsule (r15 plan), bezel
}

// ---- assembly --------------------------------------------------------
difference() {
  color(C_BODY) body();
  // USB-C, west wall (cut deep so barrel walls still open)
  color(C_DARK) translate([-0.1, by(27)-5, usb_z-2.1]) cube([5.5, 10, 4.2]);
  // rocker aperture, south wall
  color(C_DARK) translate([bx(rock_x)-6.85, -0.4, 2.0]) cube([13.7, 3.2, 9.2]);
  // Birth Byte plate locating recess, underside
  color(C_DARK) translate([W/2-16, D/2-10, -0.1]) cube([32, 20, 0.5]);
  if (horizon) color(C_DARK) hgroove_cut(0.49*H - 0.5, 1.0, 0.7);
}
if (horizon)
  color(C_INLAY) translate([0,0,0.49*H - 0.22]) linear_extrude(0.44) ring2d(0.55, 0.2);

// bezel rim: tub wraps up around the lid, second tone via filament swap
if (body_style=="bezel") {
  color(C_RIM) translate([0,0,H-0.4]) linear_extrude(1.25) ring2d(0, 2.6);
  color(C_RIM) translate([0,0,H+0.85]) linear_extrude(0.35) ring2d(0.35, 1.9);
}

// ---- die plateau (locked style) --------------------------------------
difference() {
  color(C_PLAT) hull() {
    translate([die_c[0]-die_w/2, die_c[1]-die_w/2, H-0.01])
      ex0() rrect(die_w, die_w, die_r);
    translate([die_c[0]-die_w/2+die_h, die_c[1]-die_w/2+die_h, H+die_h-0.01])
      ex0() rrect(die_w-2*die_h, die_w-2*die_h, die_r-0.5);
  }
  color(C_PIPOFF) for (p=PIPS5)
    translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s, dz-0.55]) cylinder(d=pip_d, h=1);
}
module pip(px,py,c) color(c)
  translate([die_c[0]+px*pip_s, die_c[1]+py*pip_s, dz-0.5]) cylinder(d=pip_d-0.4, h=0.45);
pip(-1,-1, C_LED_R);   // SW = CHRG
pip( 0, 0, C_LED_B);   // CENTER = STATUS heartbeat
pip( 1, 1, C_LED_G);   // NE = FULL

// ---- PLATE nameplate (locked) — framing varies -----------------------
inlay() translate([bx(3), 11.4]) t("KYBOS", 5.2, "left", 1.28);
inlay() translate([bx(35), 10.2]) t("QREG-2000", 2.8, "left", 1.35);
inlay() translate([bx(3),  6.4]) t("DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR", 1.45, "left", 1.1);
color(C_DEBOSS) translate([bx(66), greek_y, H+0.02]) linear_extrude(0.06)
  t("ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ", 1.7, "right", 1.25);

// framing
if (frame_style=="rule" || frame_style=="band" || frame_style=="box" || frame_style=="ticks")
  inlay() translate([bx(3), 15.6]) square([62, 0.5]);           // top rule
if (frame_style=="band")
  inlay() translate([bx(3), 3.9]) square([62, 0.5]);            // lower rule
if (frame_style=="bleed")
  inlay() translate([1.0, 15.6]) square([W-2.0, 0.5]);          // dies into the edges
if (frame_style=="box")
  inlay() difference() {                                        // round-3 field frame
    translate([bx(1), by(50.6)]) square([68, 51.2]);
    translate([bx(1)+0.5, by(50.6)+0.5]) square([67, 50.2]);
  }
if (frame_style=="ticks") {                                     // corner registration marks
  for (c=[[bx(1),by(50.6),0],[bx(69),by(50.6),90],[bx(69),by(-0.6),180],[bx(1),by(-0.6),270]])
    inlay() translate([c[0],c[1]]) rotate(c[2])
      { square([4,0.5]); square([0.5,4]); }
}

// USB label debossed on the wall (omitted on pillow: the barrel wall is
// inset at that height — massing model can't drape text; on the real
// part the deboss follows the curved surface)
if (body_style!="pillow")
color(C_DEBOSS) translate([0.02, by(27), usb_z+3.8])
  rotate([90,0,-90]) linear_extrude(0.05)
    text("USB-C", size=1.8, font="Liberation Sans:style=Bold",
         halign="center", valign="center", spacing=1.2);

// ---- rocker + USB cavity (render dressing) ---------------------------
color(C_ROCKER) translate([bx(rock_x)-7.5, -1.0, 1.5]) cube([15, 1.6, 10.5]);
color(C_ROCKER) translate([bx(rock_x)-5.5, -3.4, 3.4]) rotate([8,0,0]) cube([11, 3.2, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, usb_z-1.6]) cube([1.0, 9, 3.2]);
