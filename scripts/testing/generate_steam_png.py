"""Capas de vapor RGBA reproducibles. Solo biblioteca estándar, sin fotografías."""
import math
from pathlib import Path
import struct
import zlib


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    size = 384
    for index, name in enumerate(('plume', 'drift', 'veil')):
        rows = bytearray()
        for y in range(size):
            rows.append(0)
            t = y / (size - 1)
            envelope = math.sin(math.pi * t) ** 1.8
            center = size * (.43 + index * .065) + 24 * math.sin(t * 8 + index * 1.8) + 7 * math.sin(t * 18 + index)
            spread = 4 + 9 * (1 - t) + 4 * math.sin(t * 6 + index) ** 2
            for x in range(size):
                distance = (x - center) / spread
                core = math.exp(-.5 * distance * distance)
                halo = math.exp(-.12 * distance * distance)
                alpha = round(150 * envelope * (.72 * core + .28 * halo))
                rows.extend((249, 248, 245, alpha))
        png = b'\x89PNG\r\n\x1a\n'
        png += chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0))
        png += chunk(b'IDAT', zlib.compress(bytes(rows), 9))
        png += chunk(b'IEND', b'')
        (folder / f'wisp-{name}.png').write_bytes(png)


if __name__ == '__main__':
    generate(Path(__file__).resolve().parents[2] / 'mobile/apps/clientes/assets/steam')
