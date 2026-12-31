// =====================================================================
// Kybos QREG-2000 — CONCEPT A · "SLATE" — ROUND 7: THE COLLAPSE BUTTON
// Base = the ROUND 6 LOCKED design (body, die, typography, cyan policy,
// rocker z=9.2, USB z=11.2, no labels — ALL untouched). Round 7 adds:
//   1. the roll ("collapse") button — placement + cap-shape studies
//   2. all five pips glassy (clear stubs; NW/SE join the lit system)
//   3. LED state dressing for the interaction-spec renders
//
// PIP SEMANTICS (round 7, owner-final; colors LOCKED):
//   SW red    = roll result 0 / NO      NE emerald = roll result 1 / YES
//   C  blue   = STATUS, breathing       NW white   = power/battery
//   SE white  = link (USB host / BLE)
//
// button_pos:
//   "east"   ★ RECOMMENDED — east wall, SOUTH end: y = 9.2, z = 9.2
//            (band datum). Antenna band sits at model y 23.4–36.6
//            (U1 @ board (62.5,25), antenna +x): switch-metal envelope
//            y 3.2–15.2 keeps ~10 mm radial clearance (> 8 mm rule).
//            Centre/north of this wall is RF-DEAD — say it plainly.
//            Board SE corner is EMPTY -> the only free notch zone.
//   "south"  runner-up — south control wall, east of the rocker,
//            centred on the clear band span: x = 53.5, z = 9.2.
//            Internals fight the M2 boss (45,47) + C19 (48.5,41.5).
//   "twin"   owner option B — rocker shifts west, button mirrors it
//            about the wall centre. Breaks the rocker x-lock; button
//            lands on the M2 boss; false peer symmetry.
//   "north"  back wall, centred (reach-over press; back-panel verb)
//   "face_nw" owner option A — Nintendo dome, NW corner, keyed to the
//            x=5 / y=D-5 grid corner. RENDERED FOR THE ARGUMENT — it
//            sits directly OVER THE ANALOG SANCTUARY + shield foil:
//            plunger pierces the shield, press flexes the lid over the
//            foam GND contacts, thumb capacitance rides MΩ nodes DURING
//            sampling. Function veto, not a taste veto.
//   "none"   r6 body unchanged
//
// cap_shape: "square" ★ (beveled die-echo, 12x12, 45° chamfer, blank,
//            shallow finger dish) | "round" (Ø9 dome-dish) | "choc"
//            (low-profile keycap verbatim — rendered to retire it)
//
// led_state: "off"|"idle"|"stream"|"roll"|"yes"|"no"|"charging"|"lowbatt"
// Fonts: OPENSCAD_FONT_PATH=brand/fonts
// =====================================================================

button_pos = "east";
cap_shape  = "square";
led_state  = "idle";
show_grid  = false;

$fn = 64;

// ---- palette ---------------------------------------------------------
C_BODY   = [0.13,0.13,0.14];
C_PLAT   = [0.20,0.20,0.22];
C_INLAY  = [0.31,0.76,0.88];   // Quantum Cyan #4FC3E0
C_DARK   = [0.05,0.05,0.06];
C_DEBOSS = [0.30,0.30,0.32];
C_GUIDE  = [1.0,0.45,0.30];
C_ROCKER = [0.08,0.08,0.09];
C_CAP    = [0.10,0.10,0.11];   // button cap: body-dark, never cyan
C_GLASS  = [0.06,0.06,0.08];   // unlit glassy stub (all five pips now)
C_LED_R  = [1.0,0.22,0.18];    // SW  result 0 / NO
C_LED_G  = [0.05,0.85,0.45];   // NE  result 1 / YES — true emerald (LOCKED)
C_LED_B  = [0.35,0.65,1.0];    // C   status heartbeat
C_LED_W  = [0.95,0.96,1.0];    // NW power + SE link — white (LOCKED)

// ---- envelope (hifi + sym bottom, locked) ----------------------------
W = 76.6;  D = 57.4;  H = 18.0;
r_pl = 3.0;
usb_z = 11.2;
rock_x  = (button_pos=="twin") ? 29.15 : 34;   // twin study only; else LOCKED
band_lo = 3.16;  band_hi = H - 2.8;
rz = (band_lo + band_hi)/2;                    // 9.18 — the band datum

MARG = 5.0;  LX = MARG;  RX = W - MARG;
function bx(x) = 2.0 + x;
function by(y) = D - 2.4 - y;

// ---- button geometry -------------------------------------------------
btn_proud   = 0.9;    // square cap relief = the die plateau's 0.9
btn_y_east  = 9.2;    // south end of east wall (antenna-legal span centre)
btn_x_south = 53.5;   // clear-span centre: (42.85 + 64.0)/2
btn_x_twin  = W - 29.15;   // mirror of shifted rocker about wall centre
btn_x_north = W/2;
face_btn_c  = [10.0, 47.4];   // Ø10 cap kissing x=5 and y=D-5 (grid corner)

// ---- die (locked — do not touch) -------------------------------------
die_c  = [bx(35), by(25)];
die_w  = 19;  die_r = 4.0;  die_h = 0.9;
pip_s  = 3.9; pip_d = 3.2;
PIPS5  = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]];
dz = H + die_h;

// ---- lockup metrics (locked, from r6) --------------------------------
BASE_LK = 10.0;  BASE_DESC = 5.0;  BASE_GRK = 50.81;
KY_S = 4.8;   KY_SP = 1.06;   KY_X = LX - 0.498;
QR_S = 2.4;   QR_SP = 1.20;   QR_X = 43.557;
DE_S = 1.05;  DE_SP = 1.1499; DE_X = LX - 0.140;
GR_S = 1.7;   GR_SP = 1.25;   GR_X = 47.040;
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

// wall-button transform: children built with +y pointing INTO the wall,
// x across the wall, z up; origin at cap centre on the exterior plane.
module at_wall(p) {
  if (p=="south")      translate([btn_x_south, 0, rz])              children();
  else if (p=="twin")  translate([btn_x_twin,  0, rz])              children();
  else if (p=="north") translate([btn_x_north, D, rz]) rotate([0,0,180]) children();
  else if (p=="east")  translate([W, btn_y_east, rz])  rotate([0,0,90])  children();
}

// centered square with chamfer-scaled hull (die language)
module sq2d(s) square([s,s], center=true);

module btn_cut() {
  if (cap_shape=="square") {
    hull() {   // chamfered square mouth
      translate([0,-0.05,0]) rotate([-90,0,0]) linear_extrude(0.01) sq2d(14.8);
      translate([0, 1.25,0]) rotate([-90,0,0]) linear_extrude(0.01) sq2d(12.4);
    }
    translate([0,-0.05,0]) rotate([-90,0,0]) linear_extrude(3.0) sq2d(12.4);
  } else {
    rotate([-90,0,0]) translate([0,0,-0.05]) cylinder(d1=12.4, d2=9.8, h=1.3);
    rotate([-90,0,0]) translate([0,0,-0.05]) cylinder(d=9.8, h=3.0);
  }
}

// THE CAP — three languages
module btn_cap() color(C_CAP) render() {
  if (cap_shape=="square") {
    // beveled little die: 12.0 at wall plane -> 10.2 face, 45°, 0.9 proud,
    // blank face with a shallow Ø7 finger dish (quiet "one")
    difference() {
      hull() {
        translate([0, 0.4,0])          rotate([-90,0,0]) linear_extrude(0.01) sq2d(12.0);
        translate([0,-btn_proud,0])    rotate([-90,0,0]) linear_extrude(0.01) sq2d(12.0-2*btn_proud);
      }
      translate([0,-btn_proud-24.7,0]) sphere(r=25);   // dish ~0.4 deep, Ø7 read
    }
  } else if (cap_shape=="round") {
    difference() {
      rotate([-90,0,0]) translate([0,0,-0.5]) cylinder(d=9.0, h=2.9);
      translate([0,-0.5-11.6,0]) sphere(r=12);         // concave dish
    }
  } else if (cap_shape=="choc") {
    // low-profile keycap verbatim: 13.6 x 12.6, 1.4 proud, cylindrical dish
    difference() {
      hull() {
        translate([0, 0.4,0]) rotate([-90,0,0]) linear_extrude(0.01) square([13.6,12.6],center=true);
        translate([0,-1.4,0]) rotate([-90,0,0]) linear_extrude(0.01) square([12.2,11.2],center=true);
      }
      translate([0,-1.4-19.7,0]) rotate([90,0,90]) cylinder(r=20, h=16, center=true);
    }
  }
}

// Nintendo face button (face_nw study): convex dome, Ø10
module face_btn() color(C_CAP) translate([face_btn_c[0], face_btn_c[1], 0]) render() {
  intersection() {
    translate([0,0,H-8.8]) sphere(r=10.5);
    translate([0,0,H]) cylinder(d=10, h=4);
  }
  translate([0,0,H-0.01]) cylinder(d=10, h=0.35);
}
module face_btn_cut() translate([face_btn_c[0], face_btn_c[1], H-2])
  cylinder(d=10.8, h=4);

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
wall_button = (button_pos=="south"||button_pos=="east"||
               button_pos=="twin"||button_pos=="north");

difference() {
  color(C_BODY) body_hifi();
  color(C_DARK) translate([-0.1, by(27)-5, usb_z-2.1]) cube([5.5, 10, 4.2]);
  color(C_DARK) translate([bx(rock_x)-6.85, -0.4, rz-4.6]) cube([13.7, 3.2, 9.2]);
  color(C_DARK) translate([W/2-16, D/2-10, -0.1]) cube([32, 20, 0.5]);
  color(C_DARK) hgroove_cut(0.49*H - 0.5, 1.0, 0.7);
  if (wall_button) color(C_DARK) at_wall(button_pos) btn_cut();
  if (button_pos=="face_nw") color(C_DARK) face_btn_cut();
}
color(C_INLAY) translate([0,0,0.49*H - 0.22]) linear_extrude(0.44) ring2d(0.55, 0.2);
if (wall_button) at_wall(button_pos) btn_cap();
if (button_pos=="face_nw") face_btn();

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

// SW=(-1,-1) red/NO · NE=(1,1) emerald/YES · C=(0,0) blue status ·
// NW=(-1,1) white power · SE=(1,-1) white link
module pips_state(s) {
  if (s=="idle") {           // on battery, no host: only the heartbeat
    pipfill(0,0, C_LED_B*0.55);
    pipfill(-1,-1,C_GLASS); pipfill(1,1,C_GLASS); pipfill(-1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else if (s=="stream") {  // host connected + consuming
    pipfill(0,0, C_LED_B);  pipfill(1,-1, C_LED_W);
    pipfill(-1,-1,C_GLASS); pipfill(1,1,C_GLASS); pipfill(-1,1,C_GLASS);
  } else if (s=="roll") {    // mid-flicker frame: candidates hot, C holds breath
    pipfill(-1,-1, C_LED_R); pipfill(1,1, C_LED_G*0.45);
    pipfill(0,0, C_LED_B*0.18);
    pipfill(-1,1,C_GLASS); pipfill(1,-1,C_GLASS);
  } else if (s=="yes") {     // latched 1: emerald solid, all else quiet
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
  } else {                   // "off"
    for (p=PIPS5) pipfill(p[0],p[1], C_GLASS);
  }
}
pips_state(led_state);

// ---- nameplate (locked) ----------------------------------------------
mark(C_INLAY)  translate([KY_X, BASE_LK])   tb("KYBOS",     KY_S, "Audiowide", KY_SP);
mark(C_INLAY)  translate([QR_X, BASE_LK])   tb("QREG-2000", QR_S, "Audiowide", QR_SP);
mark(C_INLAY)  translate([DE_X, BASE_DESC]) tb(DESC,        DE_S, "Michroma",  DE_SP);
mark(C_DEBOSS) translate([GR_X, BASE_GRK])  tb(GREEK,       GR_S, "Jura",      GR_SP);

// ---- rocker + USB dressing -------------------------------------------
color(C_ROCKER) translate([bx(rock_x)-7.5, -1.0, rz-4.6-0.65]) cube([15, 1.6, 10.5]);
color(C_ROCKER) translate([bx(rock_x)-5.5, -3.4, rz-2.7]) rotate([8,0,0]) cube([11, 3.2, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, usb_z-1.6]) cube([1.0, 9, 3.2]);
