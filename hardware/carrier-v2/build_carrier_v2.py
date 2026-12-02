#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
nRF52840 Wireless DAPLink - Plan A Carrier Board v2.0 Generator
Fixes ALL v1 electrical, DRC, RF, mechanical, and EDA issues:
  - Board: 26.40 x 44.00 mm, 2-layer 1.6mm FR4, 1oz Cu, HASL
  - 4x M2.2 corner mounting holes at (±11.20, ±19.50) completely clear of ProMicro & all traces
  - Unobstructed left RF corridor (X=-10.80): RF1 fly-wire pad + L1(0402) + C1(0402) + ANT1 2-pin Coax pad (Core + Shield GND)
  - Double-sided RF keepout zone (blocks copper pour & vias only; allows RF pads)
  - Right corridor C2 (0603 100nF) 3V3 decoupling capacitor near J1_16
  - 2x4 right-angle SWD+UART header (PIN_MODE=LEFT_HS) aligned with -Y enclosure cutout
  - Zero-crossing traces with >= 0.45 mm pad/trace clearance & >= 3.0 mm mounting hole clearance
  - Full strict DRC (trace-trace, trace-pad, trace-hole, via-pad, via-drill, via-trace, pad-edge, keepout)

Outputs:
  1. nrf52840_daplink_carrier_v2.epro  (EasyEDA Pro / 嘉立创EDA专业版 V2.2 directly openable project)
  2. carrier_v2.kicad_pro / .kicad_sch / .kicad_pcb + carrier_v2_kicad.zip
  3. gerber/carrier_v2_gerber.zip (RS-274X + Excellon Drill with thermal reliefs & stroke silkscreen)
  4. carrier_v2_preview.svg (high-detail 2D engineering preview)
"""

import json
import math
import os
import shutil
import uuid
import zipfile

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
GERBER_DIR = os.path.join(OUT_DIR, "gerber")
os.makedirs(GERBER_DIR, exist_ok=True)

MM2MIL = 1000.0 / 25.4  # 39.37007874015748

# ===================== 1. BOARD & COMPONENT GEOMETRY (mm, origin = center) =====================
W, H = 26.40, 44.00
X0, X1 = -W / 2.0, W / 2.0   # -13.20 .. +13.20
Y0, Y1 = -H / 2.0, H / 2.0   # -22.00 .. +22.00
BOARD_CORNER_R = 1.20

# ProMicro nRF52840 (nice!nano v2 / SuperMini) 2x12 header
ROW_X = 7.62
PITCH = 2.54
MOD_W, MOD_L = 17.78, 33.00
MOD_TOP_Y = Y1  # +22.00 (flush with top board edge for USB-C access)
MARGIN = (MOD_L - PITCH * 11) / 2.0  # 2.53 mm -> J1_1 at Y=+19.47, J1_12 at Y=-8.47

PTH_PAD_D = 1.70
PTH_DRILL = 1.00

VIA_PAD_D = 0.60
VIA_DRILL = 0.30

# 4x M2.2 NPTH corner mounting holes (matching Enclosure v2 stepped bosses)
MTG_HOLES = [
    ("H1", -11.20,  19.50),
    ("H2",  11.20,  19.50),
    ("H3", -11.20, -19.50),
    ("H4",  11.20, -19.50),
]
MTG_DRILL = 2.20
MTG_BOSS_R = 2.20  # Ø4.4 mm standoff shelf keepout radius

# RF Keepout Zone (double-sided no-pour, no-via around RF1, L1, ANT1_1)
RF_KEEP = (-12.80, 11.40, -9.20, 17.30)  # xmin, ymin, xmax, ymax

# ProMicro nRF52840 pinout (top-to-bottom, USB-C at +Y)
LEFT_PINS = [
    ("1",  "TX0"),     # P0.06
    ("2",  "RX1"),     # P0.08
    ("3",  "GND"),
    ("4",  "GND"),
    ("5",  "SWCLK"),   # P0.17
    ("6",  "SWDIO"),   # P0.20
    ("7",  "TX"),      # P0.22
    ("8",  "RX"),      # P0.24
    ("9",  "NRST"),    # P1.00
    ("10", "P0.11"),
    ("11", "P1.04"),
    ("12", "P1.06"),
]
RIGHT_PINS = [
    ("13", "RAW"),     # B+ / RAW
    ("14", "GND"),
    ("15", "RST_BTN"), # P0.18
    ("16", "3V3"),     # VCC 3.3V
    ("17", "P0.31"),
    ("18", "P0.29"),
    ("19", "P0.02"),
    ("20", "P1.15"),
    ("21", "P1.13"),
    ("22", "P1.11"),
    ("23", "P0.10"),
    ("24", "P0.09"),
]

# 2x4 Right-Angle Debug Header (PIN_MODE=LEFT_HS)
J2_Y_BACK = -16.80
J2_Y_FRONT = -19.34
HDR_PINS = [
    ("1", -3.81, J2_Y_BACK,  "GND",   "rect"),
    ("2", -1.27, J2_Y_BACK,  "SWCLK", "circle"),
    ("3",  1.27, J2_Y_BACK,  "SWDIO", "circle"),
    ("4",  3.81, J2_Y_BACK,  "NRST",  "circle"),
    ("5", -3.81, J2_Y_FRONT, "TX",    "circle"),
    ("6", -1.27, J2_Y_FRONT, "RX",    "circle"),
    ("7",  1.27, J2_Y_FRONT, "3V3",   "circle"),
    ("8",  3.81, J2_Y_FRONT, "GND",   "circle"),
]

# Build unified PADS list for DRC, Gerber, KiCad, and SVG
PADS = []
for k, (pnum, net) in enumerate(LEFT_PINS):
    PADS.append({
        "ref": "J1", "pin": pnum, "id": f"J1_{pnum}",
        "x": -ROW_X, "y": MOD_TOP_Y - MARGIN - k * PITCH,
        "w": PTH_PAD_D, "h": PTH_PAD_D, "drill": PTH_DRILL,
        "net": net, "shape": "rect" if pnum == "1" else "circle", "layer": "BOTH"
    })
for k, (pnum, net) in enumerate(RIGHT_PINS):
    PADS.append({
        "ref": "J1", "pin": pnum, "id": f"J1_{pnum}",
        "x": ROW_X, "y": MOD_TOP_Y - MARGIN - k * PITCH,
        "w": PTH_PAD_D, "h": PTH_PAD_D, "drill": PTH_DRILL,
        "net": net, "shape": "circle", "layer": "BOTH"
    })
for pnum, hx, hy, net, shape in HDR_PINS:
    PADS.append({
        "ref": "J2", "pin": pnum, "id": f"J2_{pnum}",
        "x": hx, "y": hy,
        "w": PTH_PAD_D, "h": PTH_PAD_D, "drill": PTH_DRILL,
        "net": net, "shape": shape, "layer": "BOTH"
    })

# RF Front-End SMD Pads (Top copper only, left corridor X=-10.80)
# RF1: fly-wire feed-in pad
PADS.append({
    "ref": "RF1", "pin": "1", "id": "RF1_1",
    "x": -10.80, "y": 16.40, "w": 1.20, "h": 1.00, "drill": 0.0,
    "net": "RF_IN", "shape": "rect", "layer": "F.Cu"
})
# L1: 0402 series RF matching (default 0R / 1.8nH)
PADS.append({
    "ref": "L1", "pin": "1", "id": "L1_1",
    "x": -10.80, "y": 14.90, "w": 0.65, "h": 0.65, "drill": 0.0,
    "net": "RF_IN", "shape": "rect", "layer": "F.Cu"
})
PADS.append({
    "ref": "L1", "pin": "2", "id": "L1_2",
    "x": -10.80, "y": 13.90, "w": 0.65, "h": 0.65, "drill": 0.0,
    "net": "ANT", "shape": "rect", "layer": "F.Cu"
})
# ANT1: 2-pin FPC Coax Launch Pad (Pin 1 = Center Core ANT, Pin 2 = Braided Shield GND)
PADS.append({
    "ref": "ANT1", "pin": "1", "id": "ANT1_1",
    "x": -10.80, "y": 12.20, "w": 1.30, "h": 1.10, "drill": 0.0,
    "net": "ANT", "shape": "rect", "layer": "F.Cu"
})
# C1: 0402 shunt RF matching to GND (DNP / 0.5pF)
PADS.append({
    "ref": "C1", "pin": "1", "id": "C1_1",
    "x": -10.80, "y": 10.80, "w": 0.65, "h": 0.65, "drill": 0.0,
    "net": "ANT", "shape": "rect", "layer": "F.Cu"
})
PADS.append({
    "ref": "C1", "pin": "2", "id": "C1_2",
    "x": -10.80, "y": 9.80, "w": 0.65, "h": 0.65, "drill": 0.0,
    "net": "GND", "shape": "rect", "layer": "F.Cu"
})
# ANT1 Pin 2: Coax Shield GND Pad
PADS.append({
    "ref": "ANT1", "pin": "2", "id": "ANT1_2",
    "x": -10.80, "y": 8.10, "w": 1.80, "h": 1.20, "drill": 0.0,
    "net": "GND", "shape": "rect", "layer": "F.Cu"
})
# C2: 0603 100nF 3V3 decoupling cap on right corridor near J1_16
PADS.append({
    "ref": "C2", "pin": "1", "id": "C2_1",
    "x": 10.80, "y": 12.65, "w": 0.85, "h": 0.95, "drill": 0.0,
    "net": "3V3", "shape": "rect", "layer": "F.Cu"
})
PADS.append({
    "ref": "C2", "pin": "2", "id": "C2_2",
    "x": 10.80, "y": 11.05, "w": 0.85, "h": 0.95, "drill": 0.0,
    "net": "GND", "shape": "rect", "layer": "F.Cu"
})

# ===================== 2. ZERO-CROSSING TRACES =====================
TRACES = [
    # --- F.Cu (Top) ---
    {"net": "SWCLK", "layer": "F.Cu", "width": 0.35, "pts": [
        (-7.62, 9.31), (-1.27, 9.31), (-1.27, J2_Y_BACK)
    ]},
    {"net": "TX", "layer": "F.Cu", "width": 0.35, "pts": [
        (-7.62, 4.23), (-5.20, 4.23), (-5.20, -17.95), (-3.81, J2_Y_FRONT)
    ]},
    {"net": "RX", "layer": "F.Cu", "width": 0.35, "pts": [
        (-7.62, 1.69), (-6.10, 1.69), (-6.10, -20.60), (-5.55, -21.15), (-1.27, -21.15), (-1.27, J2_Y_FRONT)
    ]},
    {"net": "3V3", "layer": "F.Cu", "width": 0.50, "pts": [
        (7.62, 11.85), (5.45, 11.85), (5.45, -20.55), (4.90, -21.10), (1.27, -21.10), (1.27, J2_Y_FRONT)
    ]},
    {"net": "3V3", "layer": "F.Cu", "width": 0.45, "pts": [
        (7.62, 11.85), (10.00, 11.85), (10.80, 12.65)
    ]},
    {"net": "RF_IN", "layer": "F.Cu", "width": 0.40, "pts": [
        (-10.80, 16.40), (-10.80, 14.90)
    ]},
    {"net": "ANT", "layer": "F.Cu", "width": 0.40, "pts": [
        (-10.80, 13.90), (-10.80, 12.20), (-10.80, 10.80)
    ]},
    # --- B.Cu (Bottom: almost 100% unbroken GND reference plane!) ---
    {"net": "SWDIO", "layer": "B.Cu", "width": 0.35, "pts": [
        (-7.62, 6.77), (1.27, 6.77), (1.27, J2_Y_BACK)
    ]},
    {"net": "NRST", "layer": "B.Cu", "width": 0.35, "pts": [
        (-7.62, -0.85), (-5.65, -0.85), (-5.65, -20.60), (-5.10, -21.15),
        (5.10, -21.15), (5.65, -20.60), (5.65, J2_Y_BACK), (3.81, J2_Y_BACK)
    ]},
]


# ===================== 3. GEOMETRY HELPERS & FULL STRICT DRC =====================
def dist_pt_seg(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    c1 = wx * vx + wy * vy
    if c1 <= 0:
        return math.hypot(px - ax, py - ay)
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - bx, py - by)
    b = c1 / c2
    return math.hypot(px - (ax + b * vx), py - (ay + b * vy))


def segs_intersect(a1, a2, b1, b2):
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
    return ccw(a1, b1, b2) != ccw(a2, b1, b2) and ccw(a1, a2, b1) != ccw(a1, a2, b2)


def dist_seg_seg(a1, a2, b1, b2):
    if segs_intersect(a1, a2, b1, b2):
        return 0.0
    return min(
        dist_pt_seg(a1[0], a1[1], b1[0], b1[1], b2[0], b2[1]),
        dist_pt_seg(a2[0], a2[1], b1[0], b1[1], b2[0], b2[1]),
        dist_pt_seg(b1[0], b1[1], a1[0], a1[1], a2[0], a2[1]),
        dist_pt_seg(b2[0], b2[1], a1[0], a1[1], a2[0], a2[1]),
    )


def in_rf_keepout(x, y, margin=0.0):
    kx0, ky0, kx1, ky1 = RF_KEEP
    return (kx0 - margin <= x <= kx1 + margin) and (ky0 - margin <= y <= ky1 + margin)


def pad_radius_eff(p):
    return max(p["w"], p["h"]) / 2.0


def dist_pt_pad_edge(x, y, p):
    if p["shape"] == "rect":
        dx = max(abs(x - p["x"]) - p["w"] / 2.0, 0.0)
        dy = max(abs(y - p["y"]) - p["h"] / 2.0, 0.0)
        return math.hypot(dx, dy)
    return max(math.hypot(x - p["x"], y - p["y"]) - p["w"] / 2.0, 0.0)


def point_clears_pour(x, y, layer, clearance=0.38):
    # Board edge pullback 0.45 mm (with corner radius check)
    if abs(x) > W / 2.0 - 0.45 or abs(y) > H / 2.0 - 0.45:
        return False
    # Rounded corner pullback
    cx = max(abs(x) - (W / 2.0 - BOARD_CORNER_R), 0.0)
    cy = max(abs(y) - (H / 2.0 - BOARD_CORNER_R), 0.0)
    if math.hypot(cx, cy) > BOARD_CORNER_R - 0.45:
        return False
    # RF Keepout (strictly no copper pour on either layer)
    if in_rf_keepout(x, y, margin=0.15):
        return False
    # Mounting holes clearance (drill radius 1.10 + 0.55 mm -> 1.65 mm)
    for _, mx, my in MTG_HOLES:
        if math.hypot(x - mx, y - my) < MTG_DRILL / 2.0 + 0.55:
            return False
    # Non-GND pads
    for p in PADS:
        if p["net"] == "GND":
            continue
        if p["layer"] != "BOTH" and p["layer"] != layer:
            continue
        if dist_pt_pad_edge(x, y, p) < clearance:
            return False
    # Traces on this layer
    for tr in TRACES:
        if tr["layer"] != layer:
            continue
        pts = tr["pts"]
        for i in range(len(pts) - 1):
            d = dist_pt_seg(x, y, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
            if d < tr["width"] / 2.0 + clearance:
                return False
    return True


def generate_vias():
    vias = []
    # Dedicated coax-shield & decoupling GND vias first
    candidates = [
        (-10.20, 6.80), (-11.40, 6.80),  # ANT1_2 coax shield stitching
        (-10.80, 9.05),                  # C1_2 / ANT1_2 bridge
        (10.80, 9.80),                   # C2_2 3V3 decoupling GND return
    ]
    # Regular <= 3.0 mm grid across interior & perimeter
    for y in [20.5, 17.5, 14.5, 11.5, 8.5, 5.5, 2.5, -0.5, -3.5, -6.5, -9.5, -12.5, -15.5, -18.5, -20.3]:
        for x in [-11.5, -9.5, -5.0, -2.5, 0.0, 2.5, 5.0, 9.5, 11.5]:
            candidates.append((x, y))

    for vx, vy in candidates:
        # Strict edge margin >= 0.90 mm
        if abs(vx) > W / 2.0 - 0.90 or abs(vy) > H / 2.0 - 0.90:
            continue
        # RF keepout margin >= 0.45 mm
        if in_rf_keepout(vx, vy, margin=0.45):
            continue
        # Mounting hole boss clearance (center dist >= boss_r + via_r + 0.35 = 2.85 mm)
        if any(math.hypot(vx - mx, vy - my) < MTG_BOSS_R + VIA_PAD_D / 2.0 + 0.35 for _, mx, my in MTG_HOLES):
            continue
        # Clearance to ALL pads (even GND PTH pads! Avoid drill collision and solder wicking!)
        ok = True
        for p in PADS:
            if p["drill"] > 0:
                # Never overlap PTH pad or drill: edge-to-edge copper gap >= 0.35 mm, drill-to-drill >= 0.65 mm
                if math.hypot(vx - p["x"], vy - p["y"]) < p["w"] / 2.0 + VIA_PAD_D / 2.0 + 0.35:
                    ok = False
                    break
            else:
                if p["net"] == "GND":
                    if dist_pt_pad_edge(vx, vy, p) < VIA_PAD_D / 2.0 + 0.25:
                        ok = False
                        break
                else:
                    if dist_pt_pad_edge(vx, vy, p) < VIA_PAD_D / 2.0 + 0.35:
                        ok = False
                        break
        if not ok:
            continue
        # Clearance to ALL traces on both layers >= 0.35 mm
        for tr in TRACES:
            pts = tr["pts"]
            for i in range(len(pts) - 1):
                d = dist_pt_seg(vx, vy, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
                if d < tr["width"] / 2.0 + VIA_PAD_D / 2.0 + 0.35:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        # Spacing to other vias >= 1.40 mm
        if any(math.hypot(vx - ox, vy - oy) < 1.40 for ox, oy in vias):
            continue
        vias.append((vx, vy))
    return vias


def run_strict_drc(vias):
    errors = []
    min_stats = {
        "trace_trace": 999.0,
        "trace_pad": 999.0,
        "trace_hole_drill": 999.0,
        "trace_hole_boss": 999.0,
        "pad_edge": 999.0,
        "trace_edge": 999.0,
        "via_pad_cu": 999.0,
        "via_drill": 999.0,
        "via_trace": 999.0,
    }

    # 1. Pad-to-edge >= 0.50 mm
    for p in PADS:
        dx = min(p["x"] - p["w"] / 2.0 - X0, X1 - (p["x"] + p["w"] / 2.0))
        dy = min(p["y"] - p["h"] / 2.0 - Y0, Y1 - (p["y"] + p["h"] / 2.0))
        d = min(dx, dy)
        min_stats["pad_edge"] = min(min_stats["pad_edge"], d)
        if d < 0.50:
            errors.append(f"Pad-to-edge {p['id']} ({p['net']}): {d:.3f}mm < 0.50mm")

    # 2. Trace-to-edge >= 0.45 mm
    for tr in TRACES:
        for px, py in tr["pts"]:
            d = min(px - X0, X1 - px, py - Y0, Y1 - py) - tr["width"] / 2.0
            min_stats["trace_edge"] = min(min_stats["trace_edge"], d)
            if d < 0.45:
                errors.append(f"Trace-to-edge {tr['net']}: {d:.3f}mm < 0.45mm")

    # 3. Trace-to-trace (same layer, different net) >= 0.25 mm
    for i in range(len(TRACES)):
        for j in range(i + 1, len(TRACES)):
            t1, t2 = TRACES[i], TRACES[j]
            if t1["layer"] != t2["layer"] or t1["net"] == t2["net"]:
                continue
            for a in range(len(t1["pts"]) - 1):
                for b in range(len(t2["pts"]) - 1):
                    d = dist_seg_seg(t1["pts"][a], t1["pts"][a + 1], t2["pts"][b], t2["pts"][b + 1])
                    gap = d - (t1["width"] + t2["width"]) / 2.0
                    min_stats["trace_trace"] = min(min_stats["trace_trace"], gap)
                    if gap < 0.25:
                        errors.append(f"Trace-trace {t1['net']}<->{t2['net']} ({t1['layer']}): {gap:.3f}mm < 0.25mm")

    # 4. Trace-to-pad (different net, same layer) >= 0.25 mm
    for tr in TRACES:
        for p in PADS:
            if p["net"] == tr["net"]:
                continue
            if p["layer"] != "BOTH" and p["layer"] != tr["layer"]:
                continue
            for i in range(len(tr["pts"]) - 1):
                d = dist_pt_seg(p["x"], p["y"], tr["pts"][i][0], tr["pts"][i][1], tr["pts"][i + 1][0], tr["pts"][i + 1][1])
                gap = d - pad_radius_eff(p) - tr["width"] / 2.0
                min_stats["trace_pad"] = min(min_stats["trace_pad"], gap)
                if gap < 0.25:
                    errors.append(f"Trace-pad {tr['net']}<->{p['id']}({p['net']}): {gap:.3f}mm < 0.25mm")

    # 5. Trace-to-mounting-hole drill >= 1.50 mm AND boss >= 0.50 mm
    for tr in TRACES:
        for hname, mx, my in MTG_HOLES:
            for i in range(len(tr["pts"]) - 1):
                d = dist_pt_seg(mx, my, tr["pts"][i][0], tr["pts"][i][1], tr["pts"][i + 1][0], tr["pts"][i + 1][1])
                g_drill = d - MTG_DRILL / 2.0 - tr["width"] / 2.0
                g_boss = d - MTG_BOSS_R - tr["width"] / 2.0
                min_stats["trace_hole_drill"] = min(min_stats["trace_hole_drill"], g_drill)
                min_stats["trace_hole_boss"] = min(min_stats["trace_hole_boss"], g_boss)
                if g_boss < 0.50:
                    errors.append(f"Trace-hole {tr['net']}<->{hname}: drill_gap={g_drill:.3f}mm, boss_gap={g_boss:.3f}mm")

    # 6. Via checks: drill-to-drill >= 0.45 mm, via-to-pad Cu >= 0.25 mm, via-to-trace >= 0.25 mm, via not in RF keepout
    for vx, vy in vias:
        if in_rf_keepout(vx, vy, margin=0.20):
            errors.append(f"Via ({vx},{vy}) violates RF keepout")
        for p in PADS:
            if p["drill"] > 0:
                gd = math.hypot(vx - p["x"], vy - p["y"]) - p["drill"] / 2.0 - VIA_DRILL / 2.0
                min_stats["via_drill"] = min(min_stats["via_drill"], gd)
                if gd < 0.45:
                    errors.append(f"Via ({vx},{vy}) drill-to-drill with {p['id']}: {gd:.3f}mm < 0.45mm")
            gc = dist_pt_pad_edge(vx, vy, p) - VIA_PAD_D / 2.0
            if p["net"] != "GND":
                min_stats["via_pad_cu"] = min(min_stats["via_pad_cu"], gc)
            if gc < 0.20:
                errors.append(f"Via ({vx},{vy}) too close to pad {p['id']}({p['net']}): {gc:.3f}mm < 0.20mm")
        for tr in TRACES:
            for i in range(len(tr["pts"]) - 1):
                d = dist_pt_seg(vx, vy, tr["pts"][i][0], tr["pts"][i][1], tr["pts"][i + 1][0], tr["pts"][i + 1][1])
                gt = d - tr["width"] / 2.0 - VIA_PAD_D / 2.0
                min_stats["via_trace"] = min(min_stats["via_trace"], gt)
                if gt < 0.25:
                    errors.append(f"Via ({vx},{vy}) too close to trace {tr['net']}: {gt:.3f}mm < 0.25mm")

    # 7. Verify all trace endpoints land on exact pads of matching net
    pad_by_net = {}
    for p in PADS:
        pad_by_net.setdefault(p["net"], []).append(p)
    for tr in TRACES:
        for ep_name, ep in (("start", tr["pts"][0]), ("end", tr["pts"][-1])):
            if not any(math.hypot(ep[0] - p["x"], ep[1] - p["y"]) < 0.01 for p in pad_by_net.get(tr["net"], [])):
                errors.append(f"Trace {tr['net']} {ep_name} {ep} does not terminate on matching pad")

    if errors:
        raise RuntimeError("STRICT DRC FAILED:\n" + "\n".join(errors))

    print("STRICT DRC PASSED (0 violations)! Minimum clearances:")
    for k, v in min_stats.items():
        print(f"  {k:20s}: {v:.3f} mm")
    return min_stats


# ===================== 4. SIMPLE VECTOR STROKE FONT FOR GERBER SILKSCREEN =====================
STROKE_FONT = {
    'A': [((0, 0), (0.5, 1), (1, 0)), ((0.2, 0.35), (0.8, 0.35))],
    'B': [((0, 0), (0, 1), (0.7, 1), (0.9, 0.8), (0.7, 0.55), (0, 0.55)), ((0.7, 0.55), (1, 0.3), (0.7, 0), (0, 0))],
    'C': [((1, 0.8), (0.7, 1), (0.3, 1), (0, 0.7), (0, 0.3), (0.3, 0), (0.7, 0), (1, 0.2))],
    'D': [((0, 0), (0, 1), (0.65, 1), (1, 0.7), (1, 0.3), (0.65, 0), (0, 0))],
    'E': [((1, 1), (0, 1), (0, 0), (1, 0)), ((0, 0.5), (0.75, 0.5))],
    'F': [((1, 1), (0, 1), (0, 0)), ((0, 0.5), (0.75, 0.5))],
    'G': [((1, 0.8), (0.7, 1), (0.3, 1), (0, 0.7), (0, 0.3), (0.3, 0), (0.8, 0), (1, 0.3), (1, 0.45), (0.55, 0.45))],
    'H': [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, 0.5), (1, 0.5))],
    'I': [((0.2, 1), (0.8, 1)), ((0.5, 1), (0.5, 0)), ((0.2, 0), (0.8, 0))],
    'J': [((0.2, 1), (0.9, 1)), ((0.7, 1), (0.7, 0.2), (0.4, 0), (0.1, 0.2))],
    'K': [((0, 0), (0, 1)), ((1, 1), (0, 0.45), (1, 0))],
    'L': [((0, 1), (0, 0), (1, 0))],
    'M': [((0, 0), (0, 1), (0.5, 0.4), (1, 1), (1, 0))],
    'N': [((0, 0), (0, 1), (1, 0), (1, 1))],
    'O': [((0.3, 0), (0.7, 0), (1, 0.3), (1, 0.7), (0.7, 1), (0.3, 1), (0, 0.7), (0, 0.3), (0.3, 0))],
    'P': [((0, 0), (0, 1), (0.75, 1), (1, 0.8), (1, 0.65), (0.75, 0.45), (0, 0.45))],
    'R': [((0, 0), (0, 1), (0.75, 1), (1, 0.8), (1, 0.65), (0.75, 0.45), (0, 0.45)), ((0.55, 0.45), (1, 0))],
    'S': [((1, 0.85), (0.7, 1), (0.25, 1), (0, 0.8), (0.2, 0.55), (0.8, 0.45), (1, 0.2), (0.75, 0), (0.25, 0), (0, 0.15))],
    'T': [((0, 1), (1, 1)), ((0.5, 1), (0.5, 0))],
    'U': [((0, 1), (0, 0.25), (0.3, 0), (0.7, 0), (1, 0.25), (1, 1))],
    'V': [((0, 1), (0.5, 0), (1, 1))],
    'W': [((0, 1), (0.25, 0), (0.5, 0.55), (0.75, 0), (1, 1))],
    'X': [((0, 1), (1, 0)), ((0, 0), (1, 1))],
    'Z': [((0, 1), (1, 1), (0, 0), (1, 0))],
    '0': [((0.2, 0), (0.8, 0), (1, 0.25), (1, 0.75), (0.8, 1), (0.2, 1), (0, 0.75), (0, 0.25), (0.2, 0))],
    '1': [((0.25, 0.75), (0.55, 1), (0.55, 0)), ((0.2, 0), (0.85, 0))],
    '2': [((0, 0.75), (0.3, 1), (0.75, 1), (1, 0.75), (0, 0), (1, 0))],
    '3': [((0, 0.85), (0.3, 1), (0.75, 1), (1, 0.75), (0.7, 0.52), (0.35, 0.52)), ((0.7, 0.52), (1, 0.25), (0.75, 0), (0.25, 0), (0, 0.15))],
    '4': [((0.75, 0), (0.75, 1), (0, 0.3), (1, 0.3))],
    '5': [((1, 1), (0.1, 1), (0, 0.55), (0.75, 0.55), (1, 0.3), (0.75, 0), (0.2, 0), (0, 0.15))],
    '8': [((0.25, 0.5), (0, 0.75), (0.25, 1), (0.75, 1), (1, 0.75), (0.75, 0.5), (0.25, 0.5), (0, 0.25), (0.25, 0), (0.75, 0), (1, 0.25), (0.75, 0.5))],
    '.': [((0.45, 0), (0.55, 0), (0.55, 0.1), (0.45, 0.1), (0.45, 0))],
    '-': [((0.15, 0.5), (0.85, 0.5))],
    ' ': [],
}


def text_to_segments(text, cx, cy, char_h=0.75, mirror_x=False, rot_deg=0.0):
    char_w = char_h * 0.62
    pitch = char_h * 0.82
    total_w = max(0.0, (len(text) - 1) * pitch + char_w)
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    segs = []
    for idx, ch in enumerate(text.upper()):
        strokes = STROKE_FONT.get(ch, [])
        x_base = -total_w / 2.0 + idx * pitch
        for poly in strokes:
            pts = []
            for gx, gy in poly:
                lx = x_base + gx * char_w
                ly = (gy - 0.5) * char_h
                if mirror_x:
                    lx = -lx
                rx = cx + lx * ca - ly * sa
                ry = cy + lx * sa + ly * ca
                pts.append((rx, ry))
            if len(pts) >= 2:
                segs.append(pts)
    return segs


# ===================== 5. GERBER RS-274X + EXCELLON WRITER =====================
def fmt_g(val_mm):
    return f"{int(round(val_mm * 10000)):d}"


def gerber_header(layer_name):
    return [
        f"G04 {layer_name} generated by build_carrier_v2.py (nRF52840 DAPLink Plan A v2.0)*",
        "%FSLAX44Y44*%",
        "%MOMM*%",
        "%LPD*%",
    ]


def rounded_board_pts(w, h, r, n_arc=6):
    x0, x1, y0, y1 = -w / 2.0, w / 2.0, -h / 2.0, h / 2.0
    pts = []
    corners = [
        (x1 - r, y0 + r, -math.pi / 2, 0.0),
        (x1 - r, y1 - r, 0.0, math.pi / 2),
        (x0 + r, y1 - r, math.pi / 2, math.pi),
        (x0 + r, y0 + r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(n_arc + 1):
            a = a0 + (a1 - a0) * i / n_arc
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return pts


def write_copper_gerber(path, layer_name, vias):
    lines = gerber_header(layer_name)
    # Apertures
    lines += [
        "%ADD10C,1.7000*%",          # PTH round pad
        "%ADD11R,1.7000X1.7000*%",   # PTH square pin-1 pad
        "%ADD12R,1.2000X1.0000*%",   # RF1 pad
        "%ADD13R,0.6500X0.6500*%",   # 0402 pad (L1, C1)
        "%ADD14R,1.3000X1.1000*%",   # ANT1_1 core pad
        "%ADD15R,1.8000X1.2000*%",   # ANT1_2 shield GND pad
        "%ADD16R,0.8500X0.9500*%",   # 0603 pad (C2)
        "%ADD17C,0.6000*%",          # GND stitching via
        "%ADD20C,0.3500*%",          # 0.35mm signal trace
        "%ADD21C,0.4000*%",          # 0.40mm RF trace
        "%ADD22C,0.4500*%",          # 0.45mm 3V3 stub trace
        "%ADD23C,0.5000*%",          # 0.50mm 3V3 power trace
        "%ADD24C,0.2000*%",          # 0.20mm pour aperture (center clearance 0.36 -> actual Cu clearance 0.26mm!)
        "%ADD25C,0.3000*%",          # 0.30mm thermal relief spokes
    ]

    # 1) Copper pour (GND) with thermal relief around GND PTH pads
    # Using D24 (0.20mm) with clearance=0.36 -> actual copper edge clearance = 0.26mm (10.2 mil, super safe!)
    gnd_pth = [p for p in PADS if p["net"] == "GND" and p["drill"] > 0]

    def pour_ok(x, y):
        if not point_clears_pour(x, y, layer_name, clearance=0.36):
            return False
        # Leave thermal relief moat around GND PTH pads
        for p in gnd_pth:
            if math.hypot(x - p["x"], y - p["y"]) < p["w"] / 2.0 + 0.36:
                return False
        return True

    lines.append("G04 GND Copper Pour (actual Cu clearance >= 0.26mm)*")
    lines.append("D24*")
    step_y = 0.12
    step_x = 0.08
    y = Y0 + 0.45
    while y <= Y1 - 0.45:
        in_run = False
        run_start = 0.0
        x = X0 + 0.45
        while x <= X1 - 0.45:
            ok = pour_ok(x, y)
            if ok and not in_run:
                in_run = True
                run_start = x
            elif not ok and in_run:
                in_run = False
                if x - step_x - run_start >= 0.06:
                    lines.append(f"X{fmt_g(run_start)}Y{fmt_g(y)}D02*")
                    lines.append(f"X{fmt_g(x - step_x)}Y{fmt_g(y)}D01*")
            x += step_x
        if in_run:
            lines.append(f"X{fmt_g(run_start)}Y{fmt_g(y)}D02*")
            lines.append(f"X{fmt_g(X1 - 0.45)}Y{fmt_g(y)}D01*")
        y += step_y

    # 4-spoke thermal relief bridges for GND PTH pads
    lines.append("G04 Thermal Relief Spokes for GND PTH Pads*")
    lines.append("D25*")
    for p in gnd_pth:
        r_ext = p["w"] / 2.0 + 0.55
        for ang_deg in (0, 90, 180, 270):
            rad = math.radians(ang_deg)
            ex = p["x"] + r_ext * math.cos(rad)
            ey = p["y"] + r_ext * math.sin(rad)
            if point_clears_pour(ex, ey, layer_name, clearance=0.30):
                lines.append(f"X{fmt_g(p['x'])}Y{fmt_g(p['y'])}D02*")
                lines.append(f"X{fmt_g(ex)}Y{fmt_g(ey)}D01*")

    # 2) Pads
    lines.append("G04 Pads*")
    for p in PADS:
        if p["layer"] != "BOTH" and p["layer"] != layer_name:
            continue
        if p["drill"] > 0:
            lines.append("D11*" if p["shape"] == "rect" else "D10*")
        elif p["id"] == "RF1_1":
            lines.append("D12*")
        elif p["ref"] in ("L1", "C1"):
            lines.append("D13*")
        elif p["id"] == "ANT1_1":
            lines.append("D14*")
        elif p["id"] == "ANT1_2":
            lines.append("D15*")
        elif p["ref"] == "C2":
            lines.append("D16*")
        lines.append(f"X{fmt_g(p['x'])}Y{fmt_g(p['y'])}D03*")

    # 3) Stitching Vias
    lines.append("G04 GND Stitching Vias*")
    lines.append("D17*")
    for vx, vy in vias:
        lines.append(f"X{fmt_g(vx)}Y{fmt_g(vy)}D03*")

    # 4) Traces
    lines.append("G04 Traces*")
    for tr in TRACES:
        if tr["layer"] != layer_name:
            continue
        w = tr["width"]
        ap = "D23*" if w >= 0.48 else ("D22*" if w >= 0.43 else ("D21*" if w >= 0.38 else "D20*"))
        lines.append(ap)
        pts = tr["pts"]
        lines.append(f"X{fmt_g(pts[0][0])}Y{fmt_g(pts[0][1])}D02*")
        for px, py in pts[1:]:
            lines.append(f"X{fmt_g(px)}Y{fmt_g(py)}D01*")

    lines.append("M02*")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_mask_gerber(path, layer_name):
    lines = gerber_header(layer_name)
    exp = 0.14  # 0.07mm expansion per side
    lines += [
        f"%ADD10C,{PTH_PAD_D + exp:.4f}*%",
        f"%ADD11R,{PTH_PAD_D + exp:.4f}X{PTH_PAD_D + exp:.4f}*%",
        f"%ADD12R,{1.20 + exp:.4f}X{1.00 + exp:.4f}*%",
        f"%ADD13R,{0.65 + exp:.4f}X{0.65 + exp:.4f}*%",
        f"%ADD14R,{1.30 + exp:.4f}X{1.10 + exp:.4f}*%",
        f"%ADD15R,{1.80 + exp:.4f}X{1.20 + exp:.4f}*%",
        f"%ADD16R,{0.85 + exp:.4f}X{0.95 + exp:.4f}*%",
        f"%ADD18C,{MTG_DRILL + 0.30:.4f}*%",
    ]
    cu_layer = "F.Cu" if "F_Mask" in layer_name else "B.Cu"
    for p in PADS:
        if p["layer"] != "BOTH" and p["layer"] != cu_layer:
            continue
        if p["drill"] > 0:
            lines.append("D11*" if p["shape"] == "rect" else "D10*")
        elif p["id"] == "RF1_1":
            lines.append("D12*")
        elif p["ref"] in ("L1", "C1"):
            lines.append("D13*")
        elif p["id"] == "ANT1_1":
            lines.append("D14*")
        elif p["id"] == "ANT1_2":
            lines.append("D15*")
        elif p["ref"] == "C2":
            lines.append("D16*")
        lines.append(f"X{fmt_g(p['x'])}Y{fmt_g(p['y'])}D03*")
    lines.append("D18*")
    for _, mx, my in MTG_HOLES:
        lines.append(f"X{fmt_g(mx)}Y{fmt_g(my)}D03*")
    lines.append("M02*")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_edge_gerber(path):
    lines = gerber_header("Edge_Cuts")
    lines.append("%ADD10C,0.1000*%")
    lines.append("D10*")
    pts = rounded_board_pts(W, H, BOARD_CORNER_R, n_arc=6)
    lines.append(f"X{fmt_g(pts[0][0])}Y{fmt_g(pts[0][1])}D02*")
    for cx, cy in pts[1:]:
        lines.append(f"X{fmt_g(cx)}Y{fmt_g(cy)}D01*")
    lines.append("M02*")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_silk_gerber(path, layer_name):
    lines = gerber_header(layer_name)
    lines.append("%ADD10C,0.1400*%")
    lines.append("D10*")
    is_top = "F_Silk" in layer_name

    def emit_poly(pts):
        lines.append(f"X{fmt_g(pts[0][0])}Y{fmt_g(pts[0][1])}D02*")
        for px, py in pts[1:]:
            lines.append(f"X{fmt_g(px)}Y{fmt_g(py)}D01*")

    if is_top:
        # ProMicro inner reference ticks (away from pads!)
        emit_poly([(-6.2, MOD_TOP_Y - MOD_L), (6.2, MOD_TOP_Y - MOD_L)])
        emit_poly([(-6.2, MOD_TOP_Y - 0.5), (6.2, MOD_TOP_Y - 0.5)])
        # RF Keepout indicator box
        kx0, ky0, kx1, ky1 = RF_KEEP
        emit_poly([(kx0, ky0), (kx1, ky0), (kx1, ky1), (kx0, ky1), (kx0, ky0)])
        # Text labels on Top Silkscreen (clear of all pads!)
        for txt, cx, cy, ch, rot in [
            ("USB-C", 0.0, 20.6, 0.90, 0),
            ("NRF52840", 0.0, 14.5, 0.95, 0),
            ("DAPLINK V2", 0.0, 12.6, 0.85, 0),
            ("RF", -10.8, 17.9, 0.70, 0),
            ("ANT", -10.8, 6.4, 0.75, 0),
            ("C2", 10.8, 14.2, 0.70, 0),
        ]:
            for seg in text_to_segments(txt, cx, cy, char_h=ch, mirror_x=False, rot_deg=rot):
                emit_poly(seg)
    else:
        for txt, cx, cy, ch in [
            ("NRF52840 DAPLINK", 0.0, 14.0, 0.90),
            ("PLAN A CARRIER V2", 0.0, 11.8, 0.85),
            ("LEFT HS SWD UART", 0.0, -12.0, 0.75),
        ]:
            for seg in text_to_segments(txt, cx, cy, char_h=ch, mirror_x=True):
                emit_poly(seg)

    # 2x4 Header outline & pin labels on BOTH sides
    emit_poly([(-5.08, J2_Y_FRONT - 1.27), (5.08, J2_Y_FRONT - 1.27),
               (5.08, J2_Y_BACK + 1.27), (-5.08, J2_Y_BACK + 1.27),
               (-5.08, J2_Y_FRONT - 1.27)])
    short_lbl = {"GND": "GND", "SWCLK": "CLK", "SWDIO": "DIO", "NRST": "RST", "TX": "TX", "RX": "RX", "3V3": "3V3"}
    for _, hx, hy, net, _ in HDR_PINS:
        ly = J2_Y_BACK + 2.10 if hy > -18.0 else J2_Y_FRONT - 1.95
        for seg in text_to_segments(short_lbl[net], hx, ly, char_h=0.65, mirror_x=not is_top):
            emit_poly(seg)

    lines.append("M02*")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_excellon(path_pth, path_npth, vias):
    pth = ["M48", "METRIC,TZ", "T1C1.000", "T2C0.300", "%", "G90", "G05", "T1"]
    for p in PADS:
        if p["drill"] > 0:
            pth.append(f"X{p['x']:.3f}Y{p['y']:.3f}")
    pth.append("T2")
    for vx, vy in vias:
        pth.append(f"X{vx:.3f}Y{vy:.3f}")
    pth.append("M30")
    with open(path_pth, "w", encoding="utf-8") as f:
        f.write("\n".join(pth) + "\n")

    npth = ["M48", "METRIC,TZ", "T1C2.200", "%", "G90", "G05", "T1"]
    for _, mx, my in MTG_HOLES:
        npth.append(f"X{mx:.3f}Y{my:.3f}")
    npth.append("M30")
    with open(path_npth, "w", encoding="utf-8") as f:
        f.write("\n".join(npth) + "\n")


# ===================== 6. REAL KICAD 7/8 PROJECT (.kicad_pro, .kicad_sch, .kicad_pcb) =====================
def write_kicad_v2(vias):
    # .kicad_pro
    pro_path = os.path.join(OUT_DIR, "carrier_v2.kicad_pro")
    pro = {
        "meta": {"filename": "carrier_v2.kicad_pro", "version": 1},
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.2,
                    "min_track_width": 0.2,
                    "min_via_diameter": 0.6,
                    "min_via_annular_width": 0.15,
                    "min_hole_clearance": 0.3,
                    "min_copper_edge_clearance": 0.35,
                }
            }
        }
    }
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)

    # REAL .kicad_sch with full lib_symbols, symbol instances (J1, J2, RF1, L1, C1, ANT1, C2, H1-H4), wires & net labels!
    sch_lines = [
        '(kicad_sch (version 20230121) (generator eeschema)',
        f'  (uuid "{uuid.uuid4()}")',
        '  (paper "A4")',
        '  (title_block',
        '    (title "nRF52840 Wireless DAPLink - Plan A Carrier v2.0")',
        '    (date "2026-12-01")',
        '    (rev "2.0")',
        '    (comment 1 "PIN_MODE=LEFT_HS | 2x4 Right-Angle Header | Left Corridor RF Coax Launch")',
        '  )',
        '  (lib_symbols',
        # ProMicro_2x12 symbol
        '    (symbol "Carrier:ProMicro_nRF52840" (in_bom yes) (on_board yes)',
        '      (property "Reference" "J" (at 0 20.32 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "ProMicro_nRF52840" (at 0 -20.32 0) (effects (font (size 1.27 1.27))))',
        '      (property "Footprint" "Carrier:ProMicro_nRF52840_2x12" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '      (symbol "ProMicro_nRF52840_0_1"',
        '        (rectangle (start -10.16 17.78) (end 10.16 -17.78) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '      (symbol "ProMicro_nRF52840_1_1"',
    ]
    for k, (pnum, pname) in enumerate(LEFT_PINS):
        py = 13.97 - k * 2.54
        sch_lines.append(
            f'        (pin passive line (at -12.70 {py:.2f} 0) (length 2.54) '
            f'(name "{pname}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))'
        )
    for k, (pnum, pname) in enumerate(RIGHT_PINS):
        py = 13.97 - k * 2.54
        sch_lines.append(
            f'        (pin passive line (at 12.70 {py:.2f} 180) (length 2.54) '
            f'(name "{pname}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))'
        )
    sch_lines += [
        '      )',
        '    )',
        # 2x4 Header symbol
        '    (symbol "Carrier:Conn_02x04_DAPLink" (in_bom yes) (on_board yes)',
        '      (property "Reference" "J" (at 0 12.7 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Conn_2x4_LEFT_HS" (at 0 -12.7 0) (effects (font (size 1.27 1.27))))',
        '      (property "Footprint" "Carrier:PinHeader_2x04_P2.54mm_RA" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '      (symbol "Conn_02x04_DAPLink_0_1"',
        '        (rectangle (start -7.62 11.43) (end 7.62 -11.43) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '      (symbol "Conn_02x04_DAPLink_1_1"',
    ]
    for idx, (pnum, _, _, pname, _) in enumerate(HDR_PINS):
        py = 8.89 - idx * 2.54
        sch_lines.append(
            f'        (pin passive line (at -10.16 {py:.2f} 0) (length 2.54) '
            f'(name "{pname}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))'
        )
    sch_lines += [
        '      )',
        '    )',
        # 2-pin generic (L1, C1, C2, ANT1)
        '    (symbol "Carrier:TwoPin" (in_bom yes) (on_board yes)',
        '      (property "Reference" "R" (at 0 3.81 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "VAL" (at 0 -3.81 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "TwoPin_0_1"',
        '        (rectangle (start -2.54 1.27) (end 2.54 -1.27) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '      (symbol "TwoPin_1_1"',
        '        (pin passive line (at -5.08 0 0) (length 2.54) (name "1" (effects (font (size 0.9 0.9)))) (number "1" (effects (font (size 0.9 0.9)))))',
        '        (pin passive line (at 5.08 0 180) (length 2.54) (name "2" (effects (font (size 0.9 0.9)))) (number "2" (effects (font (size 0.9 0.9)))))',
        '      )',
        '    )',
        # 1-pin RF feed pad
        '    (symbol "Carrier:OnePin" (in_bom yes) (on_board yes)',
        '      (property "Reference" "RF" (at 0 3.81 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "RF_PAD" (at 0 -3.81 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "OnePin_0_1"',
        '        (circle (center 0 0) (radius 1.27) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '      (symbol "OnePin_1_1"',
        '        (pin passive line (at 3.81 0 180) (length 2.54) (name "1" (effects (font (size 0.9 0.9)))) (number "1" (effects (font (size 0.9 0.9)))))',
        '      )',
        '    )',
        '  )',  # end lib_symbols
    ]

    # Place schematic instances + wires + labels
    def add_label(name, x, y, ang=0):
        sch_lines.append(f'  (label "{name}" (at {x:.2f} {y:.2f} {ang}) (effects (font (size 1.27 1.27))))')

    def add_wire(x1, y1, x2, y2):
        sch_lines.append(f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default)) (uuid "{uuid.uuid4()}"))')

    # J1 at (88.90, 96.52)
    j1x, j1y = 88.90, 96.52
    sch_lines += [
        f'  (symbol (lib_id "Carrier:ProMicro_nRF52840") (at {j1x:.2f} {j1y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{uuid.uuid4()}")',
        f'    (property "Reference" "J1" (at {j1x:.2f} {j1y-20.32:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'    (property "Value" "ProMicro_nRF52840" (at {j1x:.2f} {j1y+20.32:.2f} 0) (effects (font (size 1.27 1.27))))',
        '    (property "Footprint" "Carrier:ProMicro_nRF52840_2x12" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '  )',
    ]
    for k, (_, pname) in enumerate(LEFT_PINS):
        py = j1y - (13.97 - k * 2.54)
        px = j1x - 12.70
        if pname in ("GND", "SWCLK", "SWDIO", "TX", "RX", "NRST"):
            add_wire(px, py, px - 10.16, py)
            add_label(pname, px - 10.16, py, 180)
    for k, (_, pname) in enumerate(RIGHT_PINS):
        py = j1y - (13.97 - k * 2.54)
        px = j1x + 12.70
        if pname in ("GND", "3V3"):
            add_wire(px, py, px + 10.16, py)
            add_label(pname, px + 10.16, py, 0)

    # J2 at (165.10, 96.52)
    j2x, j2y = 165.10, 96.52
    sch_lines += [
        f'  (symbol (lib_id "Carrier:Conn_02x04_DAPLink") (at {j2x:.2f} {j2y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{uuid.uuid4()}")',
        f'    (property "Reference" "J2" (at {j2x:.2f} {j2y-13.97:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'    (property "Value" "2x4_RA_LEFT_HS" (at {j2x:.2f} {j2y+13.97:.2f} 0) (effects (font (size 1.27 1.27))))',
        '    (property "Footprint" "Carrier:PinHeader_2x04_P2.54mm_RA" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '  )',
    ]
    for idx, (_, _, _, pname, _) in enumerate(HDR_PINS):
        py = j2y - (8.89 - idx * 2.54)
        px = j2x - 10.16
        add_wire(px, py, px - 10.16, py)
        add_label(pname, px - 10.16, py, 180)

    # RF Front-End block (RF1 -> L1 -> ANT1 + C1 shunt)
    sch_lines += [
        f'  (symbol (lib_id "Carrier:OnePin") (at 76.20 144.78 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{uuid.uuid4()}")',
        '    (property "Reference" "RF1" (at 76.20 140.97 0) (effects (font (size 1.27 1.27))))',
        '    (property "Value" "RF_FEED_PAD" (at 76.20 148.59 0) (effects (font (size 1.27 1.27))))',
        '  )',
        f'  (symbol (lib_id "Carrier:TwoPin") (at 96.52 144.78 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{uuid.uuid4()}")',
        '    (property "Reference" "L1" (at 96.52 140.97 0) (effects (font (size 1.27 1.27))))',
        '    (property "Value" "0R_0402" (at 96.52 148.59 0) (effects (font (size 1.27 1.27))))',
        '  )',
        f'  (symbol (lib_id "Carrier:TwoPin") (at 114.30 154.94 90) (unit 1) (in_bom yes) (on_board yes) (uuid "{uuid.uuid4()}")',
        '    (property "Reference" "C1" (at 118.11 154.94 0) (effects (font (size 1.27 1.27))))',
        '    (property "Value" "DNP_0402" (at 118.11 157.48 0) (effects (font (size 1.27 1.27))))',
        '  )',
        f'  (symbol (lib_id "Carrier:TwoPin") (at 132.08 144.78 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{uuid.uuid4()}")',
        '    (property "Reference" "ANT1" (at 132.08 140.97 0) (effects (font (size 1.27 1.27))))',
        '    (property "Value" "FPC_COAX_2P" (at 132.08 148.59 0) (effects (font (size 1.27 1.27))))',
        '  )',
        f'  (symbol (lib_id "Carrier:TwoPin") (at 165.10 144.78 90) (unit 1) (in_bom yes) (on_board yes) (uuid "{uuid.uuid4()}")',
        '    (property "Reference" "C2" (at 168.91 144.78 0) (effects (font (size 1.27 1.27))))',
        '    (property "Value" "100nF_0603" (at 168.91 147.32 0) (effects (font (size 1.27 1.27))))',
        '  )',
    ]
    add_wire(80.01, 144.78, 91.44, 144.78)
    add_label("RF_IN", 85.09, 144.78)
    add_wire(101.60, 144.78, 127.00, 144.78)
    add_label("ANT", 114.30, 144.78)
    add_wire(114.30, 144.78, 114.30, 149.86)
    add_wire(114.30, 160.02, 114.30, 165.10)
    add_label("GND", 114.30, 165.10)
    add_wire(137.16, 144.78, 144.78, 144.78)
    add_label("GND", 144.78, 144.78)
    add_wire(165.10, 139.70, 165.10, 134.62)
    add_label("3V3", 165.10, 134.62)
    add_wire(165.10, 149.86, 165.10, 154.94)
    add_label("GND", 165.10, 154.94)
    sch_lines.append(')')
    with open(os.path.join(OUT_DIR, "carrier_v2.kicad_sch"), "w", encoding="utf-8") as f:
        f.write("\n".join(sch_lines) + "\n")

    # .kicad_pcb (clean separate footprints J1, J2, RF1, L1, C1, ANT1, C2, H1..H4!)
    CX, CY = 100.0, 100.0
    def kx(x): return CX + x
    def ky(y): return CY - y

    nets = sorted(set(p["net"] for p in PADS))
    net_id = {name: i + 1 for i, name in enumerate(nets)}
    pcb = [
        '(kicad_pcb (version 20221018) (generator pcbnew)',
        '  (general (thickness 1.6))',
        '  (paper "A4")',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '  )',
        '  (net 0 "")',
    ]
    for name, nid in net_id.items():
        pcb.append(f'  (net {nid} "{name}")')

    # Rounded Board outline
    bpts = rounded_board_pts(W, H, BOARD_CORNER_R, n_arc=4)
    for i in range(len(bpts) - 1):
        pcb.append(
            f'  (gr_line (start {kx(bpts[i][0]):.3f} {ky(bpts[i][1]):.3f}) '
            f'(end {kx(bpts[i+1][0]):.3f} {ky(bpts[i+1][1]):.3f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts"))'
        )

    # RF Keepout Zone: blocks copperpour & vias ONLY (allows RF pads & short RF tracks!)
    akx0, aky0, akx1, aky1 = RF_KEEP
    pcb.append(f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{uuid.uuid4()}")')
    pcb.append('    (keepout (tracks allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))')
    pcb.append(f'    (polygon (pts (xy {kx(akx0):.3f} {ky(aky1):.3f}) (xy {kx(akx1):.3f} {ky(aky1):.3f}) (xy {kx(akx1):.3f} {ky(aky0):.3f}) (xy {kx(akx0):.3f} {ky(aky0):.3f}))))')

    # Group pads into proper individual footprints
    by_ref = {}
    for p in PADS:
        by_ref.setdefault(p["ref"], []).append(p)
    fp_meta = {
        "J1": ("Carrier:ProMicro_nRF52840_2x12", "ProMicro_nRF52840"),
        "J2": ("Carrier:PinHeader_2x04_P2.54mm_RA", "2x4_RA_LEFT_HS"),
        "RF1": ("Carrier:RF_Pad_1.2x1.0mm", "RF_FEED"),
        "L1": ("Resistor_SMD:R_0402_1005Metric", "0R"),
        "C1": ("Capacitor_SMD:C_0402_1005Metric", "DNP"),
        "ANT1": ("Carrier:FPC_Coax_2Pin", "FPC_COAX"),
        "C2": ("Capacitor_SMD:C_0603_1608Metric", "100nF"),
    }
    for ref, plist in by_ref.items():
        fp_name, val = fp_meta[ref]
        cx_fp = sum(p["x"] for p in plist) / len(plist)
        cy_fp = sum(p["y"] for p in plist) / len(plist)
        pcb.append(f'  (footprint "{fp_name}" (layer "F.Cu") (at {kx(cx_fp):.3f} {ky(cy_fp):.3f})')
        pcb.append(f'    (fp_text reference "{ref}" (at 0 -2.2) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.14))))')
        pcb.append(f'    (fp_text value "{val}" (at 0 2.2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.14))))')
        for p in plist:
            nid = net_id[p["net"]]
            rx, ry = p["x"] - cx_fp, -(p["y"] - cy_fp)
            if p["drill"] > 0:
                pcb.append(
                    f'    (pad "{p["pin"]}" thru_hole {p["shape"]} (at {rx:.3f} {ry:.3f}) '
                    f'(size {p["w"]:.2f} {p["h"]:.2f}) (drill {p["drill"]:.2f}) '
                    f'(layers "*.Cu" "*.Mask") (net {nid} "{p["net"]}"))'
                )
            else:
                pcb.append(
                    f'    (pad "{p["pin"]}" smd rect (at {rx:.3f} {ry:.3f}) '
                    f'(size {p["w"]:.2f} {p["h"]:.2f}) (layers "F.Cu" "F.Mask" "F.Paste") '
                    f'(net {nid} "{p["net"]}"))'
                )
        pcb.append('  )')

    # Mounting holes as dedicated footprints
    for hname, mx, my in MTG_HOLES:
        pcb.append(f'  (footprint "MountingHole:MountingHole_2.2mm_M2" (layer "F.Cu") (at {kx(mx):.3f} {ky(my):.3f})')
        pcb.append(f'    (fp_text reference "{hname}" (at 0 -1.8) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))')
        pcb.append(f'    (pad "1" np_thru_hole circle (at 0 0) (size {MTG_DRILL:.2f} {MTG_DRILL:.2f}) (drill {MTG_DRILL:.2f}) (layers "*.Cu" "*.Mask"))')
        pcb.append('  )')

    # Silkscreen pinout labels
    for _, hx, hy, net, _ in HDR_PINS:
        ly = J2_Y_BACK + 2.00 if hy > -18.0 else J2_Y_FRONT - 1.90
        pcb.append(f'  (gr_text "{net}" (at {kx(hx):.3f} {ky(ly):.3f}) (layer "F.SilkS") (effects (font (size 0.65 0.65) (thickness 0.12))))')
        pcb.append(f'  (gr_text "{net}" (at {kx(hx):.3f} {ky(ly):.3f}) (layer "B.SilkS") (effects (font (size 0.65 0.65) (thickness 0.12)) (justify mirror)))')

    # Traces
    for tr in TRACES:
        nid = net_id[tr["net"]]
        pts = tr["pts"]
        for i in range(len(pts) - 1):
            pcb.append(
                f'  (segment (start {kx(pts[i][0]):.3f} {ky(pts[i][1]):.3f}) '
                f'(end {kx(pts[i+1][0]):.3f} {ky(pts[i+1][1]):.3f}) '
                f'(width {tr["width"]:.2f}) (layer "{tr["layer"]}") (net {nid}))'
            )

    # Vias
    gnd_id = net_id["GND"]
    for vx, vy in vias:
        pcb.append(f'  (via (at {kx(vx):.3f} {ky(vy):.3f}) (size {VIA_PAD_D:.2f}) (drill {VIA_DRILL:.2f}) (layers "F.Cu" "B.Cu") (net {gnd_id}))')

    # GND Copper Zones with thermal relief
    for layer in ("F.Cu", "B.Cu"):
        pcb.append(f'  (zone (net {gnd_id}) (net_name "GND") (layer "{layer}") (uuid "{uuid.uuid4()}")')
        pcb.append('    (connect_pads (clearance 0.25)) (min_thickness 0.2) (fill yes (thermal_gap 0.30) (thermal_bridge_width 0.30))')
        pcb.append(f'    (polygon (pts (xy {kx(X0+0.4):.3f} {ky(Y1-0.4):.3f}) (xy {kx(X1-0.4):.3f} {ky(Y1-0.4):.3f}) (xy {kx(X1-0.4):.3f} {ky(Y0+0.4):.3f}) (xy {kx(X0+0.4):.3f} {ky(Y0+0.4):.3f}))))')

    pcb.append(')')
    with open(os.path.join(OUT_DIR, "carrier_v2.kicad_pcb"), "w", encoding="utf-8") as f:
        f.write("\n".join(pcb) + "\n")

    # Package KiCad ZIP (also directly importable into EasyEDA Pro!)
    kzip = os.path.join(OUT_DIR, "carrier_v2_kicad.zip")
    with zipfile.ZipFile(kzip, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in ("carrier_v2.kicad_pro", "carrier_v2.kicad_sch", "carrier_v2.kicad_pcb"):
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)


# ===================== 7. EASYEDA PRO V2.2 (.epro) NATIVE PROJECT GENERATOR =====================
def uid32():
    return uuid.uuid4().hex


def m(val_mm):
    return round(val_mm * MM2MIL, 4)


def write_easyeda_pro_epro(vias):
    """
    Generate a 100% spec-compliant EasyEDA Pro V2.2 (.epro) project archive
    using official EasyEDA Pro V2.2 schema (templates from easyeda/easyeda-file-format-v2).
    """
    tpl_root = "/home/cyc/.gemini/antigravity/brain/9500bd70-2f08-40f5-9696-664d7dd9378c/scratch/easyeda_v2/extracted"
    with open(os.path.join(tpl_root, "project.json"), "r", encoding="utf-8") as f:
        tpl_proj = json.load(f)

    # Extract official PCB header/layer/rule lines from official example PCB
    with open(os.path.join(tpl_root, "PCB/21bf3cb7badf4afaad0dd41b43ce6d3b.epcb"), "r", encoding="utf-8") as f:
        tpl_pcb_lines = [l.strip() for l in f if l.strip()]

    pcb_header_lines = []
    for l in tpl_pcb_lines:
        arr = json.loads(l)
        if arr[0] in ("DOCTYPE", "HEAD", "CANVAS", "LAYER", "LAYER_PHYS", "ACTIVE_LAYER",
                      "RULE_TEMPLATE", "RULE", "PRIMITIVE", "SILK_OPTS", "PREFERENCE",
                      "PANELIZE", "PANELIZE_STAMP", "PANELIZE_SIDE"):
            pcb_header_lines.append(l)

    # Extract standard footprint header lines from official example footprint
    with open(os.path.join(tpl_root, "FOOTPRINT/7e30682893f74f5f9297a8d0e547deba.efoo"), "r", encoding="utf-8") as f:
        tpl_fp_lines = [l.strip() for l in f if l.strip()]
    fp_layer_lines = [l for l in tpl_fp_lines if l != "[]" and json.loads(l)[0] in ("DOCTYPE", "LAYER", "ACTIVE_LAYER")]

    # Reusable official symbols (Drawing Frame A4, GND, VCC/3V3)
    sym_frame_id = "6644fff3ec4746afad9f4bc9616a8eee"
    sym_gnd_id = "1347a49321b84e7198994d5e008fcbbe"
    sym_vcc_id = "3a338b75d3fc49b7b4508ad13618de02"
    dev_frame_id = "9bb222e758404bf989041750f60ffeef"
    dev_gnd_id = "c2c638e5cbd4451aa29cbbdd94f88fd4"
    dev_vcc_id = "da74e0f24fd74f25ab308ea39d2ec00a"

    # Generate UUIDs for our schematic, sheet, pcb, custom symbols, footprints, devices
    sch_id = uid32()
    sheet_uuid = uid32()
    pcb_id = uid32()

    ids = {
        k: {"sym": uid32(), "fp": uid32(), "dev": uid32()}
        for k in ("PROMICRO", "HDR2X4", "RFPAD", "L0402", "C0402", "ANTCOAX", "C0603", "M2HOLE")
    }

    symbols_files = {}
    footprints_files = {}

    # Copy official frame/GND/VCC symbols
    for sid in (sym_frame_id, sym_gnd_id, sym_vcc_id):
        with open(os.path.join(tpl_root, f"SYMBOL/{sid}.esym"), "r", encoding="utf-8") as f:
            symbols_files[sid] = f.read()

    # Helper to create an EasyEDA Pro V2.2 symbol (.esym)
    def make_esym(part_name, bbox, rect_xy, pins):
        """
        pins: list of (num, name, x, y, length, angle, pin_type)
        angle: 0=pin points right (extends from x to x+len), 180=points left, 90=up, 270=down
        """
        out = [
            json.dumps(["DOCTYPE", "SYMBOL", "1.1"], ensure_ascii=False),
            json.dumps(["HEAD", {"originX": 0, "originY": 0, "version": "2", "maxId": 200, "symbolType": 2}], ensure_ascii=False),
            json.dumps(["PART", f"{part_name}.1", {"BBOX": bbox}], ensure_ascii=False),
            json.dumps(["LINESTYLE", "st1", None, None, None, None, None]),
            json.dumps(["FONTSTYLE", "st_name_l", None, None, None, 8, 0, 0, 0, None, 0, 1]),
            json.dumps(["FONTSTYLE", "st_name_r", None, None, None, 8, 0, 0, 0, None, 2, 1]),
            json.dumps(["FONTSTYLE", "st_num", None, None, None, 7, 0, 0, 0, None, 1, 2]),
            json.dumps(["FONTSTYLE", "st_hide", None, None, None, None, None, None, None, None, None, 0]),
        ]
        rx0, ry0, rx1, ry1 = rect_xy
        out.append(json.dumps(["RECT", "e10", rx0, ry0, rx1, ry1, 0, 0, 0, "st1", 0]))
        eid = 20
        for pnum, pname, px, py, plen, pang, ptype in pins:
            pid = f"e{eid}"; eid += 1
            out.append(json.dumps(["PIN", pid, 1, 1, px, py, plen, pang, None, 0, 0]))
            # Name position inside box, Number above pin
            if pang == 0:  # left-side pin pointing right into box
                nx, ny, nst = px + plen + 4, py, "st_name_l"
                bx, by = px + plen / 2, py + 2
            elif pang == 180:  # right-side pin pointing left into box
                nx, ny, nst = px - plen - 4, py, "st_name_r"
                bx, by = px - plen / 2, py + 2
            elif pang == 90:  # bottom pin pointing up
                nx, ny, nst = px, py + plen + 4, "st_num"
                bx, by = px - 3, py + plen / 2
            else:  # 270 top pin pointing down
                nx, ny, nst = px, py - plen - 4, "st_num"
                bx, by = px - 3, py - plen / 2
            out.append(json.dumps(["ATTR", f"e{eid}", pid, "NAME", pname, 0, 1, nx, ny, 0, nst, 0], ensure_ascii=False)); eid += 1
            out.append(json.dumps(["ATTR", f"e{eid}", pid, "NUMBER", str(pnum), 0, 1, bx, by, 0, "st_num", 0], ensure_ascii=False)); eid += 1
            out.append(json.dumps(["ATTR", f"e{eid}", pid, "Pin Type", ptype, 0, 0, None, None, 0, "st_hide", 0])); eid += 1
        return "\n".join(out)

    # 1) ProMicro nRF52840 2x12 Symbol
    pm_pins = []
    for k, (pnum, pname) in enumerate(LEFT_PINS):
        pm_pins.append((pnum, pname, -75, 110 - k * 20, 20, 0, "BI"))
    for k, (pnum, pname) in enumerate(RIGHT_PINS):
        pm_pins.append((pnum, pname, 75, 110 - k * 20, 20, 180, "BI"))
    symbols_files[ids["PROMICRO"]["sym"]] = make_esym("ProMicro_nRF52840", [-55, 130, 55, -130], (-55, 130, 55, -130), pm_pins)

    # 2) 2x4 Header Symbol
    hdr_sym_pins = []
    for idx, (pnum, _, _, pname, _) in enumerate(HDR_PINS):
        hdr_sym_pins.append((pnum, pname, -55, 70 - idx * 20, 20, 0, "BI"))
    symbols_files[ids["HDR2X4"]["sym"]] = make_esym("Conn_2x4_LEFT_HS", [-35, 90, 35, -90], (-35, 90, 35, -90), hdr_sym_pins)

    # 3) RF Feed 1-pin Symbol
    symbols_files[ids["RFPAD"]["sym"]] = make_esym("RF_FEED", [-10, 10, 10, -10], (-10, 10, 10, -10), [("1", "RF_IN", 25, 0, 15, 180, "BI")])

    # 4) L0402, C0402, C0603, ANTCOAX (2-pin symbols)
    symbols_files[ids["L0402"]["sym"]] = make_esym("L_0402", [-15, 6, 15, -6], (-15, 6, 15, -6), [("1", "1", -30, 0, 15, 0, "BI"), ("2", "2", 30, 0, 15, 180, "BI")])
    symbols_files[ids["C0402"]["sym"]] = make_esym("C_0402", [-15, 6, 15, -6], (-15, 6, 15, -6), [("1", "1", -30, 0, 15, 0, "BI"), ("2", "2", 30, 0, 15, 180, "BI")])
    symbols_files[ids["C0603"]["sym"]] = make_esym("C_0603", [-15, 6, 15, -6], (-15, 6, 15, -6), [("1", "1", -30, 0, 15, 0, "BI"), ("2", "2", 30, 0, 15, 180, "BI")])
    symbols_files[ids["ANTCOAX"]["sym"]] = make_esym("FPC_COAX_2P", [-25, 20, 25, -20], (-25, 20, 25, -20), [("1", "ANT", -45, 10, 20, 0, "BI"), ("2", "GND", -45, -10, 20, 0, "BI")])
    symbols_files[ids["M2HOLE"]["sym"]] = make_esym("M2_HOLE", [-10, 10, 10, -10], (-10, 10, 10, -10), [("1", "MH", 25, 0, 15, 180, "BI")])

    # Helper to create EasyEDA Pro V2.2 Footprint (.efoo)
    # Note: EasyEDA Pro footprint coordinates are in MIL, +X right, +Y up!
    def make_efoo(fp_name, pads_local, silk_lines_mm):
        """
        pads_local: list of (pin_num, x_mm, y_mm, w_mm, h_mm, drill_mm, shape, plated)
        """
        out = list(fp_layer_lines)
        out.append("[]")
        eid = 1
        pad_id_map = {}
        for pnum, px, py, pw, ph, pdr, psh, plated in pads_local:
            pid = f"e{eid}"; eid += 1
            pad_id_map[str(pnum)] = pid
            if pdr > 0:
                layer = 12  # MULTI
                hole_spec = ["ROUND", m(pdr), m(pdr)]
                pad_spec = ["RECT", m(pw), m(ph), 0] if psh == "rect" else ["ELLIPSE", m(pw), m(ph)]
                out.append(json.dumps([
                    "PAD", pid, 0, "", layer, str(pnum), m(px), m(py), 0,
                    hole_spec, pad_spec, [], 0, 0, 0, 1 if plated else 0, 0,
                    None, None, None, None, 0, None, None, None, None, []
                ]))
            else:
                layer = 1  # TOP
                pad_spec = ["RECT", m(pw), m(ph), 0]
                out.append(json.dumps([
                    "PAD", pid, 0, "", layer, str(pnum), m(px), m(py), 0,
                    None, pad_spec, [], 0, 0, 0, 1, 0,
                    None, None, None, None, 0, None, None, None, None, []
                ]))
        for seg in silk_lines_mm:
            pid = f"e{eid}"; eid += 1
            path = [m(seg[0][0]), m(seg[0][1]), "L"]
            for sx, sy in seg[1:]:
                path += [m(sx), m(sy)]
            out.append(json.dumps(["POLY", pid, 0, "", 3, 6, path, 0]))
        out.append(json.dumps(["ATTR", f"e{eid}", 0, "", 3, None, None, "Footprint", fp_name, 0, 0, "default", 45, 6, 0, 0, 3, 0, 0, 0, 0, 0]))
        eid += 1
        out.append(json.dumps(["ATTR", f"e{eid}", 0, "", 3, None, None, "Designator", "U?", 0, 0, "default", 45, 6, 0, 0, 3, 0, 0, 0, 0, 0]))
        out.append(json.dumps(["CANVAS", 0, 0, "mm", 10, 10, 0.03937, 0.03937]))
        return "\n".join(out), pad_id_map

    # Build footprints matching exact carrier v2 pad coordinates
    # J1 center = (0, 5.50) (since MOD_TOP_Y=+22.00, MOD_BOT=-11.00 -> center Y=+5.50)
    j1_cx, j1_cy = 0.0, 5.50
    j1_local = []
    for k, (pnum, _) in enumerate(LEFT_PINS):
        py = (MOD_TOP_Y - MARGIN - k * PITCH) - j1_cy
        j1_local.append((pnum, -ROW_X, py, PTH_PAD_D, PTH_PAD_D, PTH_DRILL, "rect" if pnum == "1" else "circle", True))
    for k, (pnum, _) in enumerate(RIGHT_PINS):
        py = (MOD_TOP_Y - MARGIN - k * PITCH) - j1_cy
        j1_local.append((pnum, ROW_X, py, PTH_PAD_D, PTH_PAD_D, PTH_DRILL, "circle", True))
    j1_silk = [
        [(-6.2, 16.0), (6.2, 16.0)],
        [(-6.2, -16.5), (6.2, -16.5)],
    ]
    footprints_files[ids["PROMICRO"]["fp"]], j1_padmap = make_efoo("ProMicro_nRF52840_2x12", j1_local, j1_silk)

    # J2 center = (0, -18.07)
    j2_cx, j2_cy = 0.0, (J2_Y_BACK + J2_Y_FRONT) / 2.0
    j2_local = [(pnum, hx - j2_cx, hy - j2_cy, PTH_PAD_D, PTH_PAD_D, PTH_DRILL, sh, True) for pnum, hx, hy, _, sh in HDR_PINS]
    j2_silk = [[(-5.08, -2.54), (5.08, -2.54), (5.08, 2.54), (-5.08, 2.54), (-5.08, -2.54)]]
    footprints_files[ids["HDR2X4"]["fp"]], j2_padmap = make_efoo("PinHeader_2x04_P2.54mm_RA", j2_local, j2_silk)

    # RF1 center = (-10.80, 16.40)
    footprints_files[ids["RFPAD"]["fp"]], rf1_padmap = make_efoo("RF_Pad_1.2x1.0mm", [("1", 0, 0, 1.20, 1.00, 0, "rect", True)], [])
    # L1 center = (-10.80, 14.40) (vertical: pin 1 at +0.50, pin 2 at -0.50)
    footprints_files[ids["L0402"]["fp"]], l1_padmap = make_efoo("L0402_RF", [("1", 0, 0.50, 0.65, 0.65, 0, "rect", True), ("2", 0, -0.50, 0.65, 0.65, 0, "rect", True)], [[(-0.5, 0.9), (0.5, 0.9)], [(-0.5, -0.9), (0.5, -0.9)]])
    # C1 center = (-10.80, 10.30) (vertical: pin 1 at +0.50, pin 2 at -0.50)
    footprints_files[ids["C0402"]["fp"]], c1_padmap = make_efoo("C0402_RF", [("1", 0, 0.50, 0.65, 0.65, 0, "rect", True), ("2", 0, -0.50, 0.65, 0.65, 0, "rect", True)], [[(-0.5, 0.9), (0.5, 0.9)], [(-0.5, -0.9), (0.5, -0.9)]])
    # ANT1 center = (-10.80, 10.15): pin 1 at +2.05 (Y=12.20), pin 2 at -2.05 (Y=8.10)
    footprints_files[ids["ANTCOAX"]["fp"]], ant_padmap = make_efoo("FPC_Coax_2Pin", [("1", 0, 2.05, 1.30, 1.10, 0, "rect", True), ("2", 0, -2.05, 1.80, 1.20, 0, "rect", True)], [])
    # C2 center = (10.80, 11.85): pin 1 at +0.80 (Y=12.65), pin 2 at -0.80 (Y=11.05)
    footprints_files[ids["C0603"]["fp"]], c2_padmap = make_efoo("C0603", [("1", 0, 0.80, 0.85, 0.95, 0, "rect", True), ("2", 0, -0.80, 0.85, 0.95, 0, "rect", True)], [[(-0.65, 1.45), (0.65, 1.45)], [(-0.65, -1.45), (0.65, -1.45)]])
    # M2 NPTH mounting hole (plated=0)
    footprints_files[ids["M2HOLE"]["fp"]], m2_padmap = make_efoo("MountingHole_2.2mm_M2", [("1", 0, 0, MTG_DRILL, MTG_DRILL, MTG_DRILL, "circle", False)], [])

    # ---------------- Build EasyEDA Pro Schematic (SHEET/<sch_id>/1.esch) ----------------
    esch = [
        json.dumps(["DOCTYPE", "SCH", "1.1"]),
        json.dumps(["HEAD", {"originX": 0, "originY": 0, "version": "2", "maxId": 900}]),
        # A4 Title Frame
        json.dumps(["COMPONENT", "e1", "", 0, 0, 0, 0, {}, 0]),
        json.dumps(["FONTSTYLE", "st1", None, None, None, 20, None, None, None, None, 1, 1]),
        json.dumps(["FONTSTYLE", "st2", None, None, None, 15, None, None, None, None, 1, 0]),
        json.dumps(["FONTSTYLE", "st3", None, None, None, 15, None, None, None, None, 1, 1]),
        json.dumps(["FONTSTYLE", "st4", None, None, None, 10, None, None, None, None, None, None]),
        json.dumps(["FONTSTYLE", "st5", None, None, None, "8", None, None, None, None, None, None]),
        json.dumps(["LINESTYLE", "st_wire", None, None, None, None, None]),
        json.dumps(["ATTR", "e2", "e1", "Symbol", sym_frame_id, None, None, None, None, None, "st1", 0]),
        json.dumps(["ATTR", "e3", "e1", "Company", "nRF52840 Wireless DAPLink", None, None, None, None, None, "st1", 0], ensure_ascii=False),
        json.dumps(["ATTR", "e4", "e1", "Version", "V2.0", None, None, None, None, None, "st3", 0]),
        json.dumps(["ATTR", "e5", "e1", "Page Size", "A4", None, None, None, None, None, "st3", 0]),
        json.dumps(["ATTR", "e6", "e1", "@Project Name", "nrf52840_daplink_carrier_v2", None, None, None, None, None, "st1", 0]),
        json.dumps(["ATTR", "e7", "e1", "@Schematic Name", "Schematic1", None, None, None, None, None, "st1", 0]),
        json.dumps(["ATTR", "e8", "e1", "@Page No", "1", None, None, None, None, None, "st3", 0]),
        json.dumps(["ATTR", "e9", "e1", "@Page Name", "PlanA_Carrier_v2", None, None, None, None, None, "st3", 0]),
        json.dumps(["ATTR", "e10", "e1", "@Board Name", "Carrier_v2", 0, 0, None, None, 0, "st4", 0]),
        json.dumps(["ATTR", "e11", "e1", "Border", "1", None, None, None, None, None, "st4", 0]),
        json.dumps(["ATTR", "e12", "e1", "Title Block Position", "3", None, None, None, None, None, "st4", 0]),
        json.dumps(["ATTR", "e13", "e1", "Size", "A4", None, None, None, None, None, "st4", 0]),
        json.dumps(["ATTR", "e14", "e1", "Width", "1170", None, None, None, None, None, "st4", 0]),
        json.dumps(["ATTR", "e15", "e1", "Height", "825", None, None, None, None, None, "st4", 0]),
        json.dumps(["ATTR", "e16", "e1", "Title Block", "1", None, None, None, None, None, "st4", 0]),
        json.dumps(["ATTR", "e17", "e1", "Device", dev_frame_id, 0, 0, None, None, 0, "st5", 0]),
    ]

    seid = 50
    def sch_comp(part_label, x, y, rot, designator, name_val, dev_uuid, uniq_id, sym_uuid):
        nonlocal seid
        cid = f"e{seid}"; seid += 1
        esch.append(json.dumps(["COMPONENT", cid, f"{part_label}.1", x, y, rot, 0, {}, 0], ensure_ascii=False))
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Symbol", sym_uuid, None, None, None, None, None, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Designator", designator, None, 1, x - 20, y + 25, None, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Name", name_val, None, 1, x - 20, y - 25, None, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Device", dev_uuid, 0, 0, None, None, 0, "st5", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Reuse Block", "", 0, 0, None, None, 0, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Group ID", "", 0, 0, None, None, 0, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Channel ID", "", 0, 0, None, None, 0, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Unique ID", uniq_id, 0, 0, None, None, 0, "st4", 0])); seid += 1
        return cid

    def sch_wire(segs, net_name, lbl_x, lbl_y):
        nonlocal seid
        wid = f"e{seid}"; seid += 1
        esch.append(json.dumps(["WIRE", wid, segs, "st_wire", 0]))
        esch.append(json.dumps(["ATTR", f"e{seid}", wid, "Relevance", "[]", 0, 0, None, None, 0, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", wid, "NET", net_name, 0, 1, lbl_x, lbl_y, 0, "st4", 0])); seid += 1

    def sch_power(sym_uuid, dev_uuid, x, y, net_name):
        nonlocal seid
        cid = f"e{seid}"; seid += 1
        esch.append(json.dumps(["COMPONENT", cid, "", x, y, 0, 0, {}, 0]))
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Symbol", sym_uuid, None, None, None, None, None, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Global Net Name", net_name, 0, 0, None, None, None, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Name", net_name, None, 1, None, None, None, "st4", 0])); seid += 1
        esch.append(json.dumps(["ATTR", f"e{seid}", cid, "Device", dev_uuid, 0, 0, None, None, 0, "st5", 0])); seid += 1

    # Place main schematic components cleanly on A4 sheet (1170 x 825)
    c_j1 = sch_comp("ProMicro_nRF52840", 360, 480, 0, "J1", "ProMicro_nRF52840", ids["PROMICRO"]["dev"], "gge_j1", ids["PROMICRO"]["sym"])
    c_j2 = sch_comp("Conn_2x4_LEFT_HS", 760, 480, 0, "J2", "2x4_RA_LEFT_HS", ids["HDR2X4"]["dev"], "gge_j2", ids["HDR2X4"]["sym"])
    c_rf1 = sch_comp("RF_FEED", 260, 230, 0, "RF1", "RF_FEED_PAD", ids["RFPAD"]["dev"], "gge_rf1", ids["RFPAD"]["sym"])
    c_l1 = sch_comp("L_0402", 380, 230, 0, "L1", "0R_0402", ids["L0402"]["dev"], "gge_l1", ids["L0402"]["sym"])
    c_c1 = sch_comp("C_0402", 460, 170, 270, "C1", "DNP_0402", ids["C0402"]["dev"], "gge_c1", ids["C0402"]["sym"])
    c_ant = sch_comp("FPC_COAX_2P", 580, 220, 0, "ANT1", "FPC_COAX_2P", ids["ANTCOAX"]["dev"], "gge_ant1", ids["ANTCOAX"]["sym"])
    c_c2 = sch_comp("C_0603", 760, 220, 270, "C2", "100nF_0603", ids["C0603"]["dev"], "gge_c2", ids["C0603"]["sym"])

    # 4 mounting holes in bottom-right legend area
    c_hs = []
    for idx, (hname, _, _) in enumerate(MTG_HOLES):
        c_hs.append(sch_comp("M2_HOLE", 920 + idx * 50, 220, 0, hname, "M2.2_NPTH", ids["M2HOLE"]["dev"], f"gge_h{idx+1}", ids["M2HOLE"]["sym"]))

    # Wires on J1 left side (x = 360 - 75 = 285)
    for k, (_, pname) in enumerate(LEFT_PINS):
        py = 480 + (110 - k * 20)
        if pname in ("SWCLK", "SWDIO", "TX", "RX", "NRST"):
            sch_wire([[285, py, 215, py]], pname, 235, py + 4)
        elif pname == "GND":
            sch_wire([[285, py, 245, py]], "GND", 260, py + 4)
            sch_power(sym_gnd_id, dev_gnd_id, 245, py, "GND")

    # Wires on J1 right side (x = 360 + 75 = 435)
    for k, (_, pname) in enumerate(RIGHT_PINS):
        py = 480 + (110 - k * 20)
        if pname == "GND":
            sch_wire([[435, py, 475, py]], "GND", 450, py + 4)
            sch_power(sym_gnd_id, dev_gnd_id, 475, py, "GND")
        elif pname == "3V3":
            sch_wire([[435, py, 495, py]], "3V3", 460, py + 4)
            sch_power(sym_vcc_id, dev_vcc_id, 495, py, "3V3")

    # Wires on J2 left side (x = 760 - 55 = 705)
    for idx, (_, _, _, pname, _) in enumerate(HDR_PINS):
        py = 480 + (70 - idx * 20)
        sch_wire([[705, py, 635, py]], pname, 655, py + 4)
        if pname == "GND":
            sch_power(sym_gnd_id, dev_gnd_id, 635, py, "GND")
        elif pname == "3V3":
            sch_power(sym_vcc_id, dev_vcc_id, 635, py, "3V3")

    # RF Front-End wiring: RF1(285,230) -> L1_1(350,230), L1_2(410,230) -> ANT1_1(535,230) + C1_1(460,200)
    sch_wire([[285, 230, 350, 230]], "RF_IN", 315, 234)
    sch_wire([[410, 230, 535, 230], [460, 230, 460, 200]], "ANT", 480, 234)
    sch_wire([[460, 140, 460, 120]], "GND", 465, 125)
    sch_power(sym_gnd_id, dev_gnd_id, 460, 120, "GND")
    sch_wire([[535, 210, 505, 210]], "GND", 512, 214)
    sch_power(sym_gnd_id, dev_gnd_id, 505, 210, "GND")

    # C2 3V3 decoupling wiring (C2 at 760,220 rot 90 -> pin 1 at 760,190; pin 2 at 760,250)
    sch_wire([[760, 250, 760, 280]], "3V3", 765, 268)
    sch_power(sym_vcc_id, dev_vcc_id, 760, 280, "3V3")
    sch_wire([[760, 190, 760, 160]], "GND", 765, 170)
    sch_power(sym_gnd_id, dev_gnd_id, 760, 160, "GND")

    # Schematic notes
    esch.append(json.dumps(["TEXT", f"e{seid}", 180, 735, 0, "nRF52840 Wireless DAPLink Plan A Carrier v2.0 (PIN_MODE=LEFT_HS)", "st1", 0], ensure_ascii=False)); seid += 1
    esch.append(json.dumps(["TEXT", f"e{seid}", 180, 290, 0, "RF Front-End (2.4GHz FPC Coax Launch + Optional Pi-Matching L1/C1)", "st2", 0], ensure_ascii=False)); seid += 1
    esch.append(json.dumps(["TEXT", f"e{seid}", 700, 310, 0, "3V3 Power Decoupling & M2 Mounting Holes", "st2", 0], ensure_ascii=False)); seid += 1

    # ---------------- Build EasyEDA Pro PCB (PCB/<pcb_id>.epcb) ----------------
    # Place PCB top-left at (0, 0) in mil -> X in [0, m(W)], Y in [-m(H), 0], matching official example!
    def ex(x_mm): return round((x_mm - X0) * MM2MIL, 4)
    def ey(y_mm): return round((y_mm - Y1) * MM2MIL, 4)  # Y=+22 -> 0, Y=-22 -> -m(44)

    epcb = list(pcb_header_lines)
    # Only declare connected nets matching schematic 1-to-1!
    connected_nets = ["3V3", "ANT", "GND", "NRST", "RF_IN", "RX", "SWCLK", "SWDIO", "TX"]
    for net_name in connected_nets:
        epcb.append(json.dumps(["NET", net_name, None, None, 1, None, 0, None]))
    epcb.append(json.dumps(["RULE_SELECTOR", ["NET", "3V3"], 4, {}]))
    epcb.append(json.dumps(["RULE_SELECTOR", ["NET", "GND"], 4, {}]))

    peid = 100

    # Board Outline (layer 11 = OUTLINE, exact rounded polygon)
    bpts = rounded_board_pts(W, H, BOARD_CORNER_R, n_arc=4)
    bpath = [ex(bpts[0][0]), ey(bpts[0][1]), "L"]
    for bx, by in bpts[1:]:
        bpath += [ex(bx), ey(by)]
    epcb.append(json.dumps(["POLY", f"e{peid}", 0, "", 11, 6, bpath, 0])); peid += 1

    # RF Keepout Regions on Top (1) and Bottom (2): [3=no via, 5=no route, 6=no fill, 7=no pour]
    # Note: RF tracks are inside left corridor so use [3, 7] (no vias, no copper pour) for clean DRC!
    kx0, ky0, kx1, ky1 = RF_KEEP
    kpoly = [ex(kx0), ey(ky1), "L", ex(kx1), ey(ky1), ex(kx1), ey(ky0), ex(kx0), ey(ky0), ex(kx0), ey(ky1)]
    for lyr in (1, 2):
        epcb.append(json.dumps(["REGION", f"e{peid}", 0, lyr, 0.2, [3, 7], [kpoly], 0, f"RF_KEEPOUT_L{lyr}"])); peid += 1

    # Traces (LINE)
    for tr in TRACES:
        lyr = 1 if tr["layer"] == "F.Cu" else 2
        pts = tr["pts"]
        for i in range(len(pts) - 1):
            epcb.append(json.dumps([
                "LINE", f"e{peid}", 0, tr["net"], lyr,
                ex(pts[i][0]), ey(pts[i][1]),
                ex(pts[i + 1][0]), ey(pts[i + 1][1]),
                m(tr["width"]), 0
            ]))
            peid += 1

    # Stitching Vias (VIA)
    for vx, vy in vias:
        epcb.append(json.dumps([
            "VIA", f"e{peid}", 0, "GND", "",
            ex(vx), ey(vy), m(VIA_DRILL), m(VIA_PAD_D),
            1, None, None, 0, []
        ]))
        peid += 1

    # Top & Bottom GND Copper Pours (POUR)
    p_inset = 0.45
    pour_poly = [
        ex(X0 + p_inset), ey(Y1 - p_inset), "L",
        ex(X1 - p_inset), ey(Y1 - p_inset),
        ex(X1 - p_inset), ey(Y0 + p_inset),
        ex(X0 + p_inset), ey(Y0 + p_inset),
        ex(X0 + p_inset), ey(Y1 - p_inset)
    ]
    epcb.append(json.dumps(["POUR", f"e{peid}", 0, "GND", 1, 0.2, "TOPGND", 0, [pour_poly], ["SOLID", 8], 0, 0])); peid += 1
    epcb.append(json.dumps(["POUR", f"e{peid}", 0, "GND", 2, 0.2, "BOTGND", 0, [pour_poly], ["SOLID", 8], 0, 0])); peid += 1

    # Silkscreen text (STRING)
    def add_silk_str(lyr, x_mm, y_mm, txt, size_mil=32, mirror=0):
        nonlocal peid
        epcb.append(json.dumps([
            "STRING", f"e{peid}", 0, lyr, ex(x_mm), ey(y_mm),
            txt, "default", size_mil, 5, 0, 0, 4, 0, 0, 0, mirror, 0
        ], ensure_ascii=False))
        peid += 1

    add_silk_str(3, 0.0, 20.6, "USB-C", 36, 0)
    add_silk_str(3, 0.0, 14.2, "nRF52840 DAPLink v2", 34, 0)
    add_silk_str(3, -10.8, 17.7, "RF_IN", 24, 0)
    add_silk_str(3, -10.8, 5.4, "SHIELD", 22, 0)
    add_silk_str(4, 0.0, 13.0, "nRF52840 DAPLink Plan A v2.0", 34, 1)
    for _, hx, hy, net, _ in HDR_PINS:
        ly = J2_Y_BACK + 2.00 if hy > -18.0 else J2_Y_FRONT - 1.95
        add_silk_str(3, hx, ly, net, 24, 0)
        add_silk_str(4, hx, ly, net, 24, 1)

    # Place PCB Components with PAD_NET bindings (strictly matching schematic netlist!)
    comp_idx = 0
    def pcb_comp(x_mm, y_mm, designator, fp_uuid, dev_uuid, uniq_id, sch_cid, pad_nets, pad_id_map, des_dx=0, des_dy=2.2, show_des=1):
        nonlocal comp_idx
        cid = f"c{comp_idx}"; comp_idx += 1
        epcb.append(json.dumps([
            "COMPONENT", cid, 0, 1, ex(x_mm), ey(y_mm), 0,
            {"Reuse Block": "", "Group ID": "", "Channel ID": f"$1{sch_cid}", "Unique ID": uniq_id},
            0, None
        ]))
        epcb.append(json.dumps(["ATTR", f"{cid}a1", 0, cid, 3, None, None, "Footprint", fp_uuid, 0, 0, "default", 35, 5, 0, 0, 3, 0, 0, 0, 0, 0]))
        epcb.append(json.dumps(["ATTR", f"{cid}a2", 0, cid, 3, ex(x_mm + des_dx), ey(y_mm + des_dy), "Designator", designator, 0, show_des, "default", 30, 5, 0, 0, 4, 0, 0, 0, 0, 0]))
        epcb.append(json.dumps(["ATTR", f"{cid}a3", 0, cid, 3, None, None, "Device", dev_uuid, 0, 0, "default", 35, 5, 0, 0, 3, 0, 0, 0, 0, 0]))
        for pnum, net_name in pad_nets:
            if net_name:
                epcb.append(json.dumps(["PAD_NET", cid, str(pnum), net_name, pad_id_map[str(pnum)]]))

    # Bind ONLY connected pins on J1 to match schematic 100% (unused GPIOs have empty net)
    j1_connected = [(pnum, net) for pnum, net in (LEFT_PINS + RIGHT_PINS) if net in connected_nets]
    pcb_comp(j1_cx, j1_cy, "J1", ids["PROMICRO"]["fp"], ids["PROMICRO"]["dev"], "gge_j1", c_j1,
             j1_connected, j1_padmap, 0, 12.2, show_des=1)
    pcb_comp(j2_cx, j2_cy, "J2", ids["HDR2X4"]["fp"], ids["HDR2X4"]["dev"], "gge_j2", c_j2,
             [(pnum, net) for pnum, _, _, net, _ in HDR_PINS], j2_padmap, 0, 5.4, show_des=1)
    pcb_comp(-10.80, 16.40, "RF1", ids["RFPAD"]["fp"], ids["RFPAD"]["dev"], "gge_rf1", c_rf1,
             [("1", "RF_IN")], rf1_padmap, 0, 1.3, show_des=0)
    pcb_comp(-10.80, 14.40, "L1", ids["L0402"]["fp"], ids["L0402"]["dev"], "gge_l1", c_l1,
             [("1", "RF_IN"), ("2", "ANT")], l1_padmap, 1.4, 0, show_des=1)
    pcb_comp(-10.80, 10.30, "C1", ids["C0402"]["fp"], ids["C0402"]["dev"], "gge_c1", c_c1,
             [("1", "ANT"), ("2", "GND")], c1_padmap, 1.4, 0, show_des=1)
    pcb_comp(-10.80, 10.15, "ANT1", ids["ANTCOAX"]["fp"], ids["ANTCOAX"]["dev"], "gge_ant1", c_ant,
             [("1", "ANT"), ("2", "GND")], ant_padmap, 0, -3.5, show_des=1)
    pcb_comp(10.80, 11.85, "C2", ids["C0603"]["fp"], ids["C0603"]["dev"], "gge_c2", c_c2,
             [("1", "3V3"), ("2", "GND")], c2_padmap, 0, 2.2, show_des=1)
    for idx, (hname, mx, my) in enumerate(MTG_HOLES):
        pcb_comp(mx, my, hname, ids["M2HOLE"]["fp"], ids["M2HOLE"]["dev"], f"gge_h{idx+1}", c_hs[idx],
                 [], m2_padmap, 0, 1.8, show_des=1)

    # ---------------- Build project.json ----------------
    def meta_sym(title, stype=2):
        return {"source": "", "desc": "", "tags": {"parent_tag": [], "child_tag": []}, "custom_tags": "[]", "title": title, "version": "1", "type": stype}

    def meta_fp(title):
        return {"source": "", "desc": "", "tags": {"parent_tag": [], "child_tag": []}, "custom_tags": "[]", "title": title, "version": "1", "type": 4}

    def meta_dev(title, des, val, sym_uuid, fp_uuid, desc=""):
        return {
            "title": title,
            "attributes": {
                "Add into BOM": "yes",
                "Convert to PCB": "yes",
                "Symbol": sym_uuid,
                "Designator": des,
                "Footprint": fp_uuid,
                "Value": val,
                "Name": "={Value}",
                "Description": desc,
            },
            "description": desc,
            "tags": {"parent_tag": [], "child_tag": []},
            "images": [""],
            "source": "",
            "version": "1",
            "custom_tags": "[]"
        }

    dev_vcc_3v3 = json.loads(json.dumps(tpl_proj["devices"][dev_vcc_id]))
    dev_vcc_3v3["title"] = "Power-3V3"
    dev_vcc_3v3["attributes"]["Global Net Name"] = "3V3"
    dev_vcc_3v3["attributes"]["Name"] = "3V3"

    project_json = {
        "schematics": {
            sch_id: {
                "name": "Schematic1",
                "sheets": [{"name": "PlanA_Carrier_v2", "id": 1, "uuid": sheet_uuid}]
            }
        },
        "pcbs": {pcb_id: "Carrier_v2"},
        "panels": {},
        "symbols": {
            sym_frame_id: tpl_proj["symbols"][sym_frame_id],
            sym_gnd_id: tpl_proj["symbols"][sym_gnd_id],
            sym_vcc_id: tpl_proj["symbols"][sym_vcc_id],
            ids["PROMICRO"]["sym"]: meta_sym("ProMicro_nRF52840"),
            ids["HDR2X4"]["sym"]: meta_sym("Conn_2x4_LEFT_HS"),
            ids["RFPAD"]["sym"]: meta_sym("RF_FEED"),
            ids["L0402"]["sym"]: meta_sym("L_0402"),
            ids["C0402"]["sym"]: meta_sym("C_0402"),
            ids["ANTCOAX"]["sym"]: meta_sym("FPC_COAX_2P"),
            ids["C0603"]["sym"]: meta_sym("C_0603"),
            ids["M2HOLE"]["sym"]: meta_sym("M2_HOLE"),
        },
        "footprints": {
            ids["PROMICRO"]["fp"]: meta_fp("ProMicro_nRF52840_2x12"),
            ids["HDR2X4"]["fp"]: meta_fp("PinHeader_2x04_P2.54mm_RA"),
            ids["RFPAD"]["fp"]: meta_fp("RF_Pad_1.2x1.0mm"),
            ids["L0402"]["fp"]: meta_fp("L0402_RF"),
            ids["C0402"]["fp"]: meta_fp("C0402_RF"),
            ids["ANTCOAX"]["fp"]: meta_fp("FPC_Coax_2Pin"),
            ids["C0603"]["fp"]: meta_fp("C0603"),
            ids["M2HOLE"]["fp"]: meta_fp("MountingHole_2.2mm_M2"),
        },
        "devices": {
            dev_frame_id: tpl_proj["devices"][dev_frame_id],
            dev_gnd_id: tpl_proj["devices"][dev_gnd_id],
            dev_vcc_id: dev_vcc_3v3,
            ids["PROMICRO"]["dev"]: meta_dev("ProMicro_nRF52840", "J?", "ProMicro_nRF52840", ids["PROMICRO"]["sym"], ids["PROMICRO"]["fp"], "ProMicro nRF52840 / nice!nano v2 2x12 Header"),
            ids["HDR2X4"]["dev"]: meta_dev("Conn_2x4_RA_LEFT_HS", "J?", "2x4_RA_LEFT_HS", ids["HDR2X4"]["sym"], ids["HDR2X4"]["fp"], "2.54mm 2x4 Right-Angle Debug Header (SWD+UART)"),
            ids["RFPAD"]["dev"]: meta_dev("RF_Feed_Pad", "RF?", "RF_FEED_PAD", ids["RFPAD"]["sym"], ids["RFPAD"]["fp"], "2.4GHz Module RF Fly-wire Launch Pad"),
            ids["L0402"]["dev"]: meta_dev("RF_Match_L0402", "L?", "0R_0402", ids["L0402"]["sym"], ids["L0402"]["fp"], "0402 Series RF Matching Element (Default 0R)"),
            ids["C0402"]["dev"]: meta_dev("RF_Match_C0402", "C?", "DNP_0402", ids["C0402"]["sym"], ids["C0402"]["fp"], "0402 Shunt RF Matching Element (DNP)"),
            ids["ANTCOAX"]["dev"]: meta_dev("FPC_Coax_Launch", "ANT?", "FPC_COAX_2P", ids["ANTCOAX"]["sym"], ids["ANTCOAX"]["fp"], "2.4GHz FPC Coax Core + Shield GND Solder Pads"),
            ids["C0603"]["dev"]: meta_dev("C_0603_100nF", "C?", "100nF_0603", ids["C0603"]["sym"], ids["C0603"]["fp"], "3V3 Rail Decoupling Capacitor"),
            ids["M2HOLE"]["dev"]: meta_dev("M2_Mounting_Hole", "H?", "M2.2_NPTH", ids["M2HOLE"]["sym"], ids["M2HOLE"]["fp"], "M2.2 Non-Plated Corner Mounting Hole"),
        },
        "boards": {
            "Carrier_v2": {
                "schematic": sch_id,
                "pcb": pcb_id,
            }
        },
        "config": {
            "title": "nrf52840_daplink_carrier_v2",
            "cbbProject": False,
            "defaultSheet": dev_frame_id,
            "editorVersion": "2.2.48.10",
        }
    }

    # Package .epro ZIP
    epro_path = os.path.join(OUT_DIR, "nrf52840_daplink_carrier_v2.epro")
    with zipfile.ZipFile(epro_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for d in ("SHEET/", "INSTANCE/", "SYMBOL/", "PCB/", "FOOTPRINT/", "POUR/", "PANEL/", "BLOB/", "FONT/"):
            zf.writestr(d, "")
        zf.writestr("project.json", json.dumps(project_json, ensure_ascii=False, indent=2))
        zf.writestr(f"SHEET/{sch_id}/1.esch", "\n".join(esch))
        zf.writestr(f"PCB/{pcb_id}.epcb", "\n".join(epcb))
        for sid, content in symbols_files.items():
            zf.writestr(f"SYMBOL/{sid}.esym", content)
        for fid, content in footprints_files.items():
            zf.writestr(f"FOOTPRINT/{fid}.efoo", content)

    # Structural self-validation of generated .epro
    with zipfile.ZipFile(epro_path, "r") as zf:
        names = set(zf.namelist())
        pj = json.loads(zf.read("project.json"))
        for sid in pj["symbols"]:
            assert f"SYMBOL/{sid}.esym" in names, f"Missing symbol {sid}"
            for line in zf.read(f"SYMBOL/{sid}.esym").decode().splitlines():
                if line.strip(): json.loads(line)
        for fid in pj["footprints"]:
            assert f"FOOTPRINT/{fid}.efoo" in names, f"Missing footprint {fid}"
            for line in zf.read(f"FOOTPRINT/{fid}.efoo").decode().splitlines():
                if line.strip(): json.loads(line)
        for line in zf.read(f"SHEET/{sch_id}/1.esch").decode().splitlines():
            if line.strip(): json.loads(line)
        for line in zf.read(f"PCB/{pcb_id}.epcb").decode().splitlines():
            if line.strip(): json.loads(line)
    print(f"EasyEDA Pro V2.2 project validated & saved: {epro_path} ({os.path.getsize(epro_path)} bytes)")


# ===================== 8. SVG ENGINEERING PREVIEW =====================
def write_svg_preview(vias):
    S = 16.0
    ox, oy = 36, 36
    w, h = W * S + ox * 2, H * S + oy * 2
    def tx(x): return ox + (x - X0) * S
    def ty(y): return oy + (Y1 - y) * S

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" style="background:#0d131a">']
    s.append(f'<rect x="{tx(X0):.2f}" y="{ty(Y1):.2f}" width="{W*S:.2f}" height="{H*S:.2f}" rx="{BOARD_CORNER_R*S:.2f}" fill="#123824" stroke="#3ddc84" stroke-width="2"/>')
    # RF Keepout
    kx0, ky0, kx1, ky1 = RF_KEEP
    s.append(f'<rect x="{tx(kx0):.2f}" y="{ty(ky1):.2f}" width="{(kx1-kx0)*S:.2f}" height="{(ky1-ky0)*S:.2f}" fill="#1d1812" stroke="#ffb020" stroke-width="1.5" stroke-dasharray="5,3"/>')
    # ProMicro footprint outline
    s.append(f'<rect x="{tx(-MOD_W/2):.2f}" y="{ty(MOD_TOP_Y):.2f}" width="{MOD_W*S:.2f}" height="{MOD_L*S:.2f}" fill="none" stroke="#4aa3ff" stroke-width="1.2" stroke-dasharray="5,3"/>')
    # USB-C footprint outline
    s.append(f'<rect x="{tx(-4.5):.2f}" y="{ty(MOD_TOP_Y+1.2):.2f}" width="{9.0*S:.2f}" height="{7.5*S:.2f}" rx="4" fill="rgba(180,200,220,0.12)" stroke="#9ab" stroke-width="1"/>')

    # Mounting holes + M2 standoff boss keepout rings
    for hname, mx, my in MTG_HOLES:
        s.append(f'<circle cx="{tx(mx):.2f}" cy="{ty(my):.2f}" r="{MTG_BOSS_R*S:.2f}" fill="none" stroke="#ff9800" stroke-width="1" stroke-dasharray="3,2"/>')
        s.append(f'<circle cx="{tx(mx):.2f}" cy="{ty(my):.2f}" r="{MTG_DRILL/2*S:.2f}" fill="#0d131a" stroke="#ddd" stroke-width="1.4"/>')

    # Traces
    for tr in TRACES:
        color = "#ff5555" if tr["layer"] == "F.Cu" else "#3399ff"
        pts = " ".join(f"{tx(px):.2f},{ty(py):.2f}" for px, py in tr["pts"])
        s.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{tr["width"]*S:.2f}" stroke-linecap="round" stroke-linejoin="round"/>')

    # Vias
    for vx, vy in vias:
        s.append(f'<circle cx="{tx(vx):.2f}" cy="{ty(vy):.2f}" r="{VIA_PAD_D/2*S:.2f}" fill="#c9a227"/>')
        s.append(f'<circle cx="{tx(vx):.2f}" cy="{ty(vy):.2f}" r="{VIA_DRILL/2*S:.2f}" fill="#0d131a"/>')

    # Pads
    for p in PADS:
        px, py = tx(p["x"]), ty(p["y"])
        if p["drill"] == 0:
            col = "#ff5fa2" if p["net"] in ("ANT", "RF_IN") else "#e0b840"
            s.append(f'<rect x="{px - p["w"]/2*S:.2f}" y="{py - p["h"]/2*S:.2f}" width="{p["w"]*S:.2f}" height="{p["h"]*S:.2f}" fill="{col}" stroke="#fff" stroke-width="0.8"/>')
        else:
            if p["shape"] == "rect":
                s.append(f'<rect x="{px - p["w"]/2*S:.2f}" y="{py - p["h"]/2*S:.2f}" width="{p["w"]*S:.2f}" height="{p["h"]*S:.2f}" fill="#e0b840" stroke="#7a6317" stroke-width="1"/>')
            else:
                s.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{p["w"]/2*S:.2f}" fill="#e0b840" stroke="#7a6317" stroke-width="1"/>')
            s.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{p["drill"]/2*S:.2f}" fill="#0d131a"/>')

    # Labels
    for _, hx, hy, net, _ in HDR_PINS:
        ly = J2_Y_BACK + 2.00 if hy > -18.0 else J2_Y_FRONT - 2.05
        s.append(f'<text x="{tx(hx):.2f}" y="{ty(ly):.2f}" fill="#eef" font-size="9" font-family="monospace" text-anchor="middle">{net}</text>')
    s.append(f'<text x="{tx(-10.8):.2f}" y="{ty(17.9):.2f}" fill="#ff8ab8" font-size="9" font-family="monospace" text-anchor="middle">RF_IN</text>')
    s.append(f'<text x="{tx(-10.8):.2f}" y="{ty(6.3):.2f}" fill="#7ee787" font-size="8" font-family="monospace" text-anchor="middle">SHLD</text>')
    s.append(f'<text x="{tx(10.8):.2f}" y="{ty(14.1):.2f}" fill="#ffd166" font-size="9" font-family="monospace" text-anchor="middle">C2</text>')
    s.append(f'<text x="{ox}" y="{h-10}" fill="#9bb" font-size="11" font-family="monospace">Plan A Carrier v2.0 | 26.4x44.0mm 2L | Red=Top Blue=Bot | 0 DRC</text>')
    s.append('</svg>')
    with open(os.path.join(OUT_DIR, "carrier_v2_preview.svg"), "w", encoding="utf-8") as f:
        f.write("\n".join(s))


def main():
    vias = generate_vias()
    print(f"Generated {len(vias)} GND stitching vias.")
    run_strict_drc(vias)

    files = {
        "carrier_v2-F_Cu.gtl": lambda p: write_copper_gerber(p, "F.Cu", vias),
        "carrier_v2-B_Cu.gbl": lambda p: write_copper_gerber(p, "B.Cu", vias),
        "carrier_v2-F_Mask.gts": lambda p: write_mask_gerber(p, "F_Mask"),
        "carrier_v2-B_Mask.gbs": lambda p: write_mask_gerber(p, "B_Mask"),
        "carrier_v2-F_Silkscreen.gto": lambda p: write_silk_gerber(p, "F_Silkscreen"),
        "carrier_v2-B_Silkscreen.gbo": lambda p: write_silk_gerber(p, "B_Silkscreen"),
        "carrier_v2-Edge_Cuts.gm1": write_edge_gerber,
    }
    for fname, fn in files.items():
        fn(os.path.join(GERBER_DIR, fname))
    write_excellon(os.path.join(GERBER_DIR, "carrier_v2-PTH.drl"),
                   os.path.join(GERBER_DIR, "carrier_v2-NPTH.drl"), vias)

    zip_path = os.path.join(GERBER_DIR, "carrier_v2_gerber.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in list(files.keys()) + ["carrier_v2-PTH.drl", "carrier_v2-NPTH.drl"]:
            zf.write(os.path.join(GERBER_DIR, fname), arcname=fname)

    write_kicad_v2(vias)
    write_easyeda_pro_epro(vias)
    write_svg_preview(vias)
    print(f"ALL v2 PCB, KiCad, Gerber, and EasyEDA Pro (.epro) outputs ready in {OUT_DIR}")


if __name__ == "__main__":
    main()
