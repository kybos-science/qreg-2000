// =====================================================================
// Kybos QREG-2000 — rev B enclosure, ENGINEERING MODEL
//
// A ground-up model, not an evolution of rev A: the case is split on the
// board plane, the seam IS the horizon, the die plateau and the five
// light guides are deleted, and the base — not the lid — is the service
// cover. Rationale: SPEC.md. Board->enclosure contract:
// ../docs/REVB-INTERFACE.md (that file wins on every board number).
//
// ---------------------------------------------------------------------
// COORDINATE CONVENTION
//   MODEL frame: x = 0 WEST outer face, +x east
//                y = 0 SOUTH outer face, +y NORTH
//                z = 0 BOTTOM outer face, +z up
//   BOARD frame: origin at the board's NW corner, +x east (0..96),
//                +y south (0..68), NE corner chamfered 26 x 26.
//   Conversion:  model x = board x + x_off ;  model y = y_datum - board y
//
//   The y AXIS IS FLIPPED and that is deliberate. A pure translation
//   (x east, y south, z up) is a LEFT-HANDED frame — x cross y points
//   down — so every top view renders mirrored and every surface-normal
//   argument is inverted. Rev A flipped y for the same reason. The flip
//   costs one function and buys a right-handed model.
//
// PARTS, all printed support-free:
//   base   part="base"   floor down on the plate
//   top    part="top"    FACE down on the plate  (part="top_print")
//   cap    part="cap"    collapse keycap, face down
//   tile   part="tile"   translucent quincunx, pip faces down
//   gauge  part="gauge"  rocker go/no-go plug gauge (a tool, not a part)
//
// Fonts: OPENSCAD_FONT_PATH=../brand/fonts
// =====================================================================

part = "assembly";   // base|top|top_print|cap|tile|gauge|plate|assembly
                     // |exploded|fitcheck|internal|minclear|section

$fa = 3; $fs = 0.4;
eps = 0.01;

// ---------------------------------------------------------------------
// [0] The three open variables the owner is choosing between
// ---------------------------------------------------------------------
rocker_mode  = "sw";     // "sw" | "c" | "se"   — south-wall position
under_scheme = "cyan";   // "cyan" (cyan floors on black) | "white"
                         //   (white face, black floors) — a filament
                         //   swap either way; affects render colour only
sw3_prop     = true;     // true  = SW3 moved to board (59,61), the key on
                         //         the die's axis  <- THE BOARD ASK
                         // false = SW3 as built at (82.5,55). The GATES
                         //         run false, because occupants.scad is
                         //         generated from the board as it is.

// ---------------------------------------------------------------------
// [1] Envelope and the z stack — every term argued in SPEC.md 3
// ---------------------------------------------------------------------
W = 107.4;             // outer width   (mouth constraint is GONE: the
D = 79.4;              // outer depth    case is board + wall + gap only,
                       //                because the board is laid into a
                       //                tray, not threaded through a hole)
r_pl   = 3.0;          // plan corner radius
ins_top = 3.0;         // top return bevel, 45 deg -> face is W-6 x D-6
lift    = 0.8;         // bottom lift chamfer, 45 deg (the shadow float)
reveal  = 0.6;         // V-reveal each side of the seam = 1.2 mm groove

wall    = 1.6;         // all four walls. 4 perimeters @ 0.4, and it puts
                       // the rocker panel mid-range of its datasheet
                       // 1.25-2.00 band instead of at the 2.00 maximum.
floor_t = 1.6;
bay_h   = 9.75;        // rocker body 9.00 + cut-out seat; also clears an
                       // 8.0 mm cell with 1.75 for the thermal pad
board_t = 1.55;
head_h  = 7.25;        // mated JST 5.75 + 1.50 dressing (REVB-INTERFACE 4)
face_t  = 1.6;         // NOT 1.2 — a 1.2 mm plate over a 101 mm span is a
                       // drum. +0.4 on H, bought back four times over.

z_seam      = floor_t + bay_h - 0.40;      // 10.95  PARTING PLANE
z_board_bot = floor_t + bay_h;             // 11.35
z_board_top = z_board_bot + board_t;       // 12.90
z_face_in   = z_board_top + head_h;        // 20.15
H           = z_face_in + face_t;          // 21.75
// seam / H = 0.5034  -> the brand's 49->51 % chrome horizon, built.

// ---------------------------------------------------------------------
// [2] Board in the case
// ---------------------------------------------------------------------
board_w = 96; board_d = 68; ch = 26;       // NE chamfer legs
gap_n = 0.30;                              // FROZEN, set by the receptacle
x_off   = wall + (W - 2*wall - board_w)/2; // 6.50  board centred in x
y_datum = D - wall - gap_n;                // 77.50 = board y 0, NORTH edge
function bx(x) = x + x_off;
function by(y) = y_datum - y;

// Board features, board frame, all from ../docs/REVB-INTERFACE.md 3
H1 = [3,3]; H2 = [3,65]; H3 = [93,32]; H4 = [93,65]; H5 = [63,4.5];
holes4  = [H1,H2,H3,H4];                   // case closure, M2 from below
post_nm = [70,20];                         // NON-METALLIC support post
tp8 = [30,3]; tp9 = [4,32];                // shield GND anchors
foil = [1.5,1.5,47.0,41.5];                // foil patch, board frame.
                                           // East limit 47.0, NOT the silk
                                           // 48.5: the west pip apertures
                                           // reach board x 47.3 and the
                                           // shield may not have a hole.
                                           // Still covers AnalogCore (x<=45).
pip_c = [59,37]; pip_p = 20;               // quincunx centre and pitch
pips  = [[pip_c[0]-pip_p/2, pip_c[1]-pip_p/2],
         [pip_c[0]+pip_p/2, pip_c[1]-pip_p/2],
         [pip_c[0],         pip_c[1]      ],
         [pip_c[0]-pip_p/2, pip_c[1]+pip_p/2],
         [pip_c[0]+pip_p/2, pip_c[1]+pip_p/2]];
sw3   = sw3_prop ? [59,61] : [82.5,55];    // collapse keyswitch, Kailh Choc
usb_x = 53;                                // J2 centreline, board frame
j3    = [34,60.5]; j4_built = [68,60.5];
rt1   = [50,45];                           // thermistor, BACK side
// Piezo BZ1, BACK side. Murata PKLCS1212E4001-R1, 12.0 x 12.0 x 3.0 mm SMD,
// PASSIVE piezoelectric (externally driven), 4 kHz. Sourced 2026-08-27.
// The part had to grow from the Ø9 the floorplan assumed: every Ø9 sounder
// on the market is ELECTROMAGNETIC — a coil and a permanent magnet — which
// is the wrong physics twice over beside an avalanche front end whose only
// inductor was deleted for magnetic reasons, and inside a case whose
// antenna keep-out is written in terms of metal. 12 mm is the floor for a
// passive piezo element. Position PROVISIONAL, part is not.
// The sounder goes to the OPPOSITE end of the south wall from the rocker.
// Rendering the three rocker seats found the conflict: at rocker_mode="se"
// a vent fixed at board x 81.5 puts four holes straight through the rocker
// bezel. Two events at the two ends of a 107 mm wall is also the better
// elevation — which is one more argument for the "sw" seat, where the
// sounder lands east and the split is natural.
bz1    = !sw3_prop ? [32,60] : rocker_mode == "se" ? [26,60] : [81.5,60];
bz_sz  = [12.0, 12.0, 3.0];

// Cell pocket, board frame. Chosen against four constraints at once:
// covers RT1, clears the rocker's 15.1 mm intrusion, clears the key's
// reaction post, and its worst corner is 15.9 mm... see SPEC.md 8.
cell_x0 = 18; cell_y0 = 20; cell_w = 50; cell_d = 34; cell_t = 8.0;
pad_t   = 2.5;                             // thermal gap pad over RT1

// ---------------------------------------------------------------------
// [3] Rocker — RS601HL, panel-mounted, wired to J4.
// EVERY NUMBER FROM docs/datasheets/RS601HL-rocker.pdf, drawing
// RS601HL-1010011BB, dated 2015.12.22. Transcribed here so a reviewer can
// check it against the drawing in ten seconds:
//   bezel            15.00 x 10.50, standing 1.50 proud of the panel face
//   body             13.70 (+0/-0.1) x 9.00 (+0/-0.2), 10.20 deep
//   terminals        3 off, 0.40 +-0.03 thick x 3.70 +-0.10, 6.50 long,
//                    5.00 pitch, 13.20 across  (only 2 are used)
//   TOTAL behind the bezel face = 10.20 + 6.50 = 16.70
//   panel cut-out    panel 0.70-1.25 -> 13.50-13.60 x 9.00-9.10
//                    panel 1.25-2.00 -> 13.60-13.70 x 9.00-9.10
//   terminal strength >= 40 N ; 10 000 cycles
// The repo previously said "8.8 tall, ~12 mm intrusion" and "body 10.20 +
// terminals 5.00 = 15.20". 5.00 is the terminal PITCH. See SPEC.md 9.
rk_bez   = [15.00, 10.50]; rk_bez_t = 1.50;
// Occupant uses the datasheet MINIMUM body width (13.70 +0/-0.1). At the
// maximum the body is 0.05 mm per side into a 13.65 cut-out: a designed
// light interference — which is how a snap-in rocker retains — and modelling
// the maximum would paint that as a gate failure on every run.
rk_body  = [13.60,  9.00]; rk_body_d = 10.20;
rk_term  = [ 0.40,  3.70]; rk_term_l =  6.50; rk_term_pitch = 5.00;
rk_cut   = [13.65,  9.05];   // TARGET, and what the model carries: this is
rk_cut_model_x = 13.65;      // the FINISHED dimension. The undersize is a
                             // manufacturing instruction (slicer XY hole
                             // compensation, or ream to the printed gauge),
                             // not a design intent, so it lives in the print
                             // brief and not in the geometry. The
                             // 9.05 short axis is a Z dimension here (a
                             // hole in a vertical wall, printed floor-down)
                             // and is trusted; 13.65 is an XY hole at +-0.2
                             // and is not.
// Rocker CENTRE, model x. "se" is 87.0 and not 88.2 because at 88.2 the
// body (13.70 wide) laps H4's boss at model x 96.2-102.8 — which is rev A's
// F6 defect (rocker against a boss) reappearing in a new case. Caught by
// arithmetic here rather than by a printed part.
rk_x = rocker_mode == "sw" ? 27.0 : rocker_mode == "c" ? 53.7 : 87.0;
rk_z1 = z_seam;                            // cut-out TOP == the seam, so
rk_z0 = rk_z1 - rk_cut[1];                 // it is a notch roofed by the
                                           // top shell: no bridge to print,
                                           // and closing the case captures
                                           // the switch.
rk_lip_h = 2.15;                           // stop block behind the body

// piezo vent sits at the far end of the same wall from the rocker
vent_x  = bx(bz1[0]);          // the vent is where the sounder is, always
vent_d  = 2.5; vent_n = 4; vent_pitch = 4.5;

// ---------------------------------------------------------------------
// [4] Face composition
// The whole face sits on ONE four-line horizontal grid, and every line of
// that grid is a real object: the die's north row, its centre, its south
// row, and the collapse key's centre. Nothing is placed by eye.
// ---------------------------------------------------------------------
pip_d    = 3.4;        // pip aperture. Isolation is the face's own 1.6 mm
                       // thickness: it accepts +-47 deg, and a neighbour
                       // LED at 20 mm pitch / 7.25 mm depth arrives at
                       // 70 deg. No wells, no sleeves, no light guides.
cap_sz   = [20, 18];   // collapse keycap (printed), up from the stock
cap_gap  = 0.35;       // 17.5 x 16.5 — a stock cap is a pea on this face
cap_prd  = 1.2;        // proud of the face
tile_web = 0.8;        // translucent quincunx tile: web thickness
tile_arm = 5.0;        // web arm width

nm_x   = 9.0;                    // nameplate left margin
bl_kyb = by(pip_c[1] - pip_p/2); // KYBOS      baseline = die NORTH row
bl_qrg = by(pip_c[1]);           // QREG-2000  baseline = die centre
bl_grk = by(pip_c[1] + pip_p/2); // Greek      baseline = die SOUTH row
cap_kyb = 4.60; cap_qrg = 2.30; cap_grk = 2.20;
type_fat = 0.10;   // 2D offset that fattens every cut so a 0.4 mm nozzle
                   // can actually form the deboss floor
// THE DESCRIPTOR IS NOT ON THE FACE, and that is a measured finding rather
// than a taste call. A debossed stroke needs >= 0.45 mm to form at a 0.4
// nozzle. Michroma renders ~2.79 mm of advance per character per 1.5 mm of
// cap height, so tier 2 (45 characters) needs 116 mm at cap 1.5 — wider
// than the whole 101.4 mm face — and at any width that DOES fit, the
// strokes are 0.15-0.25 mm and print as a ghost. Rev A hit the same wall
// and shipped the ghost as an open question. The descriptor moves to the
// underside block, at cap 2.6, where it is both legible and required.
// cap height -> font size, measured off the TTFs in brand/fonts
fs_audio = 1/0.72; fs_michr = 1/0.70; fs_jura = 1/0.70;
cut_cyan = 0.60;       // deboss depth that prints CYAN (swap at Z 0.60)
cut_dark = 0.25;       // deboss depth that stays body colour

// underside
reg_r  = [12, 20, 96, 56];       // regulatory panel  84 x 36 (min 45 x 30).
                                 // Wider than the 60 x 34 first drawn: the
                                 // descriptor needs 63 mm on its longest
                                 // line at a printable 1.55 mm cap.
bb_r   = [24, 58, 56, 76];       // Birth Byte plate seat 32 x 18
feet   = [[14,10],[93.4,10],[14,70],[93.4,70]];
foot_d = 8.0; foot_h = 0.6;

// fasteners
insert_hole = 3.2; insert_depth = 4.2;
boss_od = 6.6; pillar_od = 5.6; pillar_short = 0.15;
csink_d = 4.2; csink_h = 1.0; screw_clear = 2.4;

clear_margin = 0.3;    // the minclear gate's dilation

// =====================================================================
// [5] Helpers
// =====================================================================
module rrect(x0,y0,x1,y1,r)
  hull() for (p = [[x0+r,y0+r],[x1-r,y0+r],[x0+r,y1-r],[x1-r,y1-r]])
    translate(p) circle(r=r);

module ext_2d(i=0) rrect(i, i, W-i, D-i, max(r_pl-i, 0.6));
module cav_2d(i=0) rrect(wall+i, wall+i, W-wall-i, D-wall-i,
                         max(r_pl-wall-i, 0.8));
module ex(h) linear_extrude(height=max(h,eps)) children();
module frus(z0,z1,i0,i1)          // 45 deg frustum between two insets
  translate([0,0,z0]) hull() {
    ex(eps) ext_2d(i0);
    translate([0,0,z1-z0-eps]) ex(eps) ext_2d(i1);
  }

// the board's own outline, model frame
module board_2d()
  polygon([[bx(0),by(0)], [bx(board_w-ch),by(0)], [bx(board_w),by(ch)],
           [bx(board_w),by(board_d)], [bx(0),by(board_d)]]);

module bcyl(p,d,h,z)  translate([bx(p[0]),by(p[1]),z]) cylinder(d=d,h=h);
module brect(x0,y0,x1,y1,z,h)      // y1 is the SOUTHERN edge (larger board y)
  translate([bx(x0),by(y1),z]) cube([x1-x0, y1-y0, h]);

// =====================================================================
// [6] The shell body — one solid, then split at the seam
// =====================================================================
module body() {
  frus(0,               lift,            lift,   0);
  frus(lift,            z_seam-reveal,   0,      0);
  frus(z_seam-reveal,   z_seam,          0,      reveal);
  frus(z_seam,          z_seam+reveal,   reveal, 0);
  frus(z_seam+reveal,   H-ins_top,       0,      0);
  frus(H-ins_top,       H,               0,      ins_top);
}

module cavity()  translate([0,0,floor_t]) ex(H) cav_2d(0);

// =====================================================================
// [7] Wall apertures (cut from whichever shell owns them)
// =====================================================================
module rocker_cut()                 // SOUTH wall is now y = 0
  translate([rk_x - rk_cut_model_x/2, -1, rk_z0])
    cube([rk_cut_model_x, wall+2, rk_cut[1]]);
module vent_cut()
  for (i=[0:vent_n-1])
    translate([vent_x + (i-(vent_n-1)/2)*vent_pitch, -1, floor_t+3.4])
      rotate([-90,0,0]) cylinder(d=vent_d, h=wall+2);

module usb_cut() {
  // 10.2 x 3.9 on the receptacle axis, with a 1.4 mm 45 deg outer
  // chamfer that also removes the aperture's roof bridge.
  zc = z_board_top + 1.58;
  translate([bx(usb_x), D+1, zc]) rotate([90,0,0]) {
    translate([-5.1,-1.95,0]) cube([10.2,3.9,wall+2]);
    hull() {
      translate([-5.1,-1.95,0]) cube([10.2,3.9,eps]);
      translate([-6.5,-3.35,0]) cube([13.0,6.7,eps]);
    }
  }
}

// =====================================================================
// [8] BASE — floor, bay, cell pocket, rocker notch, underside marking
// =====================================================================
module base() {
  difference() {
    union() {
      intersection() { body(); ex(z_seam) ext_2d(0); }
      bay_furniture();
    }
    cavity();
    // rebate for the top shell's registration plug: 0.15 per side over the
    // top 2.2 mm. Rim left 1.45 mm = 3 perimeters at 0.4 plus a bead.
    translate([0,0,z_seam-2.2]) ex(3.0) cav_2d(-0.15);
    rocker_cut();
    vent_cut();
    floor_screws();
    under_marks();
    duct_bore();
  }
}

module bay_furniture() {
  intersection() {
    translate([0,0,floor_t]) ex(bay_h) cav_2d(0);
    union() {
      // M2 bosses, floor -> board underside
      for (p = holes4) bcyl(p, boss_od, bay_h, floor_t);
      // non-metallic support column under the reserved post
      bcyl(post_nm, 5.0, bay_h, floor_t);
      // reaction post under the collapse key: press force goes
      // cap -> stem -> switch -> board -> post -> floor -> desk, so the
      // board works in compression, never in bending. The parked idea
      // "press force never enters the PCB" delivered for one printed post.
      bcyl(sw3, 7.0, bay_h, floor_t);
      // cell pocket ribs, 0.4 oversize per axis, cell located never squeezed
      cell_ribs();
      // piezo duct: collar under BZ1 + channel to the vent
      duct();
      // rocker retention buttress + the inline-disconnect cradles
      rocker_stop();
      disconnect_cradles();
    }
  }
}

module cell_ribs() {
  rw = 2.0;
  difference() {
    brect(cell_x0-0.2-rw, cell_y0-0.2-rw,
          cell_x0+cell_w+0.2+rw, cell_y0+cell_d+0.2+rw, floor_t, cell_t+0.6);
    // the pocket itself
    translate([0,0,-eps])
      brect(cell_x0-0.2, cell_y0-0.2, cell_x0+cell_w+0.2, cell_y0+cell_d+0.2,
            floor_t, cell_t+1.0);
    // lead exit + S-bend labyrinth: a yank loads printed ribs, never the tabs
    brect(cell_x0+4, cell_y0+cell_d-0.4, cell_x0+10, cell_y0+cell_d+4,
          floor_t, cell_t+1.0);
  }
  // the labyrinth's offset stub
  brect(cell_x0+7, cell_y0+cell_d+2.2, cell_x0+13, cell_y0+cell_d+4.2,
        floor_t, cell_t+0.6);
}

module duct() {
  // PROVISIONAL with the piezo. Collar seals to the board underside with a
  // foam ring — made by closing the case, same as the shield contact.
  difference() {
    union() {
      translate([bx(bz1[0])-bz_sz[0]/2-1.9, by(bz1[1])-bz_sz[1]/2-1.9, floor_t])
        cube([bz_sz[0]+3.8, bz_sz[1]+3.8, bay_h]);
      hull() {
        bcyl(bz1, 6.0, 4.0, floor_t);
        translate([vent_x-3, wall, floor_t]) cube([6, 3, 4.0]);
      }
    }
    // ID clears the 12 x 12 square body with 0.3 per side; the collar tops
    // out level with the board underside and seals to it with a foam ring,
    // so the acoustic seal is made by closing the case — the same event
    // that makes the shield contact.
    translate([bx(bz1[0])-bz_sz[0]/2-0.3, by(bz1[1])-bz_sz[1]/2-0.3, floor_t-eps])
      cube([bz_sz[0]+0.6, bz_sz[1]+0.6, bay_h]);
  }
}
module duct_bore()
  hull() {
    bcyl(bz1, 5.0, 3.6, floor_t+eps);
    translate([vent_x-2.5, wall-1, floor_t+eps]) cube([5, 4, 3.6]);
  }

module disconnect_cradles()
  for (p = [[cell_x0+16, cell_y0+cell_d+7], [rk_x-x_off+6, 61]])
    translate([bx(p[0]), by(p[1]), floor_t]) difference() {
      translate([-5,-3.5,0]) cube([10,7,4.5]);
      translate([-4,-2.5,1.2]) cube([8,5,5]);
    }

module floor_screws()
  for (p = holes4) {
    bcyl(p, screw_clear, floor_t+bay_h+board_t+1, -eps);
    translate([bx(p[0]),by(p[1]),-eps])
      cylinder(d1=csink_d, d2=screw_clear, h=csink_h);
  }

// ---- underside: relief marking, Birth Byte seat, feet ----------------
module under_marks() {
  // regulatory block. Debossed 0.4 -> its floor prints at 0.40 mm of
  // print height, so ONE filament swap at Z 0.40 colours every fixed
  // mark on the underside. Permanent, two colours deep, cannot rub off.
  translate([0,0,-eps]) reg_block();
  // Birth Byte plate seat — the one sticker on the product
  translate([bb_r[0], bb_r[1], -eps])
    cube([bb_r[2]-bb_r[0], bb_r[3]-bb_r[1], 0.4]);
  // foot seats
  for (p = feet) translate([p[0],p[1],-eps]) cylinder(d=foot_d, h=foot_h);
}

// Underside relief, extruding UPWARD into the floor. Two bugs lived here:
// the first cut ran 0.41 -> 0.01 mm BELOW z = 0 and removed no material at
// all (the whole regulatory marking was absent from the part while looking
// right in the source), and the second got the turn-over axis wrong.
// Settled: the underside type is MIRRORED IN X, which is what reads when a
// wide flat instrument is turned over about its NORTH-SOUTH axis — the
// natural way to flip a 107 x 79 object. The bottom-view render uses the
// matching camera (rot 0,180,0); the two must always agree.
// Depth 0.4 puts every floor at 0.40 mm of print height: one filament swap.
module ul(txt, x, y, cap, fnt, ratio)
  translate([x, y, -eps])
    linear_extrude(0.4+eps)
      text(txt, size=cap*ratio, font=fnt, halign="left", valign="baseline");

// Everything here is REQUIRED content, laid out at real size so the drawing
// proves it fits: CE >= 5 mm (RoHS denies the reduced-size option), the WEEE
// bin, manufacturer name and FULL postal address, model identifier. Only
// the serial is on an applied plate — the Birth Byte, next door.
// Laid out in ordinary left-to-right coordinates and mirrored ONCE, here.
// Mirroring each item's translate instead (the first cut) left the CE mark's
// two arcs opening the wrong way — it rendered as ")-)".
module reg_block() translate([W,0,0]) mirror([1,0,0]) reg_content();

module reg_content() {
  x  = reg_r[0] + 3;
  yt = reg_r[3] - 3;                      // top of the block, working down
  ce_mark  (x,      yt, 6.0);
  weee_mark(x+16.5, yt, 6.0);
  ul("KYBOS QREG-2000",           x+26,  yt-4.6, 2.60, "Audiowide", fs_audio);
  ul("DUAL-CHANNEL QUANTUM",      x, yt- 9.6, 1.55, "Michroma", fs_michr);
  ul("RANDOM EVENT GENERATOR",    x, yt-13.0, 1.55, "Michroma", fs_michr);
  ul("MODEL KYB-2000",            x, yt-17.4, 1.55, "Michroma", fs_michr);
  ul("5 V DC 500 mA - BLE 2.4 GHz 18.5 dBm EIRP",
                                  x, yt-20.8, 1.30, "Michroma", fs_michr);
  ul("<MANUFACTURER LEGAL NAME>", x, yt-25.2, 1.55, "Michroma", fs_michr);
  ul("<STREET AND NUMBER>",       x, yt-28.6, 1.55, "Michroma", fs_michr);
  ul("<POSTCODE> <CITY> - SPAIN", x, yt-32.0, 1.55, "Michroma", fs_michr);
}

// CE: geometric construction, drawn not typed (>= 5 mm is a RoHS floor)
module ce_mark(x,y,h) {
  r = h/2; t = h/6.5;
  translate([x+r, y-r, -eps]) linear_extrude(0.4+eps) {
    difference() { circle(r=r); circle(r=r-t);
                   translate([0,-r]) square([r+1, 2*r+2]); }
  }
  translate([x+r*3.2, y-r, -eps]) linear_extrude(0.4+eps) {
    difference() { circle(r=r); circle(r=r-t);
                   translate([0,-r]) square([r+1, 2*r+2]); }
    translate([0,-t/2]) square([r-t/2, t]);
  }
}
// WEEE crossed-out wheeled bin
module weee_mark(x,y,h) {
  w = h*0.62;
  translate([x, y-h, -eps]) linear_extrude(0.4+eps) {
    translate([w*0.10, h*0.22]) square([w*0.80, h*0.58]);
    translate([w*0.22, h*0.84]) square([w*0.56, h*0.10]);
    translate([w*0.24, h*0.06]) circle(d=h*0.16);
    translate([w*0.76, h*0.06]) circle(d=h*0.16);
    translate([-w*0.05, -h*0.10]) square([w*1.10, h*0.07]);
  }
}

// =====================================================================
// [9] TOP SHELL — the instrument: face, shield, pips, key, board
// =====================================================================
module top() {
  difference() {
    union() {
      difference() {
        intersection() { body(); translate([0,0,z_seam]) ex(H) ext_2d(0); }
        // hollow ONLY up to the face's inner plane. Extruding the full H
        // here (the first cut) deleted the entire face plate.
        translate([0,0,z_seam-eps])
          ex(z_face_in - z_seam + eps) cav_2d(0);
      }
      plug();
      face_furniture();
    }
    usb_cut();
    face_cuts();
  }
}

// registration plug: descends 2.0 into the base's cavity, 0.1 clearance.
// It is a registration feature, not a load path — the shells butt at the
// seam and the V-reveal swallows any mismatch.
module plug()
  difference() {
    translate([0,0,z_seam-2.0]) linear_extrude(2.4)
      difference() { cav_2d(0); cav_2d(0.8); }
    // the plug descends 2.0 below the seam and would otherwise sit inside
    // the rocker body (which reaches model y 69.2) and inside the wire
    // corridor. Notch it at both; 2 x 20 mm out of a 373 mm run.
    translate([rk_x - rk_bez[0]/2 - 1, wall-1, z_seam-2.1])
      cube([rk_bez[0]+2, 4, 3]);
    translate([corr_x0 - 1, wall-1, z_seam-2.1]) cube([22, 4, 3]);
  }

module face_furniture() {
  intersection() {
    translate([0,0,z_seam-2.0]) ex(H) cav_2d(-0.3);
    union() {
      // clamp pillars with heat-set inserts (screws come from BELOW)
      for (p = holes4)
        bcyl(p, pillar_od, z_face_in-z_board_top-pillar_short+0.4, z_board_top+pillar_short);
      // H5: board-only retention. Reachable only with the base off, which
      // is the point — the board stays married to the top shell.
      bcyl(H5, pillar_od, z_face_in-z_board_top-pillar_short+0.4, z_board_top+pillar_short);
      // non-metallic post over the reserved (70,20): the one support
      // permitted inside the 44.88 mm no-fastener run round the chamfer
      bcyl(post_nm, 4.0, z_face_in-z_board_top-pillar_short+0.4, z_board_top+pillar_short);
      // shield ground pillars -> 3.0 mm FoF pads -> TP8 / TP9
      for (p = [tp8,tp9]) bcyl(p, 5.0, z_face_in-(z_board_top+1.5)+0.4, z_board_top+1.5);
      // keycap guide skirt
      // 1.6 mm of guide, not 2.4: at 2.4 the skirt reached z 17.75 and
      // fouled the mated JST plug at J4, whose top is 17.90.
      translate([bx(sw3[0]), by(sw3[1]), z_face_in-1.6]) linear_extrude(2.0)
        difference() {
          square([cap_sz[0]+2*cap_gap+2.4, cap_sz[1]+2*cap_gap+2.4], center=true);
          square([cap_sz[0]+2*cap_gap,     cap_sz[1]+2*cap_gap],     center=true);
        }
      // two capture hooks so the board does not fall out of the top shell
      // when the base is lifted off. They are RIBS OFF THE CAVITY WALL —
      // the first cut left them floating in mid-air, attached to nothing.
      for (yy=[20,50])
        translate([wall-0.5, by(yy)-4, z_board_top])
          cube([bx(1.2)-wall+0.5, 8, 1.2]);  // reaches board x 1.2 only —
                       // just inside the 1.5 mm inset of the parts blanket
      // Two snap bumps across the seam in the NE. That corner carries no
      // fastener and can carry none: the board perimeter from (65.95, 0)
      // round the chamfer to (96.00, 30.05) is 44.88 mm of no-metal run.
      // These are bumps ON THE PLUG WALL (they floated free in the first
      // cut), non-metallic, and the nearest is 19.1 mm from the radiator.
      for (p=[[bx(80), D-wall-0.5],[W-wall-0.5, by(14)]])
        translate([p[0], p[1], z_seam-1.9]) cylinder(d=2.6, h=1.5);
    }
  }
}

// SECONDARY RETENTION. The bezel (15.00 x 10.50 over a 13.65 x 9.05
// cut-out) already stops the switch leaving through the wall; the failure
// mode a marginal snap actually has is the switch being pushed IN. This
// buttress stands 0.2 mm behind the body's rear face and takes that load.
//
// It rises from the BASE, not from the top shell: at the rocker's x there
// is board between the face and the switch, so nothing can descend to it.
// And it lives in z 1.60-4.40 — the clear band BELOW the terminals, which
// occupy z 4.55-8.25 across the full 13.20 mm of the body's width and
// leave no lateral room at all (body 13.70 vs terminals 13.20).
//
// Captivity, all four ways: bezel out, buttress in, notch floor down,
// and the top shell's own wall closing the notch from above — that last
// one armed by closing the case.
module rocker_stop() {
  y_rear = rk_body_d;                       // 10.20, body rear face
  translate([rk_x - 5, y_rear + 0.2, floor_t])
    cube([10, 1.6, 2.80]);
}

module face_cuts() {
  // five pip apertures — the die is the five pips and nothing else.
  // No plateau, no outline square, no bonded insert, no light guides.
  for (p = pips) bcyl(p, pip_d, face_t+2, z_face_in-1);
  // translucent tile pocket on the INNER face (web sits behind the skin)
  translate([0,0,z_face_in-eps]) linear_extrude(tile_web+eps) tile_web_2d();
  // collapse key aperture
  translate([bx(sw3[0]), by(sw3[1]), z_face_in-1])
    linear_extrude(face_t+2)
      square([cap_sz[0]+2*cap_gap, cap_sz[1]+2*cap_gap], center=true);
  // shield foil seating outline, 0.2 deboss on the inner face
  translate([0,0,z_face_in-eps]) linear_extrude(0.2+eps)
    difference() {
      translate([bx(foil[0])-0.6, by(foil[1])-0.6])
        square([foil[2]-foil[0]+1.2, foil[3]-foil[1]+1.2]);
      translate([bx(foil[0]), by(foil[1])])
        square([foil[2]-foil[0], foil[3]-foil[1]]);
    }
  // interior legend: the antenna keep-out, annotated so nobody
  // optimises it away (REVB-INTERFACE 6.4 asks for exactly this)
  translate([bx(72), by(10), z_face_in-eps]) rotate([0,0,-45])
    linear_extrude(0.4+eps)
      text("NO METAL - ANTENNA", size=2.6, font="Michroma", valign="center");
  // insert bores, from the pillars' free ends
  for (p = concat(holes4,[H5]))
    bcyl(p, insert_hole, insert_depth, z_board_top+pillar_short-eps);
  face_type();
}

module fcut(depth) translate([0,0,H-depth]) ex(depth+eps) children();
module ft(txt, x, y, cap, fnt, ratio)
  translate([x,y]) text(txt, size=cap*ratio, font=fnt,
                        halign="left", valign="baseline");

// The type, as geometry. Called twice: once as a cut (the deboss) and once
// as an ink layer for the renders, because the product's colour comes from
// a filament swap at Z 0.60 and a single-colour render cannot show it.
module type_cyan() offset(r=type_fat) {
    ft("KYBOS",     nm_x, bl_kyb, cap_kyb, "Audiowide", fs_audio);
    ft("QREG-2000", nm_x, bl_qrg, cap_qrg, "Audiowide", fs_audio);
}
module type_dark() offset(r=type_fat)
  ft("ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ", nm_x, bl_grk, cap_grk, "Jura", fs_jura);

module face_type() {
  fcut(cut_cyan) type_cyan();
  fcut(cut_dark) type_dark();
}

// render-only: the swapped filament sitting in the deboss floors, so a
// picture can show a colour that in reality comes from a pause at Z 0.60
module face_ink() {
  color("#4FC3E0") translate([0,0,H-cut_cyan]) ex(cut_cyan-0.12) type_cyan();
  color("#0a0a0c") translate([0,0,H-cut_dark]) ex(cut_dark-0.08) type_dark();
}
// render-only: the swapped filament in the marking floors. The foot seats
// and the Birth Byte outline are recesses, not marks — they stay body colour.
module under_ink()
  color(under_scheme == "white" ? "#101014" : "#4FC3E0")
    translate([0,0,0.06]) intersection() {
      reg_block();
      translate([-1,-1,0]) cube([W+2, D+2, 0.28]);
    }

module tile_web_2d()
  union() {
    hull() { translate([bx(pips[0][0]),by(pips[0][1])]) circle(d=tile_arm);
             translate([bx(pips[4][0]),by(pips[4][1])]) circle(d=tile_arm); }
    hull() { translate([bx(pips[1][0]),by(pips[1][1])]) circle(d=tile_arm);
             translate([bx(pips[3][0]),by(pips[3][1])]) circle(d=tile_arm); }
  }

// =====================================================================
// [10] Small parts
// =====================================================================
module cap() {
  // A top-hat keycap: the face overhangs its aperture by 0.65 mm all round,
  // so the 0.35 mm sliding gap is covered instead of being a visible slot.
  // That also deletes the retention flange rev A needed — a cap wider than
  // its hole cannot fall through, and it lifts off from outside for service.
  fw = cap_sz[0] + 2*cap_gap + 1.3;        // 22.0
  fd = cap_sz[1] + 2*cap_gap + 1.3;        // 20.0
  translate([bx(sw3[0]), by(sw3[1]), 0]) {
    difference() {
      hull() {
        translate([0,0,H-face_t]) linear_extrude(eps)
          square([fw, fd], center=true);
        translate([0,0,H+cap_prd-eps]) linear_extrude(eps)
          square([fw-2*cap_prd, fd-2*cap_prd], center=true);
      }
      translate([0,0,H+cap_prd+8.4]) sphere(r=8.75);   // shallow dish
    }
    // skirt through the aperture, 0.35 per side
    translate([0,0,z_face_in]) linear_extrude(face_t+eps)
      square([cap_sz[0], cap_sz[1]], center=true);
    // Kailh Choc v1 stem socket
    difference() {
      translate([0,0,z_board_top+3.0])
        linear_extrude(z_face_in-(z_board_top+3.0)+eps)
          square([6.5,5.0], center=true);
      translate([-1.55,-0.65, z_board_top+2.9]) cube([3.1,1.3,5]);
      translate([-0.65,-1.55, z_board_top+2.9]) cube([1.3,3.1,5]);
    }
  }
}

module tile() {   // translucent quincunx — the only translucent part
  translate([0,0,z_face_in]) linear_extrude(tile_web) tile_web_2d();
  for (p = pips) bcyl(p, pip_d-0.15, face_t, z_face_in-eps);
}

module gauge() {  // go / no-go plug gauge for the rocker cut-out (a tool)
  translate([-30,-20,0]) {
    cube([rk_cut[0], rk_cut[1], 6]);                    // GO
    translate([0,0,6]) cube([rk_cut[0]+6, rk_cut[1]+6, 3]);
    translate([25,0,0]) cube([rk_cut[0]+0.10, rk_cut[1]+0.10, 6]); // NO-GO
    translate([25,0,6]) cube([rk_cut[0]+6, rk_cut[1]+6, 3]);
  }
}

// =====================================================================
// [11] Occupants
// The generated half comes from the board file. The wall-mounted half
// CANNOT: gen_occupants.py reads footprints, and a switch screwed to a
// wall is not a footprint. Rev A's two rocker defects had to be found by
// hand on a physical build for exactly this reason. Declared below, by
// hand, from the datasheet cited in [3] — and therefore ABLE TO DRIFT,
// which is disclosed in docs/EU-COMPLIANCE.md 4.5.
// =====================================================================
include <occupants.scad>

module occ_board()
  translate([0,0,z_board_bot]) linear_extrude(board_t) board_2d();

// U1's generated occupant is the BOUNDING BOX of a part rotated 45 degrees,
// so it overstates the module by up to 3.6 mm on the diagonal — enough to
// paint the reserved support post at (70,20) as a collision, when the
// interface doc measures 3.04 mm of real clearance to the module body.
// Drawn here as the true rotated square plus the radiator quad instead.
// Worth carrying back into gen_occupants.py: any non-cardinal rotation has
// this problem, and U1 is the only 315-degree part on the board.
u1_c    = [79.288, 16.712];        // REVB-INTERFACE 2, FROZEN
u1_side = 17.25/sqrt(2);           // 12.198, the square before rotation
radiator = [[78.58,8.09],[87.91,17.42],[91.84,13.49],[82.51,4.16]];
module occ_u1() {
  translate([bx(u1_c[0]), by(u1_c[1]), z_board_top]) rotate([0,0,45])
    linear_extrude(2.6) square([u1_side, u1_side], center=true);
  translate([0,0,z_board_top]) linear_extrude(1.0)
    polygon([for (p = radiator) [bx(p[0]), by(p[1])]]);
}

module occ_components() {
  occ_u1();
  for (o = OCC_TOP) if (o[0] != "U1")
    translate([bx(o[1]), by(o[4]), z_board_top])
      cube([o[3]-o[1], o[4]-o[2], o[5]]);
  for (o = OCC_BOT)
    translate([bx(o[1]), by(o[4]), z_board_bot-o[5]])
      cube([o[3]-o[1], o[4]-o[2], o[5]]);
  // 2.0 mm everything-else blanket, minus the documented-bare zones
  difference() {
    translate([0,0,z_board_top]) linear_extrude(2.0)
      offset(r=-1.5) board_2d();
    for (p = concat(holes4,[H5,post_nm])) bcyl(p, boss_od+0.6, 6, z_board_top-1);
    for (p = [tp8,tp9])  bcyl(p, 6.0, 6, z_board_top-1);
    for (p = pips)       bcyl(p, 5.0, 6, z_board_top-1);
    translate([bx(sw3[0]),by(sw3[1]),z_board_top-1])
      cube([17,17,6], center=false);
  }
}

// The keycap's stem socket necessarily interpenetrates the switch it rides
// on. Rev A hid the same fact by shortening SW3's occupant; this is the
// explicit version — a designed interference, subtracted BY NAME so it is
// visible in the source rather than fudged into a height.
module stem_clearance()
  translate([bx(sw3[0])-4.5, by(sw3[1])-3.5, z_board_top+2.5])
    cube([9.0, 7.0, 8.0]);

// BZ1 hangs below the board and the generator's blanket is top-side only.
module occ_piezo()
  translate([bx(bz1[0])-bz_sz[0]/2, by(bz1[1])-bz_sz[1]/2, z_board_bot-bz_sz[2]])
    cube(bz_sz);

module occ_cell() {
  translate([bx(cell_x0), by(cell_y0+cell_d), floor_t])
    cube([cell_w, cell_d, cell_t]);
  // thermal gap pad over RT1, compressed by the cell. 2.5 -> 1.75 at a
  // nominal 8.0 cell (30 %); still in contact from 7.7 to 8.3.
  translate([bx(rt1[0])-5, by(rt1[1])-5, z_board_bot-pad_t])
    cube([10,10,pad_t]);
}

// --- the rocker, from docs/datasheets/RS601HL-rocker.pdf --------------
module occ_rocker() {
  cx = rk_x;
  cz = (rk_z0 + rk_z1)/2;
  translate([cx, 0, cz]) {
    translate([-rk_bez[0]/2, -rk_bez_t, -rk_bez[1]/2])
      cube([rk_bez[0], rk_bez_t, rk_bez[1]]);                 // bezel
    translate([-rk_body[0]/2, 0, -rk_body[1]/2])
      cube([rk_body[0], rk_body_d, rk_body[1]]);              // body
    for (i=[-1,0,1])                                          // 3 terminals
      translate([i*rk_term_pitch - rk_term[0]/2, rk_body_d, -rk_term[1]/2])
        cube([rk_term[0], rk_term_l, rk_term[1]]);
    for (i=[-1,1])                     // soldered lead + heatshrink
      translate([i*rk_term_pitch, rk_body_d, 0])
        rotate([90,0,0]) cylinder(d=3.2, h=rk_term_l);
  }
}

// --- the wire run, modelled as a corridor that MUST BE EMPTY ----------
// Not as a drawn path. Nobody dresses two wires to a nominal curve.
// J4 follows the rocker: it is a 2-pin wire header and the board is not
// frozen. In the as-built configuration it stays at (68, 60.5).
j4     = sw3_prop ? [rk_x - x_off - 4, 60.5] : j4_built;
// The corridor lives in the south raceway — the 7.9 mm band between the
// board's south edge and the inner wall, where no board exists — and
// straddles the board plane, because that is where the pair has to climb.
corr_x0 = bx(j4[0]) - 4;
module occ_wire_corridor()
  translate([corr_x0, wall+0.05, z_board_bot - 2.0])
    cube([20, by(board_d) - wall - 0.05, 6]);

module occ_all() { occ_board(); occ_components(); occ_cell(); occ_rocker();
                   occ_piezo(); occ_wire_corridor(); }
module ghosts()  { %occ_board(); %occ_components(); %occ_cell();
                   %occ_rocker(); %occ_piezo(); %occ_wire_corridor(); }

// =====================================================================
// [12] Gates
// =====================================================================
module shells() { base(); top(); cap(); tile(); }
module fitcheck() difference() {
  intersection() { shells(); occ_all(); }
  stem_clearance();
}
module internal() intersection() {
  union() { occ_board(); occ_components(); occ_cell(); occ_piezo(); }
  union() { occ_rocker(); occ_wire_corridor(); }
}
module minclear() intersection() { shells(); minkowski() {
    occ_all(); sphere(r=clear_margin, $fn=8); } }

// =====================================================================
// [13] Output
// =====================================================================
module plate() {
  base();
  translate([0, D+8, 0]) top_print();
  translate([W+8, 0, 0]) { cap(); tile(); gauge(); }
}
module top_print() translate([0,0,H]) rotate([180,0,0]) top();

module exploded() {
  base();
  translate([0,0, 26]) top();
  translate([0,0, 14]) { color("#2b6d7a") occ_board();
                         color("#555") occ_components(); }
  translate([0,0,  4]) color("#7a7a80") occ_cell();
  translate([0,0, 40]) color("#111") cap();
  translate([0,0, 34]) color("#cfe9f2") tile();
  color("#222") occ_rocker();
}

module section() intersection() {
  union() { color("#1b1b1e") base(); color("#1b1b1e") top();
            color("#333") occ_rocker(); color("#2b6d7a") occ_board(); }
  translate([rk_x-1.5, -1, -1]) cube([3.0, D+2, H+2]);
}

module assembly() {
  color(under_scheme == "white" ? "#e9ecec" : "#1b1b1e") base();
  color("#1b1b1e") top();
  face_ink();
  color("#111")    cap();
  color("#cfe9f2", 0.85) tile();
  color("#222")    occ_rocker();
  ghosts();
}

// NOTE: "base" is the PRINTABLE part and must contain nothing but geometry.
// "base_lit" adds the render-only ink layer — exporting that to STL shipped
// 172 loose glyph solids sitting in the marking recesses.
if      (part == "base")      base();
else if (part == "base_lit") { color(under_scheme=="white" ? "#e9ecec":"#1b1b1e")
                               base(); under_ink(); }
else if (part == "top")       top();
else if (part == "top_print") top_print();
else if (part == "cap")       cap();
else if (part == "tile")      tile();
else if (part == "gauge")     gauge();
else if (part == "plate")     plate();
else if (part == "exploded")  exploded();
else if (part == "section")   section();
else if (part == "fitcheck")  fitcheck();
else if (part == "internal")  internal();
else if (part == "minclear")  minclear();
else                          assembly();
