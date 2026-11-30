# -*- coding: utf-8 -*-
"""UF2 -> 裸应用镜像 (bin)

nRF52 的 UF2 里每块 512 字节：32 字节头 + 最多 476 字节数据 + 结尾魔数。
本脚本把所有块按目标地址拼成一个连续 bin，并打印起始地址、Family ID、SHA-256。

用法:
    python uf2_to_bin.py <输入.uf2> [输出.bin]
"""
import sys
import os
import struct
import hashlib

UF2_MAGIC0 = 0x0A324655
UF2_MAGIC1 = 0x9E5D5157
UF2_MAGIC_END = 0x0AB16F30
FAMILY_NRF52840 = 0xADA52840


def convert(path, out_path=None):
    data = open(path, 'rb').read()
    if len(data) % 512:
        raise ValueError('文件大小不是 512 的整数倍：%d' % len(data))

    blocks = {}
    family = None
    for off in range(0, len(data), 512):
        b = data[off:off + 512]
        m0, m1, flags, addr, size, bno, nb, fam = struct.unpack('<8I', b[:32])
        if m0 != UF2_MAGIC0 or m1 != UF2_MAGIC1:
            raise ValueError('第 %d 块不是合法 UF2（魔数不符）' % (off // 512))
        if struct.unpack('<I', b[508:512])[0] != UF2_MAGIC_END:
            raise ValueError('第 %d 块结尾魔数不符' % (off // 512))
        if size > 476:
            raise ValueError('第 %d 块数据长度异常：%d' % (off // 512, size))
        blocks[addr] = b[32:32 + size]
        family = fam

    base = min(blocks)
    top = max(blocks) + len(blocks[max(blocks)])
    buf = bytearray(top - base)
    for a, p in blocks.items():
        buf[a - base:a - base + len(p)] = p

    if out_path is None:
        out_path = os.path.splitext(path)[0] + '.bin'
    with open(out_path, 'wb') as f:
        f.write(buf)

    print('块数      : %d' % len(blocks))
    print('起始地址  : 0x%08X' % base)
    print('结束地址  : 0x%08X' % top)
    print('镜像大小  : %d 字节 (%.1f KB)' % (len(buf), len(buf) / 1024.0))
    print('Family ID : 0x%08X%s' % (family, '  (nRF52840 应用区)' if family == FAMILY_NRF52840 else ''))
    print('SHA-256   : %s' % hashlib.sha256(buf).hexdigest().upper())
    print('输出文件  : %s' % out_path)

    if base != 0x26000:
        print('\n[注意] 起始地址不是 0x26000，请确认目标 Bootloader 的应用区偏移！')
    return out_path, base, buf


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    convert(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
