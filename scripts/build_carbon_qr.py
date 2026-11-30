"""Generate slide-ready QR images matching the existing website QR style."""
from pathlib import Path
from PIL import Image, ImageDraw
from reportlab.graphics.barcode.qr import QrCodeWidget

ROOT = Path(__file__).resolve().parents[1]
URL = "https://carboninversion.com/"


def main():
    code = QrCodeWidget(URL, barLevel="M")
    code.qr.make()
    modules = code.qr.modules
    border = 4
    size = len(modules) + 2 * border
    scale = 48
    image = Image.new("RGB", (size * scale, size * scale), "white")
    draw = ImageDraw.Draw(image)
    rectangles = []
    for row, values in enumerate(modules):
        for col, dark in enumerate(values):
            if dark:
                x, y = col + border, row + border
                draw.rectangle((x * scale, y * scale, (x + 1) * scale - 1,
                                (y + 1) * scale - 1), fill="black")
                rectangles.append(f'<rect x="{x}" y="{y}" width="1" height="1"/>')
    destination = ROOT / "output/Carbon-Inversion-QR"
    destination.parent.mkdir(exist_ok=True)
    image.save(destination.with_suffix(".png"))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size * scale}" '
           f'height="{size * scale}" viewBox="0 0 {size} {size}">'
           f'<rect width="{size}" height="{size}" fill="white"/>'
           '<g fill="black">' + ''.join(rectangles) + '</g></svg>')
    destination.with_suffix(".svg").write_text(svg)
    print(f"Created PNG and SVG for {URL}: {image.width} x {image.height}px")


if __name__ == "__main__":
    main()
