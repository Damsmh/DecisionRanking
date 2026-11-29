"""Render a multi-resolution Windows icon from the checked-in SVG."""
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def make_icon(source: Path, target: Path) -> None:
    renderer = QSvgRenderer(str(source))
    if not renderer.isValid():
        raise ValueError(f"Invalid SVG: {source}")
    sizes = (16, 24, 32, 48, 64, 128, 256)
    directory = bytearray(struct.pack("<3H", 0, 1, len(sizes)))
    offset = 6 + 16 * len(sizes)
    images = []
    for size in sizes:
        image = QImage(size, size, QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        renderer.render(painter)
        painter.end()
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        if not image.save(buffer, "PNG"):
            raise RuntimeError("Could not encode icon image")
        png = bytes(buffer.data())
        dimension = size % 256
        directory.extend(struct.pack("<4B2H2I", dimension, dimension, 0, 0, 1, 32, len(png), offset))
        images.append(png)
        offset += len(png)
    target.write_bytes(bytes(directory) + b"".join(images))


if __name__ == "__main__":
    make_icon(Path(sys.argv[1]), Path(sys.argv[2]))
