# 无硬件刷写（串口 DFU）工具包

部分 nRF52840 开发板（例如淘宝常见的 **ProMicro NRF52840 / TEENSY ROBOT** 版本）烧的是**精简版 Adafruit/nice!nano Bootloader**：

- 只暴露一个 CDC 串口（设备名 `nRF Serial`）
- **没有 UF2 大容量存储** → 官方文档里的「双击 RST 拖拽 UF2」这条路走不通
- 也没有 RST 按键（只有排针上的 `RST` 孔，还经常操作不到）

本工具包用 **纯软件** 的方式解决：不焊线、不接 JLink、不碰 SWD，只靠一根**能传数据的 USB 线**。

---

## 一、原理

```
PC ──USB CDC──> Bootloader(串口 DFU 模式) ──写 Flash──> 应用区 0x26000
```

1. 用 **1200 bps 触摸**让当前应用主动跳进 Bootloader（Adafruit nRF52 核心特性）
2. 走 Nordic 的 **HCI-over-SLIP 串口 DFU 协议**下传镜像
3. Bootloader 自己校验 CRC、写入应用区、跳转

协议层只依赖 `pyserial`，不需要 `nrfutil`、不需要编译工具链、不需要联网。

---

## 二、用法

### 最简单：一键脚本（Windows）

```bat
flash.bat
```

默认刷 `..\firmware\wireless_daplink_v7.1.1_hs_pins.uf2`。也可以指定任意 UF2：

```bat
flash.bat D:\download\my_firmware.uf2
```

### 手动两步

```bash
pip install pyserial

python uf2_to_bin.py firmware/wireless_daplink_v7.1.1_hs_pins.uf2 app.bin
python dfu_flash.py app.bin
```

输出示例：

```
固件 app.bin  270336 字节 (264.0 KB)
=== 第 1 次尝试 ===
  板子在应用模式，发送 1200bps 触摸 ...
  Bootloader 就绪：COM13
   START  app_size=270336 ... OK
   等待擦除 17s（66 页）...
   INIT   ... OK
   DATA   528 包 ...
          12.12%  32768/270336  4.0s
          ...
         100.00%  270336/270336  32.8s
   STOP   ... OK（Bootloader 正在校验并激活）

*** 刷写完成 ***
```

成功标志：约 40 秒后板子重新枚举出
`CMSIS-DAP v2`(WinUSB) + `USB 串行设备` + `WirelessDAP Telemetry`(WinUSB) + `WIRELESSDAP` 虚拟盘。

---

## 三、参数

| 参数 | 默认 | 说明 |
|---|---|---|
| `--port` | 自动 | 指定串口，如 `COM13`。默认按 VID `239A` 自动查找 |
| `--sd-req` | `0xFFFE` | 要求的 SoftDevice 固件 ID。`0xFFFE` = 任意（推荐）；S140 6.1.1 为 `0x00B6` |
| `--erase-wait` | 自动 | START 后等待擦除的秒数，默认 `max(14, 页数×0.25)` |
| `--baud` | 115200 | CDC 是虚拟串口，波特率不影响实际速度 |

---

## 四、适用范围

能用的前提：Bootloader 是 **Adafruit nRF52 系（含 nice!nano 衍生版）**，且暴露 CDC 串口。

判断方法（Windows 设备管理器）：

| 设备 | 说明 |
|---|---|
| `USB\VID_239A&PID_8029`（应用模式） | ✅ 可以刷 |
| `USB\VID_239A&PID_00B3`（Bootloader） | ✅ 已在 DFU 模式 |
| 出现 `NRF52BOOT` / `NICENANO` 磁盘 | ✅ 这种板子直接拖 UF2 更省事，不用本工具 |
| 其他 VID | ❌ 不适用，请用 JLink/SWD |

---

## 五、踩过的坑（都是实测踩出来的）

### 1. START 之后不能立刻发 INIT

Bootloader 收到 START 会**同步擦除**应用区（264 KB ≈ 66 页，需要 10 秒以上）。擦除期间状态机停在 `PREPARING`，
此时收到 INIT 会被判非法，直接走 `APP_ERROR_CHECK` **复位**——现象是"板子突然重启回应用，串口消失"。

所以 `dfu_flash.py` 在 START 后固定等待擦除完成再发 INIT，失败时还会自动加长等待重试。

### 2. init packet 末尾两字节是「固件 CRC16」，不是「包头 CRC」

```
52 00 | 68 CE | 01 00 00 00 | 01 00 | FE FF | <固件CRC16>
设备类型 设备版本  应用版本    SD数量  SD列表    ← 这两字节最容易搞错
```

CRC 算法是 Nordic 版 CRC-16-CCITT（init `0xFFFF`，逐位 MSB）。
校验方法：拿厂商的 `sd_bl.bin`（190016 字节）算，结果应等于 manifest 里的 `firmware_crc16`。

### 3. SoftDevice 白名单

Bootloader 会把 init packet 里的 SD 列表和芯片内实际的 `SD_FWID` 比对，不匹配直接复位。
**填 `0xFFFE` 表示「任意 SoftDevice」**，能避开所有版本差异——这也是默认值。

### 4. 传输层有序号，必须对齐

应答字节里 `(data[0] >> 3) & 7` 是**设备期望的下一个序号**。上一轮刷写中断后设备的序号不会归零，
所以发送端要按应答回填序号重发，否则会一直收不到正确 ACK。

### 5. 状态机残留

刷写失败后 Bootloader 可能停在半截会话（不再是 `IDLE`），新的 START 会被拒。
脚本会先灌一个非法 INIT 包触发 `APP_ERROR_CHECK` 复位，把状态机清回 `IDLE` 再开始。

---

## 六、局限

- 只能写**应用区**（`0x26000` 起），不能改 Bootloader 和 SoftDevice
  → 想换回完整 UF2 Bootloader，仍需 JLink + 背面 SWD 焊盘（`VDD/DIO/CLK/GND`）
- 速度约 **8 KB/s**（264 KB 用 33 秒），这是串口 DFU 的物理上限，不是 bug
- 刷写过程中**不要拔线**；万一中断，重新插拔再跑一次即可，Bootloader 不会丢

---

## 七、文件说明

| 文件 | 作用 |
|---|---|
| `uf2_to_bin.py` | UF2 → 裸 bin，自动识别起始地址、Family ID，打印 SHA-256 |
| `dfu_flash.py` | 串口 DFU 刷写器（本文档的核心） |
| `flash.bat` | Windows 一键脚本（转换 + 刷写） |
