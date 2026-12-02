# nRF52840 无线 DAPLink Plus（Plan A v2.0 完整工程）

基于开源项目 **[UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap)**（v7.1.1）做的全套落地增强。

**上游固件、协议、上位机全部保持不变**，本仓库提供：**无硬件串口刷写工具 + Plan A v2.0 零 DRC 载板（含已铺铜嘉立创专业版工程）+ 水密 3D 打印外壳 + Blender 渲染图 + 3D 交互爆炸图网页**。

> 参考开源上游仓库：[https://github.com/UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap)（Apache 2.0 协议）

---

## 产品外观与内部结构展示（Plan A v2.0）

| 整机外观（USB-C 端） | 开盖内部堆叠结构 |
| :---: | :---: |
| ![外观展示](renders/01_exterior_hero.png) | ![内部结构](renders/02_interior_open.png) |

| 8 层全栈爆炸分解图 | 2×4 SWD/UART 端与半透视结构 |
| :---: | :---: |
| ![爆炸图](renders/03_exploded_view.png) | ![半透视结构](renders/04_swd_rear_translucent.png) |

> **交互式 3D 爆炸图网页**：下载仓库后直接双击打开 [`web/index.html`](web/index.html)（支持离线零跨域运行，内置 1:1 Blender GLB 模型、0%–100% 爆炸拆解滑块、实时外壳透视 X-Ray、8 层部件详解与交互式 `LEFT_HS` 引脚图）。

---

## 为什么会有这个仓库

买到的 nRF52840 开发板（**ProMicro NRF52840 / TEENSY ROBOT / SuperMini**）和上游假设的板子不一样：

| 差异 | 后果 | 本仓库解决方案 |
|---|---|---|
| Bootloader 是精简版，**没有 UF2 大容量存储** | 上游「双击 RST 拖 UF2」不可用 | `dfu-serial/` 纯串口 1200 bps DFU 一键刷写 |
| 板子上**没有 RST 按键** | 手动进 Bootloader 困难 | 脚本自动 1200 bps 触发进入 DFU |
| 板载天线被 USB-C 金属壳压住 | 1 米实测仅 `-80 dBm`（掉 40 dB） | Plan A v2.0 射频载板 + 外置 2.4 GHz FPC 天线 + 1.0 mm 减薄外壳（`10~30 m`） |

---

## 四大模块说明

### 1. `hardware/carrier-v2/` — Plan A 载板 v2.0（已通过 0 DRC & 网表校验）

专为 ProMicro nRF52840 设计的 2 层射频转接载板（**`26.40 × 44.00 mm`，1.6 mm FR4，1 oz 喷锡绿油**），单套 BOM 约 **¥14**（不含模块）：

- **直接用嘉立创 EDA 打开（已铺铜成品工程）**：[`hardware/carrier-v2/Carrier_v2.epro2`](hardware/carrier-v2/Carrier_v2.epro2)（嘉立创 EDA 专业版 V3 直接打开可一键下单）
- **兼容 V2/V3 的工程归档**：[`hardware/carrier-v2/nrf52840_daplink_carrier_v2.epro`](hardware/carrier-v2/nrf52840_daplink_carrier_v2.epro)（打开后按 `Shift+B` 刷新覆铜）
- **直接打板 Gerber 包**：[`hardware/carrier-v2/gerber/carrier_v2_gerber.zip`](hardware/carrier-v2/gerber/carrier_v2_gerber.zip)
- **完整 KiCad 7/8 工程**：[`hardware/carrier-v2/carrier_v2_kicad.zip`](hardware/carrier-v2/carrier_v2_kicad.zip)
- **核心硬件特性**：
  - 左侧独立开放射频走廊：`RF1` 飞线焊盘 + `0402` π 匹配网络（`L1` 默认 0Ω / `C1` DNP）+ `ANT1` 同轴芯线/屏蔽双焊盘 + 双面射频禁铜区
  - 右侧新增 `C2 (0603 100 nF)` 3V3 本地去耦电容
  - 顶/底层完整 `GND` 铺铜 + **87 颗 `GND` 缝合过孔** + 四角 `M2.2` 安装孔（全项 `0 DRC`、最小线距 `0.550 mm`、最小孔边距 `1.826 mm`）
  - 2×4 **90° 弯针** SWD+UART 调试口，与上游 `PIN_MODE=LEFT_HS` 100% 一致：

| 排针位置 | 信号 | ProMicro 引脚 |
|---|---|---|
| 上排左 1 (`Pin 1`) | `GND` | `GND` |
| 上排左 2 (`Pin 2`) | `SWCLK` | `P0.17` |
| 上排左 3 (`Pin 3`) | `SWDIO` | `P0.20` |
| 上排左 4 (`Pin 4`) | `NRST` | `P1.00` |
| 下排左 1 (`Pin 5`) | `TX` | `P0.22` |
| 下排左 2 (`Pin 6`) | `RX` | `P0.24` |
| 下排左 3 (`Pin 7`) | `3V3` | `VCC` |
| 下排左 4 (`Pin 8`) | `GND` | `GND` |

#### 上游参考接线原理图（`LEFT_HS` 默认引脚分配，源自 [UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap)）

![上游 LEFT_HS 硬件引脚接线参考图](hardware/references/upstream_left_hs_wiring.jpg)

> **⚠️ 焊接 2×12 排针对齐提醒**：上图最顶部靠近 USB-C 两侧的 `B-` / `B+` 为锂电池焊盘，**载板 `J1` 2×12 排针对应其下方的标准 12 针（左列 `006 ~ 106`、右列 `RAW ~ 009`）**，焊接时切勿错位插到 `B-` / `B+` 上；旧版 `RIGHT_LP` 引脚图备份于 [`hardware/references/upstream_pinout.png`](hardware/references/upstream_pinout.png)。

> 路线对比文档：[`hardware/path-a-carrier.md`](hardware/path-a-carrier.md)（A 方案）｜ [`hardware/antenna-design.md`](hardware/antenna-design.md)（2.4 GHz 射频说明）｜ [`hardware/path-b-mainboard.md`](hardware/path-b-mainboard.md)（B 方案参考，详见下方注意事项）。

### 2. `enclosure/` — 水密 3D 打印外壳 v2.0（免支撑）

直接切片打印，已通过 0 非流形边检验，与 Carrier v2.0 零干涉配合（外形 **`30.40 × 48.20 × 14.60 mm`**）：

- 底壳 STL：[`enclosure/dap_case_v2_body.stl`](enclosure/dap_case_v2_body.stl)
- 顶盖 STL（已翻平免支撑）：[`enclosure/dap_case_v2_lid.stl`](enclosure/dap_case_v2_lid.stl)
- 参数源码与 Blender 建模脚本：[`enclosure/dap_case_v2.scad`](enclosure/dap_case_v2.scad)、[`enclosure/build_and_render_v2.py`](enclosure/build_and_render_v2.py)
- 打印建议：**PETG**（或 PLA，禁止碳纤/金属粉线材），`0.4 mm` 喷嘴 / `0.2 mm` 层高 / `4` 壁 / `20%` 填充 / 免支撑 / 4 颗 **M2×10** 沉头螺钉。详见 [`enclosure/README.md`](enclosure/README.md)。

### 3. `dfu-serial/` — 无硬件串口 DFU 刷写

不焊线、不接 JLink、不碰 SWD，一根 USB 数据线即可刷写固件：

```bat
cd dfu-serial
flash.bat 你的固件.uf2
```

原理：1200 bps 触摸让应用跳进 Bootloader → Nordic HCI-over-SLIP 串口 DFU → 写入应用区 `0x26000`。纯 `pyserial` 实现，详见 [`dfu-serial/README.md`](dfu-serial/README.md)。

#### 上游配套上位机演示（`WirelessDAP_Tool.exe`，源自 [UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap)）

刷入上游固件后，可直接使用上游免安装控制台查看实时 **RSSI 信号强度**、空口往返延迟（Air RTT）、信道扫频、配置 `PIN_MODE=LEFT_HS` / `RF_PHY` / 发射功率以及一键进 Bootloader（非常适合用来对比 Plan A 改天线前后的 RSSI 提升）：

![Wireless DAPLink v2 上位机配置与遥测控制台](hardware/references/upstream_tool_gui.jpg)

### 4. `web/` & `renders/` — 3D 交互爆炸图网页与 Cycles 渲染图

- [`web/index.html`](web/index.html)：纯本地离线可打开的 Three.js 3D 产品展示页（内置 1:1 真实 CAD 爆炸动画与部件讲解）
- [`renders/`](renders/)：Blender 5.3 Cycles 光追生成的 4 组高分辨率外观/内部/爆炸/透视展示图

---

## ⚠️ B 方案打板前必读

**B 方案（E73 模块自研主板）的引脚编号存在未解决的疑点：**

`hardware/gen_mainboard_layout.py` 里的映射与官方引脚表**整体差 1 个焊盘**（如 `SWCLK/P0.17` 30 vs 29、`SWDIO/P0.20` 32 vs 31 等），B 方案下单前必须对照官方 datasheet 逐条核实。

**A 方案 v2.0 载板（`hardware/carrier-v2/`）全部走 ProMicro 标准 2×12 排针，已逐项完成 DRC 与 3D 装配校验，推荐优先落地 A 方案。**

---

## 刷写前准备、参考开源与许可

- **参考开源项目**：[https://github.com/UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap)（固件、上位机工具 `WirelessDAP_Tool.exe`、无线协议与 `LEFT_HS` 引脚接线图均源自该上游项目，遵循 Apache 2.0 协议）。
- `dfu-serial/` 需要上游 `.uf2` 应用固件（从上游仓库 `firmware/` 或 Release 下载后放入本仓库 `firmware/` 目录，或直接传路径给 `flash.bat`）。
- 本增强包许可：MIT，见 [LICENSE](LICENSE)；CMSIS-DAP 协议层版权归 ARM 所有。
