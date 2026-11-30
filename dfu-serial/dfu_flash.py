# -*- coding: utf-8 -*-
"""nRF52 串口 DFU 刷写器（无需 JLink / 无需 SWD / 无需拖拽 UF2）

适配「只提供 CDC 串口、没有 UF2 大容量存储」的精简版 Adafruit/nice!nano Bootloader。
协议为 Nordic 的 HCI-over-SLIP 串口 DFU，纯 pyserial 实现，无第三方依赖。

  PC ──USB CDC──> Bootloader(串口DFU) ──写Flash──> 应用区 0x26000

用法:
    python dfu_flash.py app.bin                 # 自动找板子、自动进 DFU、自动刷
    python dfu_flash.py app.bin --port COM13
    python dfu_flash.py app.bin --sd-req 0xB6   # 指定 SoftDevice ID（默认 0xFFFE=任意）

常用参数:
    --erase-wait   START 后等待擦除的秒数（默认按镜像大小自动算，最小 14s）
    --baud         串口波特率（CDC 为虚拟串口，波特率不影响速度，默认 115200）
"""
import sys
import time
import struct
import argparse

try:
    import serial
    import serial.tools.list_ports as lp
except ImportError:
    sys.exit('缺少 pyserial：pip install pyserial')

# ---- 协议常量（与 Bootloader 的 dfu_types.h / nrfutil 一致）----
PKT_TYPE_HCI = 14
T_INIT, T_START, T_DATA, T_STOP = 1, 3, 4, 5
MODE_APP = 4
PROBE_TYPE = 9          # 未知类型：Bootloader 的 dispatch 不会做任何事，可安全当“探针”
CHUNK = 512             # 单包最大负载
PAGE = 4096
DEV_TYPE = 0x0052       # Adafruit Bootloader 固定要求 0x0052
DEV_REV = 52840

VID_APP = '239A:8029'       # 应用模式（出厂测试固件等）
VID_BOOT = '239A:00B3'      # nice!nano 系 Bootloader


# ---------------------------------------------------------------- SLIP / CRC

def crc16(data, crc=0xFFFF):
    """Nordic 版 CRC-16-CCITT（init 0xFFFF，逐位 MSB），与 nrfutil 完全一致"""
    for b in data:
        crc = ((crc >> 8) & 0x00FF) | ((crc << 8) & 0xFF00)
        crc ^= b
        crc ^= (crc & 0x00FF) >> 4
        crc ^= ((crc << 8) << 4) & 0xFFFF
        crc ^= (((crc & 0x00FF) << 4) << 1) & 0xFFFF
    return crc & 0xFFFF


def slip_enc(raw):
    out = bytearray()
    for c in raw:
        if c == 0xC0:
            out += b'\xDB\xDC'
        elif c == 0xDB:
            out += b'\xDB\xDD'
        else:
            out.append(c)
    return bytes(out)


def slip_dec(raw):
    out = bytearray()
    i = 0
    while i < len(raw):
        c = raw[i]
        if c == 0xDB:
            if i + 1 >= len(raw):
                break
            out.append(0xC0 if raw[i + 1] == 0xDC else 0xDB)
            i += 2
        else:
            out.append(c)
            i += 1
    return bytes(out)


# ---------------------------------------------------------------- 传输层

class Link:
    """一个带序号/ACK 的 HCI-over-SLIP 链路"""

    def __init__(self, port, baud=115200, verbose=False):
        self.s = serial.Serial(port, baud, timeout=0.05)
        self.seq = 0
        self.verbose = verbose

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass

    def _frame(self, payload):
        ln = len(payload)
        # 4 字节 SLIP 头：seq | (seq+1)<<3 | 数据完整性 | 可靠包；包类型与长度；校验字节
        b0 = self.seq | (((self.seq + 1) % 8) << 3) | (1 << 6) | (1 << 7)
        b1 = PKT_TYPE_HCI | ((ln & 0x0F) << 4)
        b2 = (ln & 0xFF0) >> 4
        b3 = (-(b0 + b1 + b2)) & 0xFF
        pre = bytes([b0, b1, b2, b3])
        c = crc16(pre + payload)
        return b'\xC0' + slip_enc(pre + payload + bytes([c & 0xFF, (c >> 8) & 0xFF])) + b'\xC0'

    def _ack(self, timeout):
        buf = bytearray()
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                d = self.s.read(64)
            except serial.SerialException:
                return None
            if d:
                buf += d
                if buf.count(b'\xC0') >= 2:
                    break
        if buf.count(b'\xC0') < 2:
            return None
        a = buf.index(b'\xC0')
        b = buf.index(b'\xC0', a + 1)
        data = slip_dec(buf[a + 1:b])
        return (data[0] >> 3) & 0x07 if data else None

    def send(self, payload, timeout=2.0, tries=8):
        """发送一个包并等待 ACK；序号对不上时按设备应答的期望值重新对齐"""
        last = None
        for _ in range(tries):
            expect = (self.seq + 1) % 8
            self.s.reset_input_buffer()
            self.s.write(self._frame(payload))
            last = self._ack(timeout)
            if last == expect:
                self.seq = expect
                return True
            if last is not None:
                self.seq = last      # 应答里带的就是设备期望的下一个序号
        raise RuntimeError('包无应答（期望 ack=%d，实际 %s）' % ((self.seq + 1) % 8, last))


# ---------------------------------------------------------------- 板子发现

def find_board():
    """返回 (端口, 是否在 Bootloader)"""
    for p in lp.comports():
        if VID_BOOT in p.hwid:
            return p.device, True
        if VID_APP in p.hwid:
            return p.device, False
    return None, False


def touch_1200(port):
    """1200bps 触摸：让应用跳进 Bootloader（Adafruit nRF52 核心特性）"""
    try:
        s = serial.Serial(port, 1200, timeout=0.5)
        time.sleep(0.3)
        s.dtr = False
        s.rts = False
        time.sleep(0.5)
        s.close()
        return True
    except Exception as e:
        print('   触摸失败：', e)
        return False


def wait_device(timeout=12):
    t0 = time.time()
    while time.time() - t0 < timeout:
        port, bl = find_board()
        if port:
            return port, bl
        time.sleep(0.25)
    return None, False


def force_reset(port):
    """给任意 DFU 状态喂一个非法 INIT 包，触发 Bootloader 的 APP_ERROR_CHECK 复位，
    从而把状态机清回 IDLE（上一轮刷写中断会残留状态，导致新的 START 被拒）"""
    try:
        L = Link(port)
        L.s.write(L._frame(struct.pack('<I', T_INIT) + b'\x00' * 12))
        time.sleep(0.3)
        L.close()
    except Exception:
        pass


def open_ready(deadline=15, verbose=False):
    """反复开端口发探针包，直到收到 ACK（说明 CPU 活着、序号已对齐）"""
    t0 = time.time()
    while time.time() - t0 < deadline:
        port, _ = find_board()
        if not port:
            time.sleep(0.3)
            continue
        try:
            L = Link(port, verbose=verbose)
        except Exception:
            time.sleep(0.3)
            continue
        try:
            if L.send(struct.pack('<I', PROBE_TYPE) + b'\x00' * 4, timeout=0.6, tries=3):
                return L, port
        except Exception:
            pass
        L.close()
        time.sleep(0.4)
    return None, None


# ---------------------------------------------------------------- 刷写

def build_init_packet(fw, sd_req):
    """legacy DFU 的 init packet：
       设备类型 + 设备版本 + 应用版本 + SD 数量 + SD 列表 + 【固件 CRC16】
    注意最后两字节是“固件本身的 CRC16”，不是包头 CRC，这是最容易搞错的地方。"""
    p = struct.pack('<HHI', DEV_TYPE, DEV_REV, 1)
    p += struct.pack('<H', 1)
    p += struct.pack('<H', sd_req)
    return p + struct.pack('<H', crc16(fw))


def do_dfu(L, fw, sd_req, erase_wait):
    total = len(fw)
    init = build_init_packet(fw, sd_req)

    print('   START  app_size=%d ...' % total, end='', flush=True)
    L.send(struct.pack('<I', T_START) + struct.pack('<I', MODE_APP)
           + struct.pack('<I', 0) + struct.pack('<I', 0) + struct.pack('<I', total))
    print(' OK')

    # 关键：Bootloader 在 START 里同步擦除应用区，状态机 PREPARING->RDY。
    # 擦除期间发 INIT 会被判非法并复位，所以必须等够。
    print('   等待擦除 %ds（%d 页）...' % (erase_wait, total // PAGE), flush=True)
    time.sleep(erase_wait)

    print('   INIT   ...', end='', flush=True)
    L.send(struct.pack('<I', T_INIT) + init + b'\x00\x00', timeout=3.0)
    print(' OK')

    n = (total + CHUNK - 1) // CHUNK
    print('   DATA   %d 包 ...' % n, flush=True)
    t0 = time.time()
    for i, off in enumerate(range(0, total, CHUNK)):
        L.send(struct.pack('<I', T_DATA) + fw[off:off + CHUNK], timeout=1.5, tries=10)
        if (i + 1) % 64 == 0 or i + 1 == n:
            print('          %6.2f%%  %d/%d  %.1fs' % (
                100.0 * (i + 1) / n, min((i + 1) * CHUNK, total), total, time.time() - t0), flush=True)

    print('   STOP   ...', end='', flush=True)
    L.send(struct.pack('<I', T_STOP), timeout=3.0)
    print(' OK（Bootloader 正在校验并激活）', flush=True)
    time.sleep(6)


def flash(bin_path, port=None, sd_req=0xFFFE, erase_wait=None, baud=115200):
    fw = open(bin_path, 'rb').read()
    print('固件 %s  %d 字节 (%.1f KB)' % (bin_path, len(fw), len(fw) / 1024.0))
    if erase_wait is None:
        # 留足余量：每页按 0.25s 估，最少 14s
        erase_wait = max(14, int(((len(fw) // PAGE) + 2) * 0.25))

    for attempt in range(1, 4):
        print('\n=== 第 %d 次尝试 ===' % attempt)
        try:
            if port and attempt == 1:
                cur, is_bl = port, True
            else:
                cur, is_bl = find_board()

            if cur and is_bl:
                print('  板子在 Bootloader，先软复位清理状态机 ...')
                force_reset(cur)
                time.sleep(3.0)
                cur, is_bl = find_board()

            if cur and not is_bl:
                print('  板子在应用模式，发送 1200bps 触摸 ...')
                touch_1200(cur)
                time.sleep(3.5)

            L, cur = open_ready()
            if not L:
                print('  Bootloader 未就绪，重试')
                continue
            print('  Bootloader 就绪：%s' % cur)
            do_dfu(L, fw, sd_req, erase_wait)
            L.close()
            print('\n*** 刷写完成 ***')
            return True
        except Exception as e:
            print('  失败：%s: %s' % (type(e).__name__, e))
            time.sleep(1.5)
    return False


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='nRF52 串口 DFU 刷写器')
    ap.add_argument('bin', help='应用镜像 (.bin)')
    ap.add_argument('--port', default=None, help='指定端口，如 COM13；默认自动查找')
    ap.add_argument('--sd-req', default='0xFFFE',
                    help='要求的 SoftDevice ID，默认 0xFFFE(任意)；S140 6.1.1 为 0x00B6')
    ap.add_argument('--erase-wait', type=int, default=None, help='START 后等待擦除秒数')
    ap.add_argument('--baud', type=int, default=115200, help='串口波特率(CDC 虚拟串口不影响速度)')
    a = ap.parse_args()

    ok = flash(a.bin, port=a.port, sd_req=int(a.sd_req, 16),
               erase_wait=a.erase_wait, baud=a.baud)
    sys.exit(0 if ok else 1)
