# -*- coding: utf-8 -*-
"""A 方案载板布局生成器（v0 机械验证版 / v1 天线版）

输出：SVG 预览 + DXF（KiCad / 立创 EDA 可导入）
坐标：原点 = 板子几何中心，单位 mm，Y 轴向上

用法：
    python gen_carrier_layout.py            # 同时生成 v0 和 v1
    python gen_carrier_layout.py v1         # 只生成 v1
"""
import os
import sys

# ---------------- 几何参数 ----------------
W, H = 17.78, 42.0
X0, X1 = -W / 2, W / 2
Y0, Y1 = -H / 2, H / 2

ROW_X = 7.62          # 模块两排焊盘的行距/2
PITCH = 2.54
MOD_L = 33.0
MARGIN = (MOD_L - PITCH * 11) / 2

PAD_D = 1.8
HDR_D = 1.8
ANT = (-4.8, 20.2)     # v1 天线焊盘中心
ANT_S = 1.4
KEEP = (-6.5, 19.2, -3.0, 21.0)
HOLES = [(-6.5, -18.5), (6.5, -18.5)]
HOLE_D = 2.2

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def build(variant):
    g = {'name': variant, 'pads': [], 'hdr': [], 'holes': HOLES, 'ant': None, 'keep': None}

    # 模块 2x12
    for sx in (-1, 1):
        for k in range(12):
            g['pads'].append((sx * ROW_X, Y1 - MARGIN - k * PITCH))

    # 2x4 排针
    g['hdr'] = [(x, y) for x in (-3.81, -1.27, 1.27, 3.81) for y in (-17.0, -14.46)]

    if variant == 'v1':
        g['ant'] = ANT
        g['keep'] = KEEP
    return g


def gen_svg(g, path):
    S, ox, oy = 14.0, 20, 20
    w, h = W * S + ox * 2, H * S + ox * 2

    def tx(x): return ox + (x - X0) * S
    def ty(y): return oy + (Y1 - y) * S

    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" style="background:#111">' % (w, h)]
    p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#1b3a2b" stroke="#3ddc84" stroke-width="1.6"/>'
             % (tx(X0), ty(Y1), W * S, H * S))

    if g['keep']:
        kx0, ky0, kx1, ky1 = g['keep']
        p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#3a2a10" stroke="#ffb020" '
                 'stroke-width="1.4" stroke-dasharray="6,4"/>'
                 % (tx(kx0), ty(ky1), (kx1 - kx0) * S, (ky1 - ky0) * S))

    p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="#4aa3ff" '
             'stroke-width="1.2" stroke-dasharray="3,3"/>' % (tx(X0), ty(Y1), W * S, MOD_L * S))
    p.append('<text x="%.2f" y="%.2f" fill="#4aa3ff" font-size="12" font-family="monospace">ProMicro</text>'
             % (tx(X0) + 10, ty(Y1) + MOD_L * S / 2))

    def circ(x, y, d, fill, stroke):
        p.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" stroke-width="1"/>'
                 % (tx(x), ty(y), d / 2 * S, fill, stroke))

    for x, y in g['pads']:
        circ(x, y, PAD_D, '#c9a227', '#7a6317')
    for x, y in g['hdr']:
        circ(x, y, HDR_D, '#d05a5a', '#7a2f2f')
    for x, y in g['holes']:
        circ(x, y, HOLE_D, '#111', '#dddddd')

    if g['ant']:
        ax, ay = g['ant']
        p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#ff5fa2" stroke="#fff" stroke-width="1"/>'
                 % (tx(ax - ANT_S / 2), ty(ay + ANT_S / 2), ANT_S * S, ANT_S * S))
        p.append('<text x="%.2f" y="%.2f" fill="#ff5fa2" font-size="12" font-family="monospace">ANT</text>'
                 % (tx(ax) + 12, ty(ay) + 4))

    p.append('<text x="%.2f" y="%.2f" fill="#888" font-size="11" font-family="monospace">%s  17.78 x 42.0 mm  2L  %s</text>'
             % (ox, h - 8, g['name'].upper(),
                'with ANT pad' if g['ant'] else 'mechanical only'))
    p.append('</svg>')
    open(path, 'w', encoding='utf-8').write('\n'.join(p))


def gen_dxf(g, path):
    L = ['0\nSECTION\n2\nENTITIES']

    def line(x1, y1, x2, y2, lay):
        L.append('0\nLINE\n8\n%s\n10\n%.3f\n20\n%.3f\n11\n%.3f\n21\n%.3f' % (lay, x1, y1, x2, y2))

    def circle(x, y, r, lay):
        L.append('0\nCIRCLE\n8\n%s\n10\n%.3f\n20\n%.3f\n40\n%.3f' % (lay, x, y, r))

    def rect(x0, y0, x1, y1, lay):
        line(x0, y0, x1, y0, lay); line(x1, y0, x1, y1, lay)
        line(x1, y1, x0, y1, lay); line(x0, y1, x0, y0, lay)

    rect(X0, Y0, X1, Y1, 'OUTLINE')
    if g['keep']:
        rect(*g['keep'], 'KEEPOUT')
    if g['ant']:
        ax, ay = g['ant']
        rect(ax - ANT_S / 2, ay - ANT_S / 2, ax + ANT_S / 2, ay + ANT_S / 2, 'PAD_ANT')
    for x, y in g['pads']:
        circle(x, y, PAD_D / 2, 'PADS_MODULE')
    for x, y in g['hdr']:
        circle(x, y, HDR_D / 2, 'PADS_HEADER')
    for x, y in g['holes']:
        circle(x, y, HOLE_D / 2, 'HOLES')

    L.append('0\nENDSEC\n0\nEOF')
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    variants = [sys.argv[1]] if len(sys.argv) > 1 else ['v0', 'v1']
    for v in variants:
        g = build(v)
        gen_svg(g, os.path.join(OUT_DIR, 'carrier_%s.svg' % v))
        gen_dxf(g, os.path.join(OUT_DIR, 'carrier_%s.dxf' % v))
        print('%-3s 模块焊盘 %d 个, 排针 %d 个, ANT %s -> carrier_%s.svg/.dxf'
              % (v, len(g['pads']), len(g['hdr']), '有' if g['ant'] else '无', v))
