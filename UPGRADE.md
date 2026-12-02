# 本项目在开源版基础上的三项升级

> 基于 [UnicornLZY/nrf52840-wireless-dap](https://github.com/UnicornLZY/nrf52840-wireless-dap) v7.1.1。
> 上游固件、协议、上位机全部保留不动，本目录只做**增量**：一套刷写工具、一份天线方案、一个外壳。

---

## 1. 无硬件刷写（`dfu-serial/`）

### 解决什么问题

部分 nRF52840 开发板（如 **ProMicro NRF52840 / TEENSY ROBOT** 版本）烧的是**精简版 nice!nano Bootloader**：

- 只有 CDC 串口（`nRF Serial`），**没有 UF2 大容量存储**
- 上游文档里的「双击 RST → 拖拽 UF2」走不通
- 板子上还没有 RST 按键，只有排针上的 `RST` 孔

### 怎么做的

用 **1200 bps 触摸**让应用跳进 Bootloader，再用 Nordic 的 **HCI-over-SLIP 串口 DFU** 协议写入，
纯 `pyserial` 实现，不需要 JLink、不需要 SWD、不需要 `nrfutil`、不需要编译工具链。

```bat
cd dfu-serial
flash.bat
```

约 40 秒刷完 264 KB，成功率与 JLink 相当。

### 踩过的四个坑（都在 `dfu-serial/README.md` 里写清楚了）

1. START 后必须**等擦除完成**才能发 INIT（否则 `APP_ERROR_CHECK` 直接复位）
2. init packet 末尾两字节是**固件 CRC16**，不是包头 CRC
3. SoftDevice 白名单填 `0xFFFE`（任意）最稳
4. 传输层有序号，必须按设备应答**回填对齐**

---

## 2. 天线与载板（`hardware/`）

### 问题

实测 1 米处只有 `-80 dBm`（理论 -32 ~ -38 dBm），**差 40 dB**。原因是这块 ProMicro 的板载天线紧贴 USB-C 金属壳，
地平面又太小，而且没有 IPEX 外接口。

### 方案

**低成本路线**：两块 nRF52840 开发板（¥25）+ 2 层载板（¥8，嘉立创可免费打样）+ FPC 天线（¥4）+ 排针阻容（¥2），**整套约 ¥39**，预期 **10~30 米**。
零天线成本备选：载板板边印刷 IFA（整套约 ¥35），预期 8~15 米。

详细尺寸、布局规则、模块改造步骤、无 VNA 的调试图法都在 [`hardware/antenna-design.md`](hardware/antenna-design.md)。

---

## 3. 外壳（`enclosure/`）

`enclosure/dap_case.scad` 是**参数化** OpenSCAD 模型，形态与你发的市售无线 DAPLink 一致：

- 一端 **USB-C** 出线
- 另一端 **2×4 排针（8 pin）**
- 侧壁可减薄到 1.0 mm 给天线留位置
- M2 自攻螺钉固定，分体两件，**FDM 免支撑**打印

改尺寸只改文件顶部参数区。出 STL：OpenSCAD 打开 → `F6` → File → Export as STL。

> ⚠️ 外壳材料**不能用**含金属粉、导电、碳纤维/石墨烯填充的线材，会直接屏蔽射频。

---

## 建议的上手顺序

1. **先刷固件**（`dfu-serial/`）→ 确认 CMSIS-DAP + DAPCFG 盘正常
2. **再打印外壳**（`enclosure/`）→ 先不装天线，验证装配尺寸
3. **最后改天线**（`hardware/`）→ 这一步不可逆，建议先在一块备用板上做

## 与上游的兼容性

- 固件镜像、`CONFIG.TXT` 参数、`PIN_MODE=LEFT_HS` 引脚定义**完全沿用上游**，刷完不需要改任何配置
- 载板引出的 8 pin 顺序与上游 `LEFT_HS` 一一对应，接线方式不变
