// =====================================================================
// Kybos QREG-2000 — rev A enclosure ("Lab-Grade Y2K", translucent)
// Parametric OpenSCAD source. Companion design doc: SPEC.md
// Design language: docs/DESIGN.md — faceted "ingot" profile (bottom
// lift chamfer, V-reveal parting line, top facet), one engraved
// horizon line per surface family, apertures framed as instruments.
//
// Coordinate frames (SPEC §2):
//   * Board frame: origin = board TOP-LEFT, +x right, +y DOWN (0..50).
//     All PCB feature coordinates below are given in this frame and
//     converted with by().
//   * Model frame: x = board x; y = by(board_y) (+y = "north");
//     z up from the exterior bottom face.
//
// Two shells, both print flat with NO supports:
//   * base : print as modeled (bottom on plate)
//   * lid  : print outer-face-down (use part="lid_print" or "plate")
//
// Render-verified: all four parts render clean in OpenSCAD; exported
// STLs live in enclosure/stl/.
// =====================================================================

// ---------------------------------------------------------------------
// [0] Part selector
// ---------------------------------------------------------------------
part = "assembly"; // "base" | "lid" | "lid_print" | "plate" | "assembly"
                   // | "fitcheck"  <- interference gate, see section [7]
                   // | "beauty"    <- CMF presentation scene (preview/PNG
                   //                  renders only — not printable geometry)

// ---------------------------------------------------------------------
// [1] Master parameters (SPEC §3, §4)
// ---------------------------------------------------------------------
board_w   = 70;    // PCB width  (board x)
board_d   = 50;    // PCB depth  (board y)
board_t   = 1.6;   // PCB thickness

// Board-edge -> cavity-wall gaps
gap_left  = 0.4;   // USB side: shell protrudes 1.0 past edge (SPEC §6.1)
gap_right = 3.0;   // antenna overhang 2.5 + 0.5 air (SPEC §6.3)
gap_north = 0.4;
raceway   = 3.0;   // south wire raceway for J3/J4 leads (SPEC §8)

// Walls
wall_left  = 1.6;  // <=1.6 per USB seating requirement
wall_right = 1.6;  // plain PETG, RF-transparent, no thinning (SPEC §6.3)
                   // antenna spans board-rel y 18.4-31.6 (confirmed from
                   // layout); uniform wall covers it everywhere
wall_ns    = 2.0;  // south wall = KCD11 snap panel (1-3 mm range)

// Z stack (SPEC §3)
floor_t = 1.6;
bay_h   = 10.4;    // 10 mm pouch + 0.4 (never compress a pouch)
head_h  = 6.8;     // tallest topside part: JST 6.0
lid_t   = 1.6;

// Derived z levels
z_board_bot = floor_t + bay_h;          // 12.0
z_board_top = z_board_bot + board_t;    // 13.6
z_split     = z_board_top + head_h;     // 20.4  (lid parting line)
z_top       = z_split + lid_t;          // 22.0  external height

// Cavity + exterior extents (model frame)
cav_x0 = -gap_left;            cav_x1 = board_w + gap_right;   // -0.4 .. 73.0
cav_y0 = -raceway;             cav_y1 = board_d + gap_north;   // -3.0 .. 50.4
ext_x0 = cav_x0 - wall_left;   ext_x1 = cav_x1 + wall_right;   // -2.0 .. 74.6
ext_y0 = cav_y0 - wall_ns;     ext_y1 = cav_y1 + wall_ns;      // -5.0 .. 52.4

r_ext = 3.0;       // exterior corner radius
r_cav = 2.0;       // cavity corner radius (keeps corner wall >=1.6)

// --- Form language (docs/DESIGN.md) ----------------------------------
// The shells are faceted like an ingot: a bottom "lift" chamfer that
// floats the body off the desk, a V-groove reveal at the parting line
// (the seam is drawn, not hidden), and a wide top facet that returns
// the lid face like a machined cover plate. All three print
// support-free in the documented orientations (45-degree rule).
base_chamfer = 1.2;   // bottom lift, 45 deg (base prints bottom-down: OK)
reveal_ch    = 0.4;   // per-shell chamfer at the split -> 0.8 V-reveal
lid_chamfer  = 1.0;   // lid top perimeter facet, 45 deg
                      // (lid prints face-down: facet = 45 deg overhang, OK)

// Engraved lines (all shallow + narrow -> bridge cleanly face-down)
groove_w   = 0.8;     // lid horizon groove width
groove_d   = 0.35;    // lid horizon groove depth (1.6 web -> 1.25)
horizon_y  = (ext_y0 + ext_y1)/2;  // the 49->51% chrome-horizon break,
                                   // drawn once, full width of the face
belt_z     = 6.8;     // body beltline groove height = rocker centerline;
belt_w     = 0.5;     // the rocker crown deliberately interrupts it
belt_d     = 0.25;
port_ring  = [8.75, 9.35, 0.35];  // porthole lens ring: r1, r2, depth
status_ring= [3.4, 3.9, 0.30];    // STATUS window ring
pin_ring   = [1.6, 2.0, 0.25];    // RST/BOOT pinhole rings
csink      = 0.4;     // counterbore rim countersink (screw = jewelry)
sticker_w  = 32;      // Birth Byte serial-plate outline, base underside
sticker_h  = 16;      // (the ONE sticker; A-surfaces carry relief only)
sticker_ring_w = 0.8;
sticker_ring_d = 0.25;

// Fasteners (SPEC §5): M2x14 pan head + M2 heat-set inserts
// Stack (fit audit, TXU-9): 14 - 0.8 lid web - 6.8 pillar - 1.6 PCB = 4.8
// below board bottom -> the full 4.0 mm insert is engaged, screw tip runs
// 0.8 into the free pilot bore below it (pocket is 5.5 deep -> 0.7 spare).
// M2x12 fallback: 2.8 mm engagement (7 threads) - acceptable, not preferred.
mount_holes  = [[3,3],[3,47],[58,2.5],[45,47]]; // board frame
boss_od      = 6.5;
insert_hole  = 3.2;   // Ruthex-style M2 insert, OD3.6 L4.0
insert_depth = 5.5;   // 4.0 insert + 1.5 free bore for the screw tip
pillar_od    = 5.0;
screw_clear  = 2.4;
cbore_d      = 4.2;
cbore_depth  = 0.8;
lip_w        = 1.5;   // lid registration lip
lip_h        = 1.2;
lip_clear    = 0.25;

// USB-C, left wall (SPEC §6.1)
// Fit audit: cutout re-centered on the plug shell axis (receptacle center
// z 15.2) and chamfer widened for worst-case aftermarket overmolds
// (12 x 6.5 mm): mouth opens to 12.8 x 7.0, the overmold nose sinks
// ~0.25 mm into the chamfer, so a plug needs only ~6.9 mm of exposed
// barrel to fully seat (typical cables expose 8-9; USB spec min 6.65).
usb_y       = 27;     // board frame, receptacle centerline
usb_w       = 10;     // cutout width  (horizontal)
usb_h       = 4.2;    // cutout height (vertical)
usb_z0      = 13.1;   // 13.1 .. 17.3, centered on shell z 15.2
usb_chamfer = 1.4;    // exterior 45-degree mouth

// KCD11 rocker, south wall (SPEC §6.2)
// Datasheet values (KCD1-11 / RS-001G): perforate 13.5 +/-0.5 x 9 +/-0.5,
// bezel 15 x 10.5, overall rocker-top -> terminal-tip 19 +/-0.2, snap body
// ~13.2 x 8.8, panel range 1-3 mm (our 2.0 wall OK), terminals 4.8 mm
// faston tabs, 0.4 thick.
// Fit audit: rocker_x moved 35.5 -> 34.0. At 35.5 the 13.2 mm body spans
// model-x 28.9..42.1 and clips the (45,47) boss (edge at x 41.75) by
// ~0.35 mm over z 2.4..11.2. At 34.0: body edge 40.6, cutout edge 40.95
// -> 0.8 mm clear. Still under J4 (J4 body spans x 29.5..41.5).
rocker_x      = 34.0;  // board frame x (under J4 (35.5,46), shifted 1.5 W)
rocker_cut_w  = 13.5;  // datasheet perforate
rocker_cut_h  = 9.0;
rocker_fit    = 0.2;   // FDM hole-shrink compensation, inside the +0.5 tol
rocker_body_w = 13.2;  // snap body cross-section (fitcheck occupant)
rocker_body_h = 8.8;
rocker_depth  = 14.0;  // behind panel face incl. terminals (19 - ~5 proud)
rocker_zc = (floor_t + z_board_bot)/2;   // centered in battery-bay band

// Battery pocket (SPEC §8): 30x40x10 pouch mounted rotated (40 wide)
bat_x0 = 6.8;  bat_x1 = 47.6;    // pocket interior, board-frame x
bat_yb0 = 2;   bat_yb1 = 32;     // battery extent, board-frame y (nominal)
rib_w  = 1.6;
rib_h  = 8.0;
slot_x0 = 19;  slot_x1 = 25;     // wire slot in south rib (strain relief)

// Shield system (SPEC §7)
shz_x0 = 1.5;  shz_y0 = 1.5;     // SHIELD ZONE rect, board frame
shz_x1 = 45.5; shz_y1 = 29.5;
tp8 = [29, 2];                    // GND anchor test pads (board frame)
tp9 = [2, 16];
// Ground-pillar/foam CENTERS are offset toward the board edges so the
// 5x5 foam clears Q2 (SOT-23 south of TP8) and D2 (SOD-123 near TP9)
// while still fully covering the O1.5 target pads. Overhanging the board
// edge is fine — nothing is there (SPEC §7.2/§7.3).
sp8_c = [29.0, 0.5];              // board frame, TP8 pillar center
sp9_c = [1.2, 15.0];              // board frame, TP9 pillar center
spillar_sq   = 5;                 // square ground-pillar side
spillar_gap  = 1.5;               // pillar face height above board
                                  // (3 mm FoF foam -> 50% compression)
guide_depth  = 0.2;               // foil placement outline, lid inner face
guide_w      = 0.8;

// Porthole (SPEC §6.7) — shows the copper shield through the lid
port_c       = [23.5, 15.5];      // shield-zone centroid, board frame
port_d       = 14;
port_chamfer = 1.0;

// LEDs (SPEC §6.4): thinned-lid windows, no purchased light pipes
led_win_t   = 0.8;                // remaining lid web at windows
chrgfull_win = [6, 42.5, 16, 46.5]; // x0,y0(board),x1,y1 over (9,44.5)&(13,44.5)
status_led  = [54, 7.5];          // board frame
status_win_d = 5;
led_windows_through = false;      // true: open holes (opaque filament + hot-glue fill)

// Buttons (SPEC §6.5)
btn_reset = [44, 8.5];            // board frame
btn_boot  = [44, 16];
pinhole_d = 1.4;

// Brand (SPEC §9) — lid face composition, all on one grid:
// the horizon groove splits the face ~50/50; the north field carries the
// instruments (porthole + status/pips column at x=54), the south field
// is the nameplate facia (type only). Nothing arbitrary.
deboss       = 0.4;
pips_c       = [54, 33];          // model frame — shares the x=54 axis with
                                  // the STATUS ring: one east "event column".
                                  // (Clears STATUS window: nearest pip
                                  // center (49.5,37.5), gap 2.9 > radii sum)
pips_pitch   = 4.5;
pips_d       = 2.5;
use_logo_svg = false;             // true: emboss brand/kybos-mark-mono.svg
logo_path    = "../brand/kybos-mark-mono.svg";
logo_size    = 14;                // >= 12 mm brand minimum
name_text    = "KYBOS QREG-2000";
name_size    = 3.2;
name_c       = [38, 13.5];        // south facia, centered between LED lens
                                  // capsule (x<=17.1) and the east margin
micro_text   = false;             // resin only: descriptor + Greek + RST/BOOT
desc_text    = "DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR";
desc_c       = [38, 9.9];         // resin microtext line under the name
greek_text   = "ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ"; // tagline — silkscreen/engraving only
greek_c      = [38, 6.8];         // clears the (45,3) countersink ring
greek_size   = 1.8;
font_name    = "Liberation Sans:style=Bold"; // swap for "Michroma" if installed

// CMF (docs/DESIGN.md; used by part="beauty" presentation renders only)
cmf_shell  = [0.90, 0.94, 0.96, 0.38];  // clear PETG, frosted
cmf_board  = [0.13, 0.30, 0.22];        // soldermask green
cmf_copper = [0.78, 0.48, 0.25];        // shield foil (gold-where-real)
cmf_brass  = [0.80, 0.65, 0.32];        // heat-set inserts (real brass)
cmf_steel  = [0.80, 0.82, 0.85];        // A2 screws (real chrome)
cmf_dark   = [0.12, 0.13, 0.15];        // rocker, battery, IC bodies

$fn = 48;
eps = 0.01;

// ---------------------------------------------------------------------
// [2] Helpers
// ---------------------------------------------------------------------
function by(y) = board_d - y;     // board-frame y -> model-frame y

module rrect(x0, y0, x1, y1, r)   // 2D rounded rectangle
  hull() {
    translate([x0+r, y0+r]) circle(r);
    translate([x1-r, y0+r]) circle(r);
    translate([x0+r, y1-r]) circle(r);
    translate([x1-r, y1-r]) circle(r);
  }

module ext_slab(z0, z1)           // exterior footprint, extruded
  translate([0,0,z0]) linear_extrude(z1-z0)
    rrect(ext_x0, ext_y0, ext_x1, ext_y1, r_ext);

module ext_2d(inset=0)            // exterior footprint, inset (for facets)
  rrect(ext_x0+inset, ext_y0+inset, ext_x1-inset, ext_y1-inset,
        max(r_ext - inset, 0.8));

module ext_frustum(z0, z1, in0, in1)  // chamfer transition between insets
  hull() {
    translate([0,0,z0])       linear_extrude(eps) ext_2d(in0);
    translate([0,0,z1 - eps]) linear_extrude(eps) ext_2d(in1);
  }

// Base body: lift chamfer -> straight walls -> reveal chamfer at split.
// Prints bottom-down: the lift is a 45-deg outward-growing overhang (OK),
// the reveal shrinks layers going up (always OK).
module base_solid() {
  ext_frustum(0, base_chamfer, base_chamfer, 0);
  translate([0,0,base_chamfer]) linear_extrude(z_split - reveal_ch - base_chamfer)
    ext_2d(0);
  ext_frustum(z_split - reveal_ch, z_split, 0, reveal_ch);
}

// Lid body: reveal chamfer -> straight band -> wide top facet.
// Prints outer-face-down: facet becomes a 45-deg overhang from the plate
// face (OK); reveal shrinks layers toward the top of the print (OK).
module lid_solid() {
  ext_frustum(z_split, z_split + reveal_ch, reveal_ch, 0);
  translate([0,0,z_split + reveal_ch])
    linear_extrude(z_top - lid_chamfer - (z_split + reveal_ch)) ext_2d(0);
  ext_frustum(z_top - lid_chamfer, z_top, 0, lid_chamfer);
}

module cav_slab(z0, z1, inset=0)  // cavity footprint, extruded
  translate([0,0,z0]) linear_extrude(z1-z0)
    rrect(cav_x0+inset, cav_y0+inset, cav_x1-inset, cav_y1-inset, max(r_cav-inset, 0.5));

// =====================================================================
// [3] BASE SHELL (tub) — SPEC §5, §6.1, §6.2, §8
// =====================================================================
module base() {
  difference() {
    union() {
      // tub: exterior minus cavity
      difference() {
        base_solid();
        cav_slab(floor_t, z_split + 1);
        // NW cavity-corner relief (fit audit, TXU-9): the r2.0 fillet
        // bulge clipped the sharp 70x50 board corner by 0.26 mm — the NW
        // corner is the only one with 0.4 mm gaps on BOTH sides (right
        // gap is 3.0, south is the raceway). Locally square the corner;
        // min wall on the corner diagonal becomes 1.28 mm — accepted.
        translate([cav_x0, cav_y1 - r_cav, floor_t])
          cube([r_cav + eps, r_cav + eps, z_split - floor_t + 1]);
      }
      bosses();
      battery_ribs();
    }
    usb_cutout();
    rocker_cutout();
    insert_holes();
    beltline();
    sticker_outline();
  }
}

// Body beltline: one engraved line around all four walls at the rocker's
// centerline — the horizon, carried onto the body. The rocker crown
// interrupts it on the south face; that interruption is the point.
module beltline()
  translate([0, 0, belt_z - belt_w/2]) linear_extrude(belt_w)
    difference() { ext_2d(-eps); ext_2d(belt_d); }

// Debossed locating outline for the Birth Byte serial plate — the one
// sticker on the product, recessed-marked on the underside (SPEC §9).
module sticker_outline() {
  cx = (ext_x0 + ext_x1)/2;  cy = (ext_y0 + ext_y1)/2;
  translate([0, 0, -eps]) linear_extrude(sticker_ring_d + eps)
    difference() {
      rrect(cx - sticker_w/2 - sticker_ring_w/2, cy - sticker_h/2 - sticker_ring_w/2,
            cx + sticker_w/2 + sticker_ring_w/2, cy + sticker_h/2 + sticker_ring_w/2, 2.4);
      rrect(cx - sticker_w/2 + sticker_ring_w/2, cy - sticker_h/2 + sticker_ring_w/2,
            cx + sticker_w/2 - sticker_ring_w/2, cy + sticker_h/2 - sticker_ring_w/2, 1.6);
    }
}

// M2 bosses: floor -> board underside; heat-set insert in top (SPEC §5.1)
module bosses()
  for (h = mount_holes)
    translate([h[0], by(h[1]), floor_t - eps])
      cylinder(d = boss_od, h = bay_h + eps);

module insert_holes()
  for (h = mount_holes)
    translate([h[0], by(h[1]), z_board_bot - insert_depth])
      cylinder(d = insert_hole, h = insert_depth + eps);

// USB-C cutout + exterior chamfer mouth (SPEC §6.1)
module usb_cutout() {
  cy = by(usb_y);
  // through-hole
  translate([ext_x0 - 1, cy - usb_w/2, usb_z0])
    cube([wall_left + 1.5, usb_w, usb_h]);
  // 45-degree chamfer, exterior face
  hull() {
    translate([ext_x0 - eps, cy - usb_w/2 - usb_chamfer, usb_z0 - usb_chamfer])
      cube([eps, usb_w + 2*usb_chamfer, usb_h + 2*usb_chamfer]);
    translate([ext_x0 + usb_chamfer, cy - usb_w/2, usb_z0])
      cube([eps, usb_w, usb_h]);
  }
}

// KCD11 snap-in cutout, south wall (SPEC §6.2) — datasheet perforate
// + FDM shrink compensation (printed holes come out small)
module rocker_cutout()
  translate([rocker_x - (rocker_cut_w + rocker_fit)/2, ext_y0 - 1,
             rocker_zc - (rocker_cut_h + rocker_fit)/2])
    cube([rocker_cut_w + rocker_fit, wall_ns + 1.5,
          rocker_cut_h + rocker_fit]);

// Battery pocket ribs + labyrinth strain relief (SPEC §8)
module battery_ribs() {
  py0 = by(bat_yb1) - 0.4;   // pocket south interior edge (17.6)
  py1 = by(bat_yb0) + 0.4;   // pocket north interior edge (48.4)
  translate([0, 0, floor_t - eps]) {
    // west rib
    translate([bat_x0 - rib_w, py0, 0]) cube([rib_w, py1 - py0, rib_h]);
    // east rib
    translate([bat_x1, py0, 0])         cube([rib_w, py1 - py0, rib_h]);
    // south rib, with wire slot (strain relief stage 1)
    translate([bat_x0 - rib_w, py0 - rib_w, 0])
      cube([slot_x0 - (bat_x0 - rib_w), rib_w, rib_h]);
    translate([slot_x1, py0 - rib_w, 0])
      cube([bat_x1 + rib_w - slot_x1, rib_w, rib_h]);
    // offset stub rib (strain relief stage 2 — wire S-bends between ribs)
    translate([slot_x0 - 2, py0 - 2*rib_w - 1.6, 0])
      cube([(slot_x1 - slot_x0) + 4, rib_w, rib_h]);
    // north retention posts (merge into wall)
    for (px = [14, 38])
      translate([px, py1 + 1.5, 0]) cylinder(d = 3, h = rib_h);
  }
}

// =====================================================================
// [4] LID SHELL — SPEC §5.2, §6.4-§6.7, §7, §9
// =====================================================================
module lid() {
  difference() {
    union() {
      // plate, with inner-face pockets cut before pillars are added
      difference() {
        lid_solid();
        led_windows();
        foil_guide();
      }
      // everything below the plate stays inside the cavity, with lip clearance
      intersection() {
        cav_slab(z_board_top, z_split + eps, lip_clear);
        union() {
          lip();
          clamp_pillars();
          shield_pillars();
        }
      }
    }
    screw_holes();
    porthole();
    pinholes();
    brand_deboss();
    lid_engrave();
  }
}

// Engraved instrument lines on the lid face (all shallow, all narrow —
// they bridge cleanly when printed face-down). One horizon groove, one
// lens ring per aperture. Nothing else.
module ring_groove(cx, cy, r1, r2, d)
  translate([cx, cy, z_top - d]) linear_extrude(d + eps)
    difference() { circle(r = r2); circle(r = r1); }

module lid_engrave() {
  // the horizon — full facet width, dead level, drawn once
  translate([ext_x0 + lid_chamfer + 0.6, horizon_y - groove_w/2,
             z_top - groove_d])
    cube([(ext_x1 - lid_chamfer - 0.6) - (ext_x0 + lid_chamfer + 0.6),
          groove_w, groove_d + eps]);
  // porthole lens ring (the hero gets a bezel, not a drill hole)
  ring_groove(port_c[0], by(port_c[1]), port_ring[0], port_ring[1], port_ring[2]);
  // STATUS light framed as an event
  ring_groove(status_led[0], by(status_led[1]),
              status_ring[0], status_ring[1], status_ring[2]);
  // RST/BOOT pinholes marked as intentional
  for (b = [btn_reset, btn_boot])
    ring_groove(b[0], by(b[1]), pin_ring[0], pin_ring[1], pin_ring[2]);
  // CHRG/FULL pair unified behind one capsule "lens" outline
  cwx0 = chrgfull_win[0];       cwx1 = chrgfull_win[2];
  cwy0 = by(chrgfull_win[3]);   cwy1 = by(chrgfull_win[1]);
  translate([0, 0, z_top - 0.3]) linear_extrude(0.3 + eps)
    difference() {
      rrect(cwx0 - 1.1, cwy0 - 1.1, cwx1 + 1.1, cwy1 + 1.1, 3.1);
      rrect(cwx0 - 0.5, cwy0 - 0.5, cwx1 + 0.5, cwy1 + 0.5, 2.5);
    }
}

// Registration lip, notched at clamp pillars (SPEC §5.2)
module lip()
  difference() {
    cav_slab(z_split - lip_h, z_split + eps, lip_clear);
    cav_slab(z_split - lip_h - eps, z_split + 2*eps, lip_clear + lip_w);
    for (h = mount_holes)
      translate([h[0], by(h[1]), z_split - lip_h - eps])
        cylinder(d = pillar_od + 4, h = lip_h + 3*eps);
  }

// Clamp pillars: lid inner face -> board top at the mounting holes.
// One M2x12 clamps lid + board + boss insert (SPEC §5.2).
module clamp_pillars()
  for (h = mount_holes)
    translate([h[0], by(h[1]), z_board_top])
      cylinder(d = pillar_od, h = head_h + eps);

// Shield ground pillars over TP8/TP9: foil strip wraps the pillar,
// 5x5x3 conductive foam pad on the face, 50% compressed on close (SPEC §7.2)
// Centers offset from the TP pads toward the board edges (see sp8_c/sp9_c
// definition) to clear Q2/D2; pads remain fully covered by the foam.
module shield_pillars()
  for (c = [sp8_c, sp9_c])
    translate([c[0] - spillar_sq/2, by(c[1]) - spillar_sq/2,
               z_board_top + spillar_gap])
      cube([spillar_sq, spillar_sq, head_h - spillar_gap + eps]);

module screw_holes()
  for (h = mount_holes) {
    translate([h[0], by(h[1]), z_board_top - eps])
      cylinder(d = screw_clear, h = head_h + lid_t + 2*eps);
    translate([h[0], by(h[1]), z_top - cbore_depth])
      cylinder(d = cbore_d, h = cbore_depth + eps);
    // countersunk rim ring — the four screws are worn openly, as jewelry
    translate([h[0], by(h[1]), z_top - csink])
      cylinder(d1 = cbore_d, d2 = cbore_d + 2*csink, h = csink + eps);
  }

// Porthole with exterior chamfer bezel; foil spans it from inside (SPEC §6.7)
module porthole() {
  translate([port_c[0], by(port_c[1]), z_split - eps])
    cylinder(d = port_d, h = lid_t + 2*eps);
  translate([port_c[0], by(port_c[1]), z_top - port_chamfer])
    cylinder(d1 = port_d, d2 = port_d + 2*port_chamfer, h = port_chamfer + eps);
}

// LED windows: lid thinned 1.6 -> 0.8 from the inside (SPEC §6.4)
module led_windows() {
  depth = led_windows_through ? lid_t + 2*eps : lid_t - led_win_t;
  // CHRG + FULL shared window
  translate([chrgfull_win[0], by(chrgfull_win[3]), z_split - eps])
    cube([chrgfull_win[2] - chrgfull_win[0],
          by(chrgfull_win[1]) - by(chrgfull_win[3]), depth + eps]);
  // STATUS round window
  translate([status_led[0], by(status_led[1]), z_split - eps])
    cylinder(d = status_win_d, h = depth + eps);
}

// Button pinholes (SPEC §6.5) — pierce the shield foil after applying it
module pinholes()
  for (b = [btn_reset, btn_boot])
    translate([b[0], by(b[1]), z_split - eps])
      cylinder(d = pinhole_d, h = lid_t + 2*eps);

// Debossed outline on the inner face marking the foil patch position (SPEC §7.2)
module foil_guide()
  translate([0, 0, z_split - eps]) linear_extrude(guide_depth + eps)
    difference() {
      square_zone(0);
      square_zone(guide_w);
    }
module square_zone(inset)
  translate([shz_x0 + inset, by(shz_y1) + inset])
    square([shz_x1 - shz_x0 - 2*inset, shz_y1 - shz_y0 - 2*inset]);

// Brand marks, debossed 0.4 into the outer face (SPEC §9).
// Lid prints outer-face-down, so these come out crisp off the plate.
module brand_deboss()
  translate([0, 0, z_top - deboss]) linear_extrude(deboss + eps) {
    // Kybos die motif: quincunx pips (or the mono SVG master)
    if (use_logo_svg)
      translate(pips_c) resize([logo_size, 0], auto = true)
        import(logo_path, center = true);
    else
      for (o = [[0,0],[1,1],[1,-1],[-1,1],[-1,-1]])
        translate([pips_c[0] + o[0]*pips_pitch, pips_c[1] + o[1]*pips_pitch])
          circle(d = pips_d);
    // Nameplate facia (south field): name / descriptor / tagline stack
    translate(name_c)
      text(name_text, size = name_size, font = font_name,
           halign = "center", valign = "center");
    if (micro_text) {  // resin service only — too fine for 0.4 mm nozzles
      translate(desc_c)
        text(desc_text, size = 1.4, font = font_name,
             halign = "center", valign = "center");
      translate(greek_c)
        text(greek_text, size = greek_size, font = font_name,
             halign = "center", valign = "center");
      translate([btn_reset[0] + 4.5, by(btn_reset[1])])
        text("RST", size = 2, font = font_name, valign = "center");
      translate([btn_boot[0] + 4.5, by(btn_boot[1])])
        text("BOOT", size = 2, font = font_name, valign = "center");
    }
  }

// =====================================================================
// [5] Occupants — the real contents of the case (SPEC §13 fit audit)
// Used as assembly ghosts AND as the fitcheck interference bodies.
// =====================================================================

// PCB slab at its mounted height
module occ_board()
  translate([0, 0, z_board_bot]) cube([board_w, board_d, board_t]);

// Topside component envelopes (board-frame positions)
module occ_components() {
  // ESP32-C6 module 13.2 x 16.6 x 2.4, antenna overhangs right edge 2.5
  translate([board_w + 2.5 - 16.6, by(31.6), z_board_top])
    cube([16.6, 13.2, 2.4]);
  // USB-C receptacle 9 x 7.3 x 3.2, shell 1.0 past the left edge
  translate([-1.0, by(31.5), z_board_top]) cube([7.3, 9, 3.2]);
  // JST J3 (22,46) / J4 (35.5,46), bodies ~12 x 6 x 6
  for (cx = [22, 35.5])
    translate([cx - 6, by(49), z_board_top]) cube([12, 6, 6]);
  // RESET / BOOT buttons 6 x 6 x 4.3
  for (b = [btn_reset, btn_boot])
    translate([b[0] - 3, by(b[1]) - 3, z_board_top]) cube([6, 6, 4.3]);
  // Everything-else blanket: 2.0 mm over the whole board EXCEPT zones the
  // PCB is verified bare (these are the *intended* shell contacts):
  //  - O~6 annuli at the four mount holes (clamp pillars land there)
  //  - shield-foam footprints at sp8_c/sp9_c (layout rule: parts <=1.2 mm)
  // TP row is zero-height -> covered by the blanket, which is fine (pads).
  difference() {
    translate([0, 0, z_board_top]) cube([board_w, board_d, 2.0]);
    for (h = mount_holes)
      translate([h[0], by(h[1]), z_board_top - eps])
        cylinder(d = pillar_od + 1, h = 2.0 + 2*eps);
    for (c = [sp8_c, sp9_c])
      translate([c[0] - spillar_sq/2 - 0.5, by(c[1]) - spillar_sq/2 - 0.5,
                 z_board_top - eps])
        cube([spillar_sq + 1, spillar_sq + 1, 2.0 + 2*eps]);
  }
}

// Battery pouch, nominal 40 x 30 x 10 modeled at 10.4 (fills the bay to the
// board underside — worst legal case), centered in its rib pocket
module occ_battery()
  translate([bat_x0 + 0.4, by(bat_yb1) + 0.4, floor_t])
    cube([40, 30, bay_h]);

// KCD11 body: snap section (datasheet 13.2 x 8.8) from the panel exterior
// face through the wall, full datasheet depth incl. terminals (14.0)
module occ_rocker()
  translate([rocker_x - rocker_body_w/2, ext_y0,
             rocker_zc - rocker_body_h/2])
    cube([rocker_body_w, rocker_depth, rocker_body_h]);

module occupants() {
  occ_board(); occ_components(); occ_battery(); occ_rocker();
}

module ghosts() {
  %occ_board(); %occ_components(); %occ_battery(); %occ_rocker();
}

// =====================================================================
// [7] FITCHECK — permanent interference regression gate (SPEC §13)
//
//   openscad -o fit.stl -D 'part="fitcheck"' case.scad
//
// Models every real occupant at its board position and intersects with
// both shells (whose intended penetrations — cutouts, holes — are already
// subtracted in base()/lid()).
//   PASS = zero enclosed volume. Intended contact planes (boss tops on
//   the board underside, pillar feet on the board top) leave zero-volume
//   coincident-face sheets, so read the render stats: "Volumes: 1" =
//   nothing enclosed = PASS. Any real collision shows "Volumes: >= 2";
//   open the exported STL to see exactly what collides and by how much.
// Run this after ANY edit to shells, occupants, or board positions.
// Audit baseline 2026-08-08 (TXU-9): PASS, 0.000000 mm^3 enclosed.
// =====================================================================
module fitcheck()
  intersection() {
    union() { base(); lid(); }
    occupants();
  }

// =====================================================================
// [7b] BEAUTY — CMF presentation scene (docs/DESIGN.md)
// Preview/PNG renders only. Shows the finished object: clear PETG
// shells, copper shield in the porthole, brass inserts through the
// bosses, A2 screws, the board and cell as shadows in the frost.
// =====================================================================
module beauty() {
  color(cmf_board) occ_board();
  // ESP32-C6 module (shield can) + USB shell: real metal, real chrome
  color(cmf_steel) translate([board_w + 2.5 - 16.6, by(31.6), z_board_top])
    cube([16.6, 13.2, 2.4]);
  color(cmf_steel) translate([-1.0, by(31.5), z_board_top]) cube([7.3, 9, 3.2]);
  color([0.93, 0.93, 0.90])  // JST housings
    for (cx = [22, 35.5]) translate([cx - 6, by(49), z_board_top]) cube([12, 6, 6]);
  color(cmf_dark)
    for (b = [btn_reset, btn_boot])
      translate([b[0] - 3, by(b[1]) - 3, z_board_top]) cube([6, 6, 4.3]);
  color(cmf_dark) translate([bat_x0 + 0.4, by(bat_yb1) + 0.4, floor_t])
    cube([40, 30, 10]);
  // KCD11: body inside, bezel + crown outside the south wall
  color(cmf_dark) {
    occ_rocker();
    translate([rocker_x - 7.5, ext_y0 - 1.5, rocker_zc - 5.25])
      cube([15, 1.5, 10.5]);
    translate([rocker_x - 5.5, ext_y0 - 4.5, rocker_zc - 3.4])
      rotate([12, 0, 0]) cube([11, 3.2, 7]);
  }
  // LEDs — amber doctrine: light is physically real
  color([1.0, 0.25, 0.15]) translate([8.5, by(45), z_board_top]) cube([1, 1, 0.6]);
  color([0.3, 1.0, 0.4])   translate([12.5, by(45), z_board_top]) cube([1, 1, 0.6]);
  color([0.31, 0.76, 0.88]) translate([53.5, by(8), z_board_top]) cube([1, 1, 0.6]);
  // shield foil patch on the lid inner face, spanning the porthole
  color(cmf_copper) translate([shz_x0, by(shz_y1), z_split - 0.07])
    cube([shz_x1 - shz_x0, shz_y1 - shz_y0, 0.07]);
  color(cmf_copper) for (c = [sp8_c, sp9_c])
    translate([c[0] - spillar_sq/2, by(c[1]) - spillar_sq/2, z_board_top + spillar_gap - 1.5])
      cube([spillar_sq, spillar_sq, 1.5]);
  // brass inserts (visible through the translucent bosses) + A2 screws
  color(cmf_brass) for (h = mount_holes)
    translate([h[0], by(h[1]), z_board_bot - 4]) cylinder(d = 3.6, h = 4);
  color(cmf_steel) for (h = mount_holes) {
    translate([h[0], by(h[1]), z_board_bot - 4]) cylinder(d = 2, h = 4 + board_t + head_h + lid_t - 0.8);
    translate([h[0], by(h[1]), z_top - cbore_depth]) cylinder(d = 3.8, h = 1.3);
  }
  // the shells last, so transparency layers over the internals
  color(cmf_shell) base();
  color(cmf_shell) lid();
}

// =====================================================================
// [8] Output
// =====================================================================
module lid_print()  // outer face on the build plate
  translate([0, 0, z_top]) rotate([180, 0, 0]) lid();

if (part == "base")            base();
else if (part == "lid")        lid();
else if (part == "lid_print")  lid_print();
else if (part == "fitcheck")   fitcheck();
else if (part == "beauty")     beauty();
else if (part == "plate") {    // both shells laid out for one print job
  base();
  translate([ext_x1 - ext_x0 + 8, 0, 0]) lid_print();
}
else { base(); lid(); ghosts(); }  // "assembly"
