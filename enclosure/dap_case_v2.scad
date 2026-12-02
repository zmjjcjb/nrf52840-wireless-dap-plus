// ============================================================================
//  nRF52840 无线 DAPLink —— Plan A v2.0 参数化外壳 (FDM 3D 打印 / PETG·PLA)
//
//  完全修复 v1 的所有结构干涉与非流形问题：
//   - 匹配 Carrier PCB v2.0 (26.40 × 44.00 × 1.60 mm)
//   - 外观 100% 对称 (30.40 × 48.20 × 14.60 mm)，左侧壁从内部减薄至 1.00 mm 给 FPC 天线
//   - 四角阶梯式 M2 螺柱 (±11.20, ±19.50)：下柱托住载板留 1.60 mm 焊脚净空，上盖压紧套筒完美避让 ProMicro
//   - 内腔总高 11.40 mm，完整容纳 USB-C 端口 (Z = 8.90..12.20 mm)，端口居中开口
//   - -Y 端 2×4 90° 弯针排针精准开口 (Z = 4.50..10.40 mm)
//   - 顶盖集成 Ø2.2 mm LED 导光孔与 M2 沉头孔
// ============================================================================

part = "both";   // "body" | "lid" | "both"

// PCB 与模块堆叠参数 (mm)
pcb_w      = 26.40;
pcb_l      = 44.00;
pcb_t      = 1.60;
solder_clr = 1.60;    // 载板下方焊脚净空
standoff   = 2.50;    // 2x12 排针塑体高度
module_t   = 1.60;    // ProMicro PCB 厚度
usb_w      = 9.00;    // USB-C 金属壳宽度
usb_h      = 3.30;    // USB-C 金属壳高度 (Z = 8.90 .. 12.20)
top_clr    = 0.80;    // USB-C 顶部余量

// 外壳参数
wall       = 1.60;
ant_wall   = 1.00;    // 左侧壁内减薄至 1.00 mm (FPC 天线窗口)
outer_w    = 30.40;   // X: -15.20 .. +15.20 (上下盖完全对称对齐!)
outer_l    = 48.20;   // Y: -24.10 .. +24.10
corner_r   = 2.80;

// 腔体内部坐标
x_in_l     = -outer_w/2 + ant_wall;   // -14.20 (留 1.00 mm 给 FPC 天线)
x_in_r     =  outer_w/2 - wall;       // +13.60 (留 0.40 mm 装配间隙)
inner_l    =  outer_l - wall * 2;     //  45.00 (Y: -22.50 .. +22.50)

floor_z    = wall;                                        // 1.60
pcb_z0     = floor_z + solder_clr;                        // 3.20
pcb_z1     = pcb_z0 + pcb_t;                              // 4.80
mod_z0     = pcb_z1 + standoff;                           // 7.30
mod_z1     = mod_z0 + module_t;                           // 8.90
usb_z_mid  = mod_z1 + usb_h / 2;                          // 10.55
cavity_top = mod_z1 + usb_h + top_clr;                    // 13.00
outer_h    = cavity_top + wall;                           // 14.60

// 四角 M2 螺柱 (与 Carrier PCB v2 四角 Ø2.2 孔完全对齐)
post_x     = 11.20;
post_y     = 19.50;
posts      = [[-post_x, -post_y], [post_x, -post_y], [-post_x, post_y], [post_x, post_y]];

module rbox(x0, x1, y0, y1, z0, z1, r) {
    translate([0, 0, z0])
    hull() {
        for (x = [x0 + r, x1 - r])
            for (y = [y0 + r, y1 - r])
                translate([x, y, 0]) cylinder(r = r, h = z1 - z0, $fn = 32);
    }
}

module stadium_y(cx, cz, w, h, y0, y1) {
    r = min(h/2 - 0.05, 1.6);
    translate([0, y0, 0])
    rotate([-90, 0, 0])
    hull() {
        for (sx = [-1, 1], sz = [-1, 1])
            translate([cx + sx*(w/2 - r), -(cz + sz*(h/2 - r)), 0])
                cylinder(r = r, h = y1 - y0, $fn = 24);
    }
}

module body() {
    difference() {
        union() {
            // 外壳主体 (Z = 0 .. cavity_top)
            rbox(-outer_w/2, outer_w/2, -outer_l/2, outer_l/2, 0, cavity_top, corner_r);
        }
        // 内腔挖通至顶部 (+2mm 穿透确保绝无封顶!)
        rbox(x_in_l, x_in_r, -inner_l/2, inner_l/2, floor_z, cavity_top + 2, 1.2);

        // USB-C 跑道型开口 (+Y 端面，精准对中 Z = 10.55)
        stadium_y(0, usb_z_mid, 10.2, 4.2, inner_l/2 - 0.5, outer_l/2 + 1);

        // 2x4 弯针排针开口 (-Y 端面，Z = 4.50 .. 10.40)
        translate([-5.6, -outer_l/2 - 1, 4.50])
            cube([11.2, wall + 2, 5.90]);
    }

    // 4 根下支撑螺柱 (Z = 1.60 .. 3.20，托起载板留 1.6mm 焊脚净空)
    for (p = posts) {
        translate([p[0], p[1], floor_z])
        difference() {
            cylinder(d = 4.4, h = solder_clr, $fn = 28);
            translate([0, 0, -0.9]) cylinder(d = 1.75, h = solder_clr + 1.2, $fn = 20);
        }
    }
}

module lid() {
    // 导出时翻面平放 (Z=0 为外顶面)，免支撑打印
    difference() {
        union() {
            // 顶盖外板 (厚度 1.60 mm)
            rbox(-outer_w/2, outer_w/2, -outer_l/2, outer_l/2, 0, wall, corner_r);
            // 4 根压板定位套筒 (从顶盖内侧延伸至载板顶面，长 8.20 mm，外径 3.80 mm 避让 ProMicro)
            for (p = posts) {
                translate([p[0], p[1], wall])
                    cylinder(d = 3.8, h = cavity_top - pcb_z1, $fn = 28);
            }
            // 前后定位止口筋 (避让天线与排针)
            translate([x_in_r - 1.1, -14.0, wall]) cube([0.85, 28.0, 1.1]);
        }
        // 4 个 M2 过孔 + 外顶面沉头孔
        for (p = posts) {
            translate([p[0], p[1], -0.2]) cylinder(d = 2.25, h = wall + cavity_top - pcb_z1 + 1, $fn = 24);
            translate([p[0], p[1], -0.1]) cylinder(d = 4.1, h = 0.9, $fn = 24);
        }
        // LED 导光孔 (Y = +14.0)
        translate([0, 14.0, -0.2]) cylinder(d = 2.2, h = wall + 0.5, $fn = 24);
    }
}

if (part == "body") body();
if (part == "lid")  translate([outer_w + 6, 0, 0]) lid();
if (part == "both") {
    body();
    translate([outer_w + 6, 0, 0]) lid();
}
