<div align="center">

# nRF52840 Wireless DAPLink Plus · Plan A v2.0

**含两块 nRF52840 开发板整套仅 `≈ ¥39` · 10–30 m 外置 3 dBi FPC 远距射频 · 0 DRC 载板 + 水密 3D 外壳 + 免驱串口 DFU**

[![在线 3D 交互爆炸图官网](https://img.shields.io/badge/🚀_在线体验-3D_交互爆炸图官网-0ea5e9?style=for-the-badge)](https://zmjjcjb.github.io/nrf52840-wireless-dap-plus/web/)
[![Bilibili 观看 40s 宣传片](https://img.shields.io/badge/Bilibili-观看_40s_1080p_宣传片-fb7299?style=for-the-badge&logo=bilibili&logoColor=white)](https://www.bilibili.com/video/BV1UZkvzBE6B/)
[![整套 DIY 成本](https://img.shields.io/badge/整套含双开发板-≈_¥39_/_套-f59e0b?style=for-the-badge)](#工程核查与完整-bom-成本含两块开发板)
[![0 DRC 嘉立创免费打样](https://img.shields.io/badge/嘉立创_2层载板-0_DRC_可免费打样-8b5cf6?style=for-the-badge)](#1-hardwarecarrier-v2--plan-a-载板-v20已通过-0-drc--网表校验)

基于开源项目 **[UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap)**（v7.1.1，Apache 2.0 协议）打造的完整硬件与落地增强包。
**上游固件、无线协议与上位机完全兼容**，本仓库额外提供：**免 JLink 串口 DFU 刷写工具 + Plan A v2.0 零 DRC 射频载板（含已铺铜嘉立创专业版工程）+ 水密免支撑 3D 打印外壳 + Blender Cycles 渲染与 40s 宣传短片 + 在线 3D 交互爆炸图网页**。

</div>

---

## 🎬 3D 爆炸拆解与 40s 新品发布短片预览

<div align="center">
  <a href="https://www.bilibili.com/video/BV1UZkvzBE6B/" title="点击前往 Bilibili 观看 1080p 有声完整宣传片 (BV1UZkvzBE6B)">
    <img src="renders/preview_exploded_3d.gif" alt="Plan A v2.0 8 层 3D 爆炸拆解、2.4 GHz 透明透视电磁波与磁吸合体预览" width="100%" />
  </a>
  <p>
    <sub>
      ▲ 点击上方画面直达 B站观看 1080p 有声完整版 ·
      <a href="https://www.bilibili.com/video/BV1UZkvzBE6B/"><b>📺 Bilibili 观看完整宣传片（BV1UZkvzBE6B）↗</b></a> ｜
      <a href="https://zmjjcjb.github.io/nrf52840-wireless-dap-plus/web/"><b>🚀 在线拖动 3D 交互爆炸图 ↗</b></a> ｜
      <a href="https://github.com/zmjjcjb/nrf52840-wireless-dap-plus/releases/download/v2.0/nrf52840_daplink_v2_launch_40s.mp4"><b>下载原画 MP4（26 MB）</b></a>
    </sub>
  </p>
</div>

---

## 📊 核心指标 · 2.4 GHz 射频解放架构 · 2×4 `LEFT_HS` 排针定义

> 与 [`web/index.html`](https://zmjjcjb.github.io/nrf52840-wireless-dap-plus/web/) 交互展示页同步：直击 ProMicro 裸板天线紧贴 USB-C 金属壳掉 40 dB 的痛点，通过左走廊超短飞线 + 1.0 mm 减薄窗外置 3 dBi FPC 天线将稳定通信距离拉升至 **10–30 m**。

![核心 KPI 指标、2.4 GHz 射频实测对比、四步改造链路与 2x4 LEFT_HS 排针定义](renders/web_card_kpi_rf.png)

---

## 🎨 产品外观与内部结构实景图（Blender 5.3 Cycles 光追）

基于 1:1 真实工程文件（`Carrier_v2.epro2` + 水密 STL v2.0 + ProMicro nRF52840）渲染：

| 01 · 整机外观展示（USB-C 端） | 02 · 开盖内部堆叠结构展示 |
| :---: | :---: |
| ![外观展示](renders/01_exterior_hero.png) | ![内部结构](renders/02_interior_open.png) |
| **30.4 × 48.2 × 14.6 mm** 对称极简外壳 · 沉头 M2 螺钉 · 青色 LED 导光窗 | 顶盖压板套筒 · ProMicro · 左走廊 RF 飞线 · 0-DRC 绿油载板 · 2×4 弯针 |

| 03 · 8 层全栈硬件爆炸分解图 | 04 · 2×4 SWD/UART 端与半透视结构 |
| :---: | :---: |
| ![爆炸图](renders/03_exploded_view.png) | ![半透视结构](renders/04_swd_rear_translucent.png) |
| 底壳 · 载板 v2 · 2×4 弯针 · 2×12 排针 · FPC 天线 · 模块 · 顶盖 · 螺钉 | 透视直观看见贴于左侧 **1.0 mm 减薄壁**的 3 dBi FPC 天线与镀金弯针 |

> **在线交互体验**：点击进入 **[3D 交互爆炸图官网（GitHub Pages）](https://zmjjcjb.github.io/nrf52840-wireless-dap-plus/web/)**，或下载仓库后直接双击打开本地 [`web/index.html`](web/index.html)（支持零跨域完全离线运行，支持 0%–100% 爆炸拆解滑块、实时外壳透视 X-Ray、8 层部件高亮与交互式引脚查看）。

---

## 📡 实时无线遥测与免驱上位机控制台（动态演示）

配套上游免安装上位机 `WirelessDAP_Tool.exe`（源自 [UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap)），Windows 10/11 免装驱动即插即用，实时监测 **RSSI 信号强度**、**Air RTT 空口往返延迟**、**2.4 GHz AFH 自动跳频避让 Wi-Fi** 以及 **480 KB 无线烧录 0.00% 重传**：

<div align="center">
  <img src="renders/preview_console_live.gif" alt="Wireless DAPLink v2 上位机实时无线遥测与 2.4 GHz 扫频动效演示" width="100%" />
  <p><sub>▲ 上位机实时遥测动效（RSSI -38 dBm · Air RTT ~483 us · 26,262 帧 0.00% 重传 · 2.4 GHz AFH 锁定 CH80 · 96.85 KB/s）</sub></p>
</div>

<details>
<summary><b>点击展开：上游 <code>WirelessDAP_Tool.exe</code> 实机运行截图</b></summary>
<br />

![Wireless DAPLink v2 上位机配置与遥测控制台实机截图](hardware/references/upstream_tool_gui.jpg)

</details>

---

## 🛠️ 工程核查与完整 BOM 成本（含两块开发板）

> **透明算账**：一套完整的无线 DAPLink 需要 **一发（PTX）一收（PRX）两块 ProMicro nRF52840 开发板（共约 ¥25）**，加上 Plan A 载板 PCB（嘉立创 5 片摊约 ¥8，符合每月免费打样规则更可 ¥0）、外置 FPC 天线（¥4）、排针与阻容紧固件（¥2）以及自打免支撑 3D 外壳，**整套到手总成本仅 `≈ ¥39`**（相对市售 `¥150–¥300+` 无线调试器直接立省 75% 以上）。

![v1 到 v2.0 工程核查缺陷修复清单与含两块开发板整套 ¥39 BOM 成本表](renders/web_card_audit_bom.png)

### 🛒 关键物料采购指南（FPC 天线尺寸与接口选型，防止买错装不下）

Plan A v2.0 外壳（[`enclosure/dap_case_v2.scad`](enclosure/dap_case_v2.scad)）左侧 1.0 mm 减薄天线窗的**内腔总高为 `11.4 mm`**、两侧 M2 螺柱之间的**无遮挡净长为 `34.6 mm`**（内腔全长 `45.0 mm`）。购买 2.4 GHz 内置 FPC 软天线时请直接按以下规格下单：

| 淘宝/电商选项 | 推荐规格 | 说明 |
| :--- | :--- | :--- |
| **尺寸（优先）** | **`32 × 10 mm`**（2.4G 或 2.4G/5.8G 双频均可） | 刚好铺满左侧两颗 M2 螺柱之间的 34.6 mm 净空区，辐射面积最大、实测增益最佳 |
| **尺寸（备选）** | **`25 × 9 mm`**（或 `31 × 5 mm`） | 四周余量更宽松、离金属螺钉更远、装配最省心（出线端朝 USB-C 方向贴） |
| **接头类型** | **`焊接`**（剥线镀锡裸头） | Carrier v2.0 载板 `ANT1` 为同轴芯线/屏蔽网直焊双焊盘，无需也不兼容 IPEX 座 |
| **馈线长度** | **`5 cm`**（选最短档） | 载板 `ANT1` 到左侧内壁仅 1.5~3 cm，焊接时按实际长度剪短，**切勿在壳内绕圈** |

> **⚠️ 尺寸避坑**：切勿购买**长度 > 35 mm**（如 `37×9`、`42×7`、`49×6`、`55×9` 等，会撞螺柱甚至超过 45 mm 内腔无法放入，折弯会严重破坏 2.4 GHz 谐振）或**宽度 ≥ 11 mm**（如 `30×11`、`35×11`、`30×14`、`16×15` 等，超过 11.4 mm 内腔高度会导致顶盖合不严）的型号。建议一发一收至少备 **2~4 根**（单根仅 ¥0.5~¥4，可顺手对比不同尺寸的 RSSI）。
>
> **参考淘宝购买链接（红心科技 2.4G/5.8G 内置 FPC 天线）**：[https://item.taobao.com/item.htm?id=597049193903](https://item.taobao.com/item.htm?id=597049193903)（按下图标注选项下单即可）

![淘宝 FPC 天线选型标注图（首选 32×10mm / 备选 25×9mm · 焊接头 · 5cm 线长）](hardware/references/fpc_antenna_taobao_guide.png)

---

## 为什么会有这个仓库

买到的低价 nRF52840 开发板（**ProMicro NRF52840 / TEENSY ROBOT / SuperMini**）与上游默认板卡存在三处差异：

| 差异 | 后果 | 本仓库解决方案 |
|---|---|---|
| Bootloader 为精简版，**没有 UF2 大容量存储** | 上游「双击 RST 拖 UF2」不可用 | `dfu-serial/` 纯串口 1200 bps DFU 一键刷写 |
| 板子上**没有 RST 按键** | 手动进 Bootloader 困难 | 脚本自动 1200 bps 串口触摸触发进 DFU |
| 板载天线被 USB-C 金属壳压住 | 1 米实测仅 `-80 dBm`（掉 40 dB） | Plan A v2.0 射频载板 + 外置 2.4 GHz FPC 天线 + 1.0 mm 减薄外壳（`10~30 m`） |

---

## 四大模块快速索引

### 1. `hardware/carrier-v2/` — Plan A 载板 v2.0（已通过 0 DRC & 网表校验）

专为 ProMicro nRF52840 设计的 2 层射频转接载板（**`26.40 × 44.00 mm`，1.6 mm FR4，1 oz 喷锡绿油**，完全满足嘉立创每月免费打样条件；**含两块开发板整套 BOM 约 ¥39**，其中改装载板与配件仅约 ¥14）：

- **直接用嘉立创 EDA 打开（已铺铜成品工程）**：[`hardware/carrier-v2/Carrier_v2.epro2`](hardware/carrier-v2/Carrier_v2.epro2)（嘉立创 EDA 专业版 V3 直接打开可一键下单）
- **兼容 V2/V3 的工程归档**：[`hardware/carrier-v2/nrf52840_daplink_carrier_v2.epro`](hardware/carrier-v2/nrf52840_daplink_carrier_v2.epro)（打开后按 `Shift+B` 刷新覆铜）
- **直接打板 Gerber 包**：[`hardware/carrier-v2/gerber/carrier_v2_gerber.zip`](hardware/carrier-v2/gerber/carrier_v2_gerber.zip)
- **完整 KiCad 7/8 工程**：[`hardware/carrier-v2/carrier_v2_kicad.zip`](hardware/carrier-v2/carrier_v2_kicad.zip)
- **核心硬件特性**：
  - 左侧独立开放射频走廊：`RF1` 飞线焊盘 + `0402` π 匹配网络（`L1` 默认 0Ω / `C1` DNP）+ `ANT1` 同轴芯线/屏蔽双焊盘 + 双面射频禁铜区
  - 右侧新增 `C2 (0603 100 nF)` 3V3 本地去耦电容
  - 顶/底层完整 `GND` 铺铜 + **87 颗 `GND` 缝合过孔** + 四角 `M2.2` 安装孔（全项 `0 DRC`、最小线距 `0.550 mm`、最小孔边距 `1.826 mm`）
  - 2×4 **90° 弯针** SWD+UART 调试口，与上游 `PIN_MODE=LEFT_HS` 100% 一致：

| 排针位置 | 信号 | ProMicro 引脚 | 排针位置 | 信号 | ProMicro 引脚 |
|---|---|---|---|---|---|
| 上排左 1 (`Pin 1`) | `GND` | `GND` | 下排左 1 (`Pin 5`) | `TX` | `P0.22` |
| 上排左 2 (`Pin 2`) | `SWCLK` | `P0.17` | 下排左 2 (`Pin 6`) | `RX` | `P0.24` |
| 上排左 3 (`Pin 3`) | `SWDIO` | `P0.20` | 下排左 3 (`Pin 7`) | `3V3` | `VCC` |
| 上排左 4 (`Pin 4`) | `NRST` | `P1.00` | 下排左 4 (`Pin 8`) | `GND` | `GND` |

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

### 4. `web/` & `renders/` — 3D 交互爆炸图官网、40s 宣传短片与 Cycles 渲染图

- **在线官网**：[https://zmjjcjb.github.io/nrf52840-wireless-dap-plus/web/](https://zmjjcjb.github.io/nrf52840-wireless-dap-plus/web/)
- **本地离线版**：[`web/index.html`](web/index.html)（内置 1:1 Blender GLB 爆炸动画、40s 宣传片播放器、射频与引脚可视化交互）
- **B站高清视频**：[https://www.bilibili.com/video/BV1UZkvzBE6B/](https://www.bilibili.com/video/BV1UZkvzBE6B/)（1080p 有声 40s 新品发布宣传片）
- **40s 原画视频文件**：[`renders/nrf52840_daplink_v2_launch_40s.mp4`](renders/nrf52840_daplink_v2_launch_40s.mp4)（亦挂载于 [Release v2.0](https://github.com/zmjjcjb/nrf52840-wireless-dap-plus/releases/tag/v2.0)）
- **Cycles 渲染与可视化卡片**：[`renders/`](renders/)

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
