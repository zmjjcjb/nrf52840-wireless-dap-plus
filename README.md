# nRF52840 无线 DAPLink Plus

在 [UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap) v7.1.1 基础上做的三项增强。

**上游固件、协议、上位机全部保持不变**，本仓库只做增量：一套刷写工具、一份天线/载板方案、一个外壳模型。

---

## 为什么会有这个仓库

买到的 nRF52840 开发板（**ProMicro NRF52840 / TEENSY ROBOT**）和上游假设的板子不一样：

| 差异 | 后果 |
|---|---|
| Bootloader 是精简版，**没有 UF2 大容量存储** | 上游文档的「双击 RST 拖 UF2」用不了 |
| 板子上**没有 RST 按键**（只有排针上的 RST 孔） | 连手动进 Bootloader 都费劲 |
| 板载天线被 USB-C 金属壳压住 | 实测 1 米处只有 -80 dBm，比理论差 40 dB |

这个仓库就是解决这三件事。

---

## 三项内容

### 1. `dfu-serial/` — 无硬件刷写

不焊线、不接 JLink、不碰 SWD，一根 USB 数据线就能刷固件。

```bat
cd dfu-serial
flash.bat 你的固件.uf2
```

原理：1200 bps 触摸让应用跳进 Bootloader → Nordic HCI-over-SLIP 串口 DFU → 写入应用区 `0x26000`。
纯 `pyserial` 实现，不依赖 `nrfutil`、不需要编译工具链。

详见 [`dfu-serial/README.md`](dfu-serial/README.md)（内含四个实测踩坑记录）。

### 2. `hardware/` — 天线与载板

两条路线，成本不同、风险不同：

| 路线 | 要不要切模块天线 | 预期距离 | 单套成本 | 文档 |
|---|---|---|---|---|
| **A：载板 + FPC 天线** | 要（一刀） | 10~30 m | ≈ ¥14 | [`path-a-carrier.md`](hardware/path-a-carrier.md) |
| **B：自研主控板（E73 模块）** | 不用 | 10~30 m | ≈ ¥48 | [`path-b-mainboard.md`](hardware/path-b-mainboard.md) |

布局文件已生成（SVG 预览 + DXF，可导入 KiCad / 立创 EDA）：

- `hardware/carrier_v0.*` — A 方案机械验证版（只引出，不接天线）
- `hardware/carrier_v1.*` — A 方案天线版
- `hardware/mainboard_layout.*` — B 方案参考布局

重新生成：

```bash
python hardware/gen_carrier_layout.py      # v0 + v1
python hardware/gen_mainboard_layout.py    # B 参考布局
```

### 3. `enclosure/` — 参数化外壳

一端 USB-C、一端 2×4 排针（8 pin），FDM 免支撑打印，M2 自攻螺钉固定。

OpenSCAD 打开 → `F6` → Export as STL。改尺寸只改文件顶部参数区。

---

## ⚠️ 打板前必读

**B 方案的 E73 引脚编号存在未解决的疑点：**

`gen_mainboard_layout.py` 里的映射，和我查到的官方引脚表**整体差 1 个焊盘**：

| 信号 | 脚本里的焊盘号 | 官方引脚表 |
|---|---|---|
| SWCLK (P0.17) | 30 | 29 |
| SWDIO (P0.20) | 32 | 31 |
| TX (P0.22) | 34 | 33 |
| RX (P0.24) | 35 | 34 |
| NRST (P1.00) | 36 | 35 |

**下单前必须对照官方 datasheet 逐条核实。** 错一个焊盘，整块板就废了。

同样待核实的还有：脚本把焊盘 28 标成了 LED（对应固件里的 P0.15）。如果成立，
`path-b-mainboard.md` 里「B 方案没有 LED」这个结论需要推翻。

A 方案的载板不涉及模块内部引脚映射（全部走 2×12 排针），风险低得多。

---

## 与上游的兼容性

- 固件镜像、`CONFIG.TXT`、`PIN_MODE=LEFT_HS` 引脚定义**完全沿用上游**，刷完不用改配置
- 载板引出的 8 pin 顺序与上游 `LEFT_HS` 一一对应（GND / SWCLK / SWDIO / NRST / TX / RX / 3V3 / GND）

## 刷写前准备

`dfu-serial/` 需要一个应用固件 `.uf2`。从上游 release 下载后放到 `firmware/` 目录，
或直接 `flash.bat <路径>` 指定。

## 许可

MIT，见 [LICENSE](LICENSE)。上游项目同样为 MIT，原始版权归其作者所有；CMSIS-DAP 协议层版权归 ARM。
