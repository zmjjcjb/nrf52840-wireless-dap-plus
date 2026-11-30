// ============================================================================
//  nRF52840 无线 DAPLink —— 参数化外壳（FDM 3D 打印 / PLA·PETG）
//
//  形态：一端 USB-C 出线，另一端 2x4 排针（8 pin），与市售无线 DAPLink 一致
//  适配：ProMicro nRF52840 模块 + 自研载板（见 hardware/carrier-board-spec.md）
//
//  用法：OpenSCAD 打开本文件 → F6 渲染 → File > Export > Export as STL
//  想改尺寸只改下面「参数区」，全部尺寸单位 mm
//
//  建议打印：0.4mm 喷嘴 / 0.2mm 层高 / 4 层壁 / 20% 填充
//           分两件打印（壳体 + 盖板），无需支撑
// ============================================================================

/* ---------- 参数区 ---------- */
part      = "both";   // "body" | "lid" | "both"

// 板子
carrier_l = 42.0;     // 载板长度
carrier_w = 17.78;    // 载板宽度（ProMicro 标准）
pcb_t     = 1.6;      // 载板厚度
standoff  = 2.5;      // 模块与载板之间的间距：0=直接焊贴装 / 2.5=2x12 排针 / 8.5=排母可插拔
module_t  = 1.6;      // 模块厚度（叠在载板上）
comp_h    = 1.2;      // 模块顶面元件最高点（除 USB 座）
usb_w     = 9.2;      // USB-C 座宽度
usb_h     = 3.4;      // USB-C 座高出模块顶面的高度

// 8 pin 排针（2x4，2.54 间距）
hdr_w     = 10.4;     // 排针塑体宽度
hdr_h     = 5.2;      // 排针塑体高度
hdr_pin   = 6.0;      // 露出针长

// 壳体
wall      = 1.6;      // 壁厚
clear     = 0.45;     // 单边装配间隙
gap_lid   = 0.25;     // 上下盖配合间隙
post_d    = 5.0;      // 螺钉柱外径
screw_d   = 2.0;      // M2 自攻螺钉底孔
corner_r  = 2.0;      // 外形圆角

// 天线区（有 FPC 天线时把这一侧壁做薄）
ant_side_thin = true; // true = 左侧壁减薄到 1.0mm，给 FPC 天线留位置
ant_thin      = 1.0;

/* ---------- 推导尺寸 ---------- */
inner_w = carrier_w + clear * 2;
inner_l = carrier_l + clear * 2;
inner_h = pcb_t + standoff + module_t + comp_h + 0.6;   // 元件上方留 0.6

outer_w = inner_w + wall * 2;
outer_l = inner_l + wall * 2;
outer_h = inner_h + wall * 2;

floor_z = wall;                          // 内腔底面高度
carrier_z = floor_z;                     // 载板底面
module_z = carrier_z + pcb_t + standoff; // 模块底面
usb_z = module_z + module_t;             // USB 座底面

/* ---------- 工具函数 ---------- */
module rounded_box(w, l, h, r) {
    // 简易圆角长方体（四角圆柱），避免 minkowski 过慢
    hull() {
        for (x = [-w/2 + r, w/2 - r])
            for (y = [-l/2 + r, l/2 - r])
                translate([x, y, 0]) cylinder(r = r, h = h, $fn = 24);
    }
}

/* ---------- 底壳 ---------- */
module body() {
    difference() {
        union() {
            // 外形
            translate([0, 0, 0]) rounded_box(outer_w, outer_l, outer_h, corner_r);
        }

        // 内腔
        translate([0, 0, wall])
            rounded_box(inner_w, inner_l, inner_h + 1, 0.8);

        // USB-C 开口（+Y 端面）
        translate([0, outer_l/2, usb_z])
            cube([usb_w + 1.0, wall * 2 + 1, usb_h + 0.8], center = true);

        // 8 pin 排针开口（-Y 端面）
        translate([0, -outer_l/2, floor_z + 0.2])
            cube([hdr_w + 0.6, wall * 2 + 1, hdr_h + 0.4], center = true);

        // LED 导光孔（顶面靠 USB 端）
        translate([0, outer_l/2 - 8, outer_h - 1.2])
            cylinder(d = 2.2, h = 3, $fn = 24);

        // 左侧壁减薄（天线区）
        if (ant_side_thin)
            translate([-outer_w/2 - 0.1, 0, wall])
                cube([wall - ant_thin + 0.1, inner_l + 2, inner_h + 2], center = false);

        // 螺钉柱底孔 + 盖板导向
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx * (inner_w/2 - post_d/2 - 0.3),
                       sy * (inner_l/2 - post_d/2 - 0.3), 0])
                cylinder(d = screw_d, h = outer_h + 2, $fn = 20);
    }

    // 螺钉柱实体
    for (sx = [-1, 1], sy = [-1, 1])
        translate([sx * (inner_w/2 - post_d/2 - 0.3),
                   sy * (inner_l/2 - post_d/2 - 0.3), floor_z])
            difference() {
                cylinder(d = post_d, h = inner_h - 0.4, $fn = 24);
                translate([0, 0, -1]) cylinder(d = screw_d, h = inner_h + 2, $fn = 20);
            }

    // 载板支撑筋（防止板子在腔内晃动）
    translate([0, 0, floor_z - 0.4])
        difference() {
            cube([inner_w, inner_l, 0.4], center = true);
            cube([inner_w - 6, inner_l - 6, 1.2], center = true);
        }
}

/* ---------- 盖板 ---------- */
module lid() {
    difference() {
        union() {
            rounded_box(outer_w, outer_l, wall + 0.2, corner_r);
            // 插入内腔的定位唇
            translate([0, 0, wall + 0.2 - 0.1])
                rounded_box(inner_w - gap_lid * 2, inner_l - gap_lid * 2, 1.2, 0.8);
        }

        // 固定螺钉过孔（带沉头）
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx * (inner_w/2 - post_d/2 - 0.3),
                       sy * (inner_l/2 - post_d/2 - 0.3), -1])
                cylinder(d = screw_d + 0.3, h = wall + 4, $fn = 20);

        // 品牌镂空（可选，打印时会被填充可删掉）
        // translate([0, 0, wall*2]) rotate([0,0,0]) linear_extrude(2)
        //     text("W-DAP", size = 4, halign = "center", valign = "center");
    }
}

/* ---------- 输出 ---------- */
if (part == "body") body();
if (part == "lid")  translate([0, outer_l + 6, 0]) lid();
if (part == "both") {
    body();
    translate([0, outer_l + 6, 0]) lid();
}
