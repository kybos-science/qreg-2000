// =====================================================================
// Kybos QREG-2000 — CONCEPT B · "PEBBLE"
// Massing / CMF study. NOT print-ready engineering — evocative geometry
// at honest external dimensions. Renders via preview (colors).
//
// The smallest-footprint one, and the friendliest. Battery stays UNDER
// the board (stacked, like rev A) — but with the actual 6.5 mm pouch the
// stack is 18.5 mm, not 22. The form is a fully-radiused soap bar:
// Braun-calculator warmth, one jewel on the face — the copper porthole
// over the working shield. Everything else is quiet.
//
//   HEIGHT STACK (honest, mm):
//     floor            1.6
//     battery bay      6.9   (6.5 pouch + 0.4 no-compression slack)
//     PCB              1.6
//     headroom         6.8   (JST latch ~6.0 + 0.8 reserve)
//     lid              1.6
//     TOTAL           18.5   external
//
//   FOOTPRINT: 1.6+0.4+70+3.0+1.6 = 76.6  x  2.0+0.4+50+3.0+2.0 = 57.4
//   EXTERNAL: 76.6 x 57.4 x 18.5 mm  (plan r8, edge roundover r3)
//
// CMF: matte warm bone / fossil gray (matte PLA: PolyTerra Fossil Grey
// or Muted White; ASA natural for tougher builds). Marks: DEBOSSED
// 0.4 mm printed-in relief, hand paint-filled Space Navy (acrylic wipe
// — the groove walls contain it). One aperture: Ø14 porthole whose
// floor is the copper shield foil on the lid inner face — the working
// shield, never bare electronics, and it is labeled RF SHIELD so nobody
// has to guess. LEDs: three Ø1.8 ports with clear-filament stubs.
// NO RST/BOOT pinholes: service access is under the lid (4 screws) —
// the face stays consumer-clean. Screws: 4 x M2x16 from BELOW into
// inserts in the lid pillars — no fasteners on any visible surface.
// Rocker + USB each sit in a soft scooped bay so the wall stays thick
// everywhere else. Antenna edge: plain plastic, no metal. No respin.
//
// Model frame: y = 0 at SOUTH exterior face, +y north, z up.
// Board top-left (board frame 0,0) sits at model (2.0, 55.0).
// =====================================================================

$fn = 56;

// ---- palette ---------------------------------------------------------
C_BODY   = [0.87,0.85,0.80];   // warm bone
C_FILL   = [0.043,0.082,0.15]; // Space Navy paint fill #0B1526
C_COPPER = [0.78,0.45,0.22];
C_DARK   = [0.10,0.10,0.11];
C_LED_R  = [1.0,0.25,0.2];
C_LED_G  = [0.3,0.95,0.45];
C_LED_B  = [0.35,0.7,1.0];

// ---- envelope --------------------------------------------------------
W = 76.6;  D = 57.4;  H = 18.5;
r_edge = 3.0;                  // soap-bar roundover
r_plan = 8.0;                  // plan corner radius (incl. roundover)

function bx(x) = 2.0 + x;      // board frame -> model
function by(y) = D - 2.4 - y;  // (+y model = north)

module soap() {
  // 2D: square offset by (r_plan - r_edge) spans (r_edge..W-r_edge) after
  // the r_plan translate; minkowski sphere r_edge grows it to 0..W etc.
  minkowski() {
    translate([r_plan, r_plan, r_edge])
      linear_extrude(H - 2*r_edge)
        offset(r = r_plan - r_edge)
          square([W - 2*r_plan, D - 2*r_plan]);
    sphere(r = r_edge);
  }
}

module t(s, sz, sp=1.15)
  text(s, size=sz, font="Liberation Sans:style=Bold",
       halign="center", valign="center", spacing=sp);

// navy paint-filled deboss (drawn as a thin navy film for the render)
module navy() color(C_FILL) translate([0,0,H-0.32]) linear_extrude(0.4) children();

// ---- body ------------------------------------------------------------
C_CUT = [0.76,0.74,0.69];      // recess shadow tone (preview cut faces)
difference() {
  color(C_BODY) soap();

  // porthole Ø14 at shield-zone centroid, board (23.5,15.5);
  // stepped bezel; floor = copper foil on the lid inner face
  color(C_CUT) translate([bx(23.5), by(15.5), H-1.0])  cylinder(d=17, h=2);
  color(C_CUT) translate([bx(23.5), by(15.5), H-1.75]) cylinder(d=14, h=2);

  // LED ports: CHRG+FULL share one debossed capsule; STATUS its own
  color(C_CUT) hull() for (x=[bx(9),bx(13)])
    translate([x, by(44.5), H-0.5]) cylinder(d=6, h=1);
  color(C_CUT) translate([bx(54), by(7.5), H-0.5]) cylinder(d=6, h=1);
  color(C_DARK) for (p=[[9,44.5],[13,44.5],[54,7.5]])
    translate([bx(p[0]), by(p[1]), H-3]) cylinder(d=1.9, h=3);

  // USB scoop + slot, west wall (board y~27; plug center z 11.7)
  color(C_CUT) translate([-0.6, by(27), 11.7]) rotate([0,90,0]) cylinder(d=13, h=2.2);
  color(C_DARK) translate([-0.1, by(27)-5, 11.7-2.1]) cube([3.2, 10, 4.2]);

  // rocker scoop + aperture, SOUTH wall, board-x centre 34
  color(C_CUT) translate([bx(34), -0.6, 7.9]) rotate([-90,0,0]) cylinder(d=17.5, h=2.4);
  color(C_DARK) translate([bx(34)-6.85, -0.4, 3.3]) cube([13.7, 3.2, 9.2]);
}

// ---- copper: the one jewel ------------------------------------------
color(C_COPPER) translate([bx(23.5), by(15.5), H-1.85]) cylinder(d=15.5, h=0.3);

// ---- debossed, navy-filled marks ------------------------------------
// porthole ring + plain-words label
navy() translate([bx(23.5), by(15.5)]) difference()
  { circle(d=19.4); circle(d=18.6); }
navy() translate([bx(23.5), by(27.5)]) t("RF SHIELD", 2.0, 1.3);

// wordmark, south-east field
navy() translate([bx(50), by(36)]) t("KYBOS", 5.6, 1.3);
navy() translate([bx(50), by(41.5)]) t("QREG-2000", 2.9, 1.35);

// LED labels: one CHARGE caption for the capsule (red = charging,
// green = full — one instrument, two states), STATUS its own
navy() translate([bx(11), by(49.0)]) t("CHARGE", 1.8, 1.15);
navy() translate([bx(54), by(12.4)]) t("STATUS", 1.8, 1.15);

// quincunx pips, NE corner (mono mark, one color)
for (p=[[61,5],[65,5],[63,8],[61,11],[65,11]])
  navy() translate([bx(p[0]), by(p[1])]) circle(r=0.85);

// ---- lights + rocker (render dressing) -------------------------------
color(C_LED_R) translate([bx(9),  by(44.5), H-0.7]) cylinder(d=1.7,h=0.5);
color(C_LED_G) translate([bx(13), by(44.5), H-0.7]) cylinder(d=1.7,h=0.5);
color(C_LED_B) translate([bx(54), by(7.5),  H-0.7]) cylinder(d=1.7,h=0.5);

color(C_DARK) translate([bx(34)-7.5, 0.2, 2.8]) cube([15, 1.6, 10.5]);
color(C_DARK) translate([bx(34)-5.5, -2.2, 4.6])
  rotate([8,0,0]) cube([11, 3.0, 6.6]);
color(C_DARK) translate([0.5, by(27)-4.5, 11.7-1.6]) cube([1.0, 9, 3.2]);
