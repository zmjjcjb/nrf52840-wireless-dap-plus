# -*- coding: utf-8 -*-
"""B 方案主控板布局生成器（输出 SVG 预览 + DXF）

模块：Ebyte E73-2G4M08S1C，13 × 18 mm，1.27 mm 邮票孔，43 焊盘
布局：模块旋转 90°，陶瓷天线朝左侧板边；USB-C 在上；8 pin 在下
坐标：单位 mm，原点 = 板中心，Y 轴向上

⚠️ 偶数焊盘（28/30/32/34/36 等）在模块"底面"，实际位置以官方规格书为准，
   本文件按"邮票孔内缩 1.5 mm"近似绘制，打板前务必对照 datasheets/E73_mechanical.png 修正。
"""
import os

# ---------------- 板框 ----------------
BW, BH = 22.0, 44.0
BX0, BX1 = -BW / 2, BW / 2
BY0, BY1 = -BH / 2, BH / 2

# ---------------- 模块（本地坐标，天线朝 -Y）----------------
MW, MH = 13.0, 18.0
MOD_CX, MOD_CY = -2.0, 2.0      # 模块中心在板上的位置
ROT_CW = True                   # 顺时针 90°，使天线朝 -X（左侧板边）

TOP_PINS = [25, 23, 21, 19, 17, 15, 13, 11]      # 顶边，左→右
RIGHT_PINS = list(range(1, 11))                   # 右边，下→上 1..10
LEFT_PINS = [26, 27, 29, 31, 33, 35, 37, 39, 41, 43]   # 左边，上→下
SMD_LEFT = [28, 30, 32, 34, 36, 38, 40, 42]      # 底面，靠左边内侧
SMD_TOP = [12, 14, 16, 18, 20, 22, 24]           # 底面，靠顶边内侧

PITCH = 1.27
EDGE_TOP = MH / 2                 # +9
EDGE_X = MW / 2                   # 6.5
Y_FIRST_SIDE = EDGE_TOP - 2.60    # 6.40
Y_LAST_SIDE = -EDGE_TOP + 3.97    # -5.03

PAD_D = 1.0                       # 邮票孔焊盘直径（0.80 宽 ≈ 1.0 圆等效）


def local_pads():
    """返回 [(pin, x, y, kind)]，kind: 'cast' 邮票孔 / 'smd' 底面焊盘"""
    out = []
    span = (len(TOP_PINS) - 1) * PITCH
    for k, p in enumerate(TOP_PINS):
        out.append((p, -span / 2 + k * PITCH, EDGE_TOP, 'cast'))
    for k, p in enumerate(RIGHT_PINS):
        out.append((p, EDGE_X, Y_LAST_SIDE + k * PITCH, 'cast'))
    for k, p in enumerate(LEFT_PINS):
        out.append((p, -EDGE_X, Y_FIRST_SIDE - k * PITCH, 'cast'))
    for k, p in enumerate(SMD_LEFT):
        out.append((p, -EDGE_X + 1.5, Y_FIRST_SIDE - PITCH / 2 - k * PITCH, 'smd'))
    span2 = (len(SMD_TOP) - 1) * PITCH
    for k, p in enumerate(SMD_TOP):
        out.append((p, -span2 / 2 + k * PITCH, EDGE_TOP - 1.2, 'smd'))
    return out


def to_board(x, y):
    """模块本地坐标 -> 板坐标"""
    if ROT_CW:
        x, y = y, -x
    return x + MOD_CX, y + MOD_CY


# ---------------- 其它器件 ----------------
ANT_KEEP = (-11.0, -3.5, -7.6, 7.0)       # 天线禁铜区 x0,y0,x1,y1（须避开模块引脚 1/2）
USB = (0.0, 19.2, 9.0, 7.4)               # 中心x, 中心y, 宽, 高
HDR = (0.0, -18.6)                        # 2x4 排针中心
HDR_W, HDR_H = 10.16, 5.08
HOLES = [(-9.0, -19.5), (9.0, -19.5), (9.0, 16.0)]
HOLE_D = 2.2
SWD_PADS = [(-8.0, -12.0), (-5.0, -12.0), (-8.0, -9.0), (-5.0, -9.0)]  # 3V3/SWDIO/SWDCLK/GND

# 需要用到的关键焊盘（做丝印标注）
KEY = {30: 'SWCLK', 32: 'SWDIO', 34: 'TX', 35: 'RX', 36: 'NRST', 28: 'LED', 27: 'VBUS'}

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def gen_svg(path):
    S = 12.0
    ox = oy = 24
    w, h = BW * S + ox * 2, BH * S + oy * 2

    def tx(x): return ox + (x - BX0) * S
    def ty(y): return oy + (BY1 - y) * S

    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" style="background:#111">' % (w, h)]
    p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#1b3a2b" stroke="#3ddc84" stroke-width="1.6"/>'
             % (tx(BX0), ty(BY1), BW * S, BH * S))

    kx0, ky0, kx1, ky1 = ANT_KEEP
    p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="#ffb020" stroke-width="1.4" stroke-dasharray="6,4"/>'
             % (tx(kx0), ty(ky1), (kx1 - kx0) * S, (ky1 - ky0) * S))
    p.append('<text x="%.2f" y="%.2f" fill="#ffb020" font-size="12" font-family="monospace">ANT KEEPOUT</text>'
             % (tx(kx0) + 6, ty(ky1) + 14))

    # 模块本体
    corners = [to_board(-MW / 2, -MH / 2), to_board(MW / 2, -MH / 2),
               to_board(MW / 2, MH / 2), to_board(-MW / 2, MH / 2)]
    pts = ' '.join('%.2f,%.2f' % (tx(x), ty(y)) for x, y in corners)
    p.append('<polygon points="%s" fill="none" stroke="#4aa3ff" stroke-width="1.2" stroke-dasharray="4,3"/>' % pts)

    # 天线（模块本地 -Y 端的长条）
    ax0, ay0 = to_board(-4.5, -MH / 2 + 1.2)
    ax1, ay1 = to_board(4.5, -MH / 2 + 4.0)
    p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#ff8a3d" opacity="0.55"/>'
             % (min(tx(ax0), tx(ax1)), min(ty(ay0), ty(ay1)),
                abs(tx(ax1) - tx(ax0)), abs(ty(ay1) - ty(ay0))))
    p.append('<text x="%.2f" y="%.2f" fill="#ff8a3d" font-size="12" font-family="monospace">CERAMIC ANT</text>'
             % (min(tx(ax0), tx(ax1)) + 4, max(ty(ay0), ty(ay1)) - 6))

    def circ(x, y, d, fill, stroke, sw=1):
        p.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" stroke-width="%.1f"/>'
                 % (tx(x), ty(y), d / 2 * S, fill, stroke, sw))

    for pin, lx, ly, kind in local_pads():
        x, y = to_board(lx, ly)
        if kind == 'cast':
            circ(x, y, PAD_D, '#c9a227', '#7a6317')
        else:
            circ(x, y, PAD_D * 0.75, '#8a8a8a', '#555')
        if pin in KEY:
            p.append('<text x="%.2f" y="%.2f" fill="#fff" font-size="9" font-family="monospace">%s</text>'
                     % (tx(x) + 6, ty(y) + 4, KEY[pin]))

    # USB-C
    ux, uy, uw, uh = USB
    p.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="#dddddd" stroke-width="1.4"/>'
             % (tx(ux - uw / 2), ty(uy + uh / 2), uw * S, uh * S))
    p.append('<text x="%.2f" y="%.2f" fill="#ddd" font-size="12" font-family="monospace">USB-C</text>'
             % (tx(ux - uw / 2) + 6, ty(uy) + 4))

    # 8 pin 排针
    hx, hy = HDR
    for dx in (-3.81, -1.27, 1.27, 3.81):
        for dy in (-1.27, 1.27):
            circ(hx + dx, hy + dy, 1.7, '#d05a5a', '#7a2f2f')
    p.append('<text x="%.2f" y="%.2f" fill="#d05a5a" font-size="12" font-family="monospace">2x4 HEADER</text>'
             % (tx(hx - HDR_W / 2), ty(hy - 4)))

    for x, y in SWD_PADS:
        circ(x, y, 1.6, '#3ddc84', '#1a6b3f')
    p.append('<text x="%.2f" y="%.2f" fill="#3ddc84" font-size="10" font-family="monospace">SWD</text>'
             % (tx(-8.0) - 2, ty(-9.0) - 8))

    for x, y in HOLES:
        circ(x, y, HOLE_D, '#111', '#dddddd')

    p.append('<text x="%.2f" y="%.2f" fill="#888" font-size="11" font-family="monospace">22.0 x 44.0 mm | E73 module rotated 90deg, ceramic antenna to left edge</text>'
             % (ox, h - 8))
    p.append('</svg>')
    open(path, 'w', encoding='utf-8').write('\n'.join(p))


def gen_dxf(path):
    L = ['0\nSECTION\n2\nENTITIES']

    def line(x1, y1, x2, y2, lay):
        L.append('0\nLINE\n8\n%s\n10\n%.3f\n20\n%.3f\n11\n%.3f\n21\n%.3f' % (lay, x1, y1, x2, y2))

    def circ(x, y, r, lay):
        L.append('0\nCIRCLE\n8\n%s\n10\n%.3f\n20\n%.3f\n40\n%.3f' % (lay, x, y, r))

    def rect(x0, y0, x1, y1, lay):
        line(x0, y0, x1, y0, lay); line(x1, y0, x1, y1, lay)
        line(x1, y1, x0, y1, lay); line(x0, y1, x0, y0, lay)

    rect(BX0, BY0, BX1, BY1, 'OUTLINE')
    rect(*ANT_KEEP, 'KEEPOUT')

    ux, uy, uw, uh = USB
    rect(ux - uw / 2, uy - uh / 2, ux + uw / 2, uy + uh / 2, 'USB_C')

    hx, hy = HDR
    for dx in (-3.81, -1.27, 1.27, 3.81):
        for dy in (-1.27, 1.27):
            circ(hx + dx, hy + dy, 0.85, 'PADS_HEADER')

    for pin, lx, ly, kind in local_pads():
        x, y = to_board(lx, ly)
        circ(x, y, (PAD_D if kind == 'cast' else PAD_D * 0.75) / 2,
             'PADS_MODULE_CAST' if kind == 'cast' else 'PADS_MODULE_SMD')

    for x, y in HOLES:
        circ(x, y, HOLE_D / 2, 'HOLES')
    for x, y in SWD_PADS:
        circ(x, y, 0.8, 'PADS_SWD')

    L.append('0\nENDSEC\n0\nEOF')
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    gen_svg(os.path.join(OUT_DIR, 'mainboard_layout.svg'))
    gen_dxf(os.path.join(OUT_DIR, 'mainboard_layout.dxf'))
    pads = local_pads()
    print('模块焊盘: %d 个（邮票孔 %d + 底面 %d）' % (
        len(pads), sum(1 for p in pads if p[3] == 'cast'), sum(1 for p in pads if p[3] == 'smd')))
    for pin in KEY:
        for p_, lx, ly, k in pads:
            if p_ == pin:
                x, y = to_board(lx, ly)
                print('  焊盘 %-3d %-6s -> 板坐标 (%.2f, %.2f)' % (pin, KEY[pin], x, y))
    print('已生成 mainboard_layout.svg / .dxf')
