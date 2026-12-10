"""Compone las capturas reales de C10 en láminas de revisión."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).parent / "capturas" / "implementacion"
OUT = BASE
FONT = "C:/Windows/Fonts/segoeuib.ttf"
SMALL = "C:/Windows/Fonts/segoeui.ttf"
INK = (32, 32, 30)
MUTED = (104, 104, 97)
PAGE = (237, 235, 229)
CARD = (255, 255, 255)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def board(items, columns, width, name):
    thumb_h = round(width * 844 / 390)
    pad, label_h, title_h = 24, 40, 54
    rows = (len(items) + columns - 1) // columns
    sheet_w = pad + columns * (width + pad)
    sheet_h = title_h + pad + rows * (label_h + thumb_h + pad)
    sheet = Image.new("RGB", (sheet_w, sheet_h), PAGE)
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, pad // 2), "VELZIA GO · C10 · IMPLEMENTACIÓN REAL", font=font(FONT, 18), fill=INK)
    draw.text((sheet_w - pad - 250, pad // 2 + 4), "Expo web · datos sintéticos", font=font(SMALL, 11), fill=MUTED)
    for index, (label, filename) in enumerate(items):
        row, column = divmod(index, columns)
        x = pad + column * (width + pad)
        y = title_h + pad + row * (label_h + thumb_h + pad)
        draw.text((x + 2, y + 8), label, font=font(FONT, 12), fill=INK)
        image = Image.open(BASE / filename).convert("RGB").resize((width, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(image, (x, y + label_h))
        draw.rectangle((x - 1, y + label_h - 1, x + width, y + label_h + thumb_h), outline=(217, 214, 206))
    sheet.save(OUT / name, optimize=True)
    print(name, sheet.size)


board([
    ("01 · Por pagar", "c10-ready.png"),
    ("02 · Abriendo Mercado Pago", "c10-opening.png"),
    ("03 · Pendiente", "c10-pending.png"),
    ("04 · Confirmado", "c10-confirmed.png"),
    ("05 · No completado", "c10-failure.png"),
    ("06 · Incierto", "c10-uncertain.png"),
    ("07 · No disponible", "c10-unavailable.png"),
    ("08 · Error de carga", "c10-error.png"),
    ("09 · Preparando", "c10-loading.png"),
], 3, 260, "c10-implementacion.png")

board([
    ("Por pagar", "c10-ready.png"),
    ("Abriendo", "c10-opening.png"),
    ("Pendiente", "c10-pending.png"),
    ("Confirmado", "c10-confirmed.png"),
], 4, 280, "c10-flujo-implementacion.png")
