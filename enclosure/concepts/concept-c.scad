// =====================================================================
// Kybos QREG-2000 — CONCEPT C · "TERRACE"
// Massing / CMF study. NOT print-ready engineering — evocative geometry
// at honest external dimensions. Renders via preview (colors).
//
// The instrument one. Instead of one flat lid tall enough for the
// tallest part (the JST latches), the lid is SCULPTED: the main deck
// drops to what the buttons actually need, and a raised terrace runs
// along the south edge over the JST strip. The step edge is the brand's
// 49->51% horizon made architectural — the engraving-position question
// answered with structure instead of a groove.
//
//   HEIGHT STACK (honest, mm):            main deck      terrace
//     floor                                  1.6            1.6
//     battery bay (6.5 pouch + 0.4)          6.9            6.9
//     PCB                                    1.6            1.6
//     headroom                               5.0            6.8
//       (deck: buttons 4.3 + 0.7 / terrace: JST 6.0 + 0.8)
//     lid                                    1.6            1.6
//     TOTAL                                 16.7           18.5
//   Terrace covers board y 41..50 (J3/J4 bodies y 43..49, CHRG/FULL
//   LEDs y 44.5) plus the wire raceway. Buttons (4.3), ESP32 (2.4),
//   USB (3.2) all live under the 5.0 mm deck headroom. Shield foam
//   pillars shorten to suit the lower deck — same TP8/TP9 contact.
//
//   FOOTPRINT: 76.6 x 57.4 (identical to rev A plan)
//   EXTERNAL: 76.6 x 57.4 x 16.7 (deck) / 18.5 (terrace) mm
//
// CMF: two-tone, both printed. Body tub = OPAQUE Space Navy PETG.
// Lid = LIGHT-SMOKE TRANSLUCENT PETG — the one translucent element,
// and a curated reveal: through the smoke you read exactly two things,
// the copper shield patch (a warm rectangle doing its job, labeled
// RF SHIELD on the deck above it) and the board silhouette. No open
// porthole; the smoke IS the window. LEDs glow through locally-thinned
// windows, no pipes. Marks: debossed 0.4 printed-in relief, labels
// white-paint-filled; terrace top is the nameplate facia. Screws:
// 4 x M2 pan heads worn openly in ringed counterbores (the service
// interface, framed as jewelry). RST/BOOT: Ø1.4 pinholes with rings
// through the deck. Rocker: south terrace wall between two grip-rib
// clusters that also guard the proud crown. Antenna edge: plain
// plastic, no metal. No board respin required.
//
// Model frame: y = 0 at SOUTH exterior face, +y north, z up.
// Board top-left (board frame 0,0) sits at model (2.0, 55.0).
// =====================================================================

$fn = 48;

// ---- palette ---------------------------------------------------------
C_NAVY   = [0.043,0.082,0.15];      // Space Navy #0B1526
C_SMOKE  = [0.50,0.60,0.70,0.33];   // light-smoke translucent lid
C_SMOKEC = [0.35,0.42,0.50];        // smoke cut faces
C_FILL   = [0.95,0.96,0.95];        // white paint fill
C_COPPER = [0.78,0.45,0.22];
C_BOARD  = [0.10,0.28,0.20];        // PCB ghost under the smoke
C_SCREW  = [0.75,0.77,0.80];
C_DARK   = [0.08,0.08,0.09];
C_LED_R  = [1.0,0.25,0.2];
C_LED_G  = [0.3,0.95,0.45];
C_LED_B  = [0.35,0.7,1.0];

// ---- envelope --------------------------------------------------------
W = 76.6;  D = 57.4;
H_deck = 16.7;  H_terr = 18.5;
z_split = H_deck - 1.6;        // 15.1 = top of navy tub walls
y_step  = 14.0;                // terrace spans y 0..14 (board y >= 41)
r_pl = 3.0;

function bx(x) = 2.0 + x;      // board frame -> model
function by(y) = D - 2.4 - y;  // (+y model = north)

module rrect(w,d,r) translate([r,r]) offset(r=r) square([w-2*r,d-2*r],center=false);

module t(s, sz, ha="center", sp=1.2)
  text(s, size=sz, font="Liberation Sans:style=Bold",
       halign=ha, valign="center", spacing=sp);

// =====================================================================
// OPAQUE GEOMETRY FIRST (preview draws transparency in file order)
// =====================================================================

// ---- navy tub --------------------------------------------------------
difference() {
  color(C_NAVY) union() {
    hull() {  // lift chamfer
      translate([0,0,1.0]) linear_extrude(0.01) rrect(W,D,r_pl);
      translate([1.0,1.0,0]) linear_extrude(0.01) rrect(W-2,D-2,2.0);
    }
    translate([0,0,1.0]) linear_extrude(z_split-1.0) rrect(W,D,r_pl);
    // grip-rib clusters flanking the rocker on the south wall
    for (xc=[bx(34)-18.0, bx(34)+10.4])
      for (i=[0:3])
        translate([xc+i*2.4, -1.4, 2.0]) cube([1.4, 2.0, z_split-3.0]);
  }
  // interior cavity (walls: 1.6 e/w, 2.0 n/s; floor 1.6) — so the smoke
  // lid actually looks into the case
  color([0.06,0.10,0.16]) translate([0,0,1.6])
    linear_extrude(z_split) translate([1.6,2.0]) rrect(W-3.2, D-4.0, 2.0);
  // USB-C slot, west wall (plug center z 11.7)
  color(C_DARK) translate([-0.1, by(27)-5, 11.7-2.1]) cube([3.2, 10, 4.2]);
  // rocker aperture, south wall, board-x centre 34: 13.7 x 9.2
  color(C_DARK) translate([bx(34)-6.85, -0.4, 3.3]) cube([13.7, 3.0, 9.2]);
}

// ---- what the smoke will reveal (curated) ----------------------------
color(C_BOARD)  translate([bx(0), by(50), 10.1-1.4]) cube([70, 50, 1.4]);
color(C_COPPER) translate([bx(1.5), by(29.5), z_split-0.35]) cube([44, 28, 0.3]);

// ---- screws, lights, rocker (render dressing) ------------------------
for (p=[[3,3,H_deck],[58,2.5,H_deck],[3,47,H_terr],[45,47,H_terr]])
  color(C_SCREW) translate([bx(p[0]), by(p[1]), p[2]-0.75])
    cylinder(d=3.8, h=0.7);

color(C_LED_R) translate([bx(9),  by(44.5), H_terr-0.45]) cylinder(d=2.2,h=0.55);
color(C_LED_G) translate([bx(13), by(44.5), H_terr-0.45]) cylinder(d=2.2,h=0.55);
color(C_LED_B) translate([bx(54), by(7.5),  H_deck-0.45]) cylinder(d=2.2,h=0.55);

color(C_DARK) translate([bx(34)-7.5, 0.2, 2.8]) cube([15, 1.6, 10.5]);
color(C_DARK) translate([bx(34)-5.5, -2.2, 4.6])
  rotate([8,0,0]) cube([11, 3.0, 6.6]);
color(C_DARK) translate([0.4, by(27)-4.5, 11.7-1.6]) cube([1.0, 9, 3.2]);

// ---- labels (debossed into the smoke, white paint fill) --------------
color(C_FILL) {
  // deck: shield label just south of the visible copper patch
  translate([bx(23.5), by(33), H_deck+0.02]) linear_extrude(0.06) t("RF SHIELD", 2.2);
  // pinhole labels, left of their holes; STATUS below its LED
  translate([bx(44)-3.4, by(8.5), H_deck+0.02]) linear_extrude(0.06) t("RST", 1.9, "right");
  translate([bx(44)-3.4, by(16),  H_deck+0.02]) linear_extrude(0.06) t("BOOT", 1.9, "right");
  translate([bx(54), by(12.2), H_deck+0.02]) linear_extrude(0.06) t("STATUS", 1.8);
  // terrace = nameplate facia
  translate([bx(31), 9.8, H_terr+0.02]) linear_extrude(0.06) t("KYBOS", 4.0, "center", 1.3);
  translate([bx(31), 4.8, H_terr+0.02]) linear_extrude(0.06) t("QREG-2000", 2.4, "center", 1.35);
  translate([bx(9), 4.0, H_terr+0.02]) linear_extrude(0.06) t("CHRG  FULL", 1.6);
  // quincunx pips, terrace SE (model y)
  for (p=[[61,5],[65,5],[63,7.5],[61,10],[65,10]])
    translate([bx(p[0]), p[1], H_terr+0.02]) cylinder(d=1.8, h=0.06);
}

// =====================================================================
// TRANSPARENT GEOMETRY LAST
// =====================================================================

// ---- smoke lid: deck + terrace --------------------------------------
color(C_SMOKE) difference() {
  union() {
    // deck plate
    translate([0,0,z_split]) linear_extrude(H_deck - z_split) rrect(W,D,r_pl);
    // terrace block + 45deg riser at the step
    intersection() {
      hull() {
        translate([0, y_step, H_deck-0.01]) cube([W, 0.01, 0.01]);
        translate([0, y_step - (H_terr-H_deck), H_terr-0.02]) cube([W, 0.01, 0.01]);
        translate([0, 0, H_deck-0.01]) cube([W, 0.01, 0.01]);
        translate([0, 0, H_terr-0.02]) cube([W, 0.01, 0.01]);
      }
      translate([0,0,z_split]) linear_extrude(10) rrect(W,D,r_pl);
    }
  }
  // RST / BOOT pinholes + engraved rings through the deck
  for (p=[[44,8.5],[44,16]]) {
    color(C_DARK) translate([bx(p[0]), by(p[1]), z_split-0.1]) cylinder(d=1.4, h=3);
    color(C_SMOKEC) translate([bx(p[0]), by(p[1]), H_deck-0.2])
      difference() { cylinder(d=4.6, h=0.3); cylinder(d=3.6, h=0.4); }
  }
  // screw counterbores: 2 on deck (north), 2 on terrace (south)
  color(C_SMOKEC) for (p=[[3,3],[58,2.5]])
    translate([bx(p[0]), by(p[1]), H_deck-0.8]) cylinder(d=4.4, h=1);
  color(C_SMOKEC) for (p=[[3,47],[45,47]])
    translate([bx(p[0]), by(p[1]), H_terr-0.8]) cylinder(d=4.4, h=1);
}
