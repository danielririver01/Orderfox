"""Compone las láminas PNG de la propuesta C10 a partir de las capturas.

Uso:  python docs/05-MARKETPLACE/propuesta-go-c10/componer.py
No requiere red. Reproducible con las capturas de `capturas/`.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
CAPTURES = ROOT / "capturas"
ASSETS = ROOT.parents[2] / "mobile" / "apps" / "clientes" / "assets"
BOLD = ASSETS / "PlusJakartaSans-Bold.ttf"
REGULAR = ASSETS / "PlusJakartaSans-Regular.ttf"

PAGE = "#EDEBE5"
INK = "#20201E"
MUTED = "#686861"
ACCENT = "#B83B13"
SURFACE = "#FFFFFF"
LINE = "#DAD6CC"

font_title = ImageFont.truetype(str(BOLD), 54)
font_sub = ImageFont.truetype(str(REGULAR), 24)
font_label = ImageFont.truetype(str(BOLD), 24)
font_small = ImageFont.truetype(str(REGULAR), 18)

STATES = [
    ("ready", "01 · Por pagar"),
    ("opening", "02 · Abriendo Mercado Pago"),
    ("pending", "03 · Pago pendiente"),
    ("confirmed", "04 · Pago confirmado"),
    ("failure", "05 · No completado"),
    ("uncertain", "06 · Resultado incierto"),
    ("unavailable", "07 · No disponible"),
]


def phone(name):
    image = Image.open(CAPTURES / f"{name}.png").convert("RGB")
    return image


def paste_center(canvas, image, x, y):
    canvas.paste(image, (x, y))


def board():
    sample = phone("ready")
    width, height = sample.size
    margin, gap, label_gap = 84, 56, 18
    columns = 4
    rows = 2
    header = 196
    footer = 92
    label_height = 42
    canvas_w = margin * 2 + columns * width + (columns - 1) * gap
    canvas_h = header + rows * (label_height + label_gap + height) + (rows - 1) * 46 + footer
    canvas = Image.new("RGB", (canvas_w, canvas_h), PAGE)
    draw = ImageDraw.Draw(canvas)

    draw.text((margin, 62), "Velzia GO · C10", font=font_title, fill=INK)
    draw.text((margin, 130), "Pago y resultado del pedido  ·  propuesta visual con datos de muestra",
              font=font_sub, fill=MUTED)
    badge = "Pendiente de aprobación"
    box = draw.textbbox((0, 0), badge, font=font_small)
    pad = 16
    badge_w = box[2] - box[0] + pad * 2
    badge_h = box[3] - box[1] + pad * 2
    bx = canvas_w - margin - badge_w
    draw.rounded_rectangle((bx, 66, bx + badge_w, 66 + badge_h), radius=badge_h // 2,
                           fill=SURFACE, outline=LINE, width=2)
    draw.text((bx + pad, 66 + pad - 2), badge, font=font_small, fill=INK)

    for index, (name, label) in enumerate(STATES):
        row, column = divmod(index, columns)
        x = margin + column * (width + gap)
        y = header + row * (label_height + label_gap + height + 46)
        draw.text((x, y), label, font=font_label, fill=INK)
        paste_center(canvas, phone(name), x, y + label_height + label_gap)

    draw.line((margin, canvas_h - footer + 18, canvas_w - margin, canvas_h - footer + 18),
              fill=LINE, width=2)
    draw.text((margin, canvas_h - footer + 38),
              "No crea preferencias ni cobra: es una maqueta para aprobar la composición.",
              font=font_small, fill=MUTED)
    canvas.save(CAPTURES / "laminas-c10.png", optimize=True)
    return canvas.size


def arrow(draw, x, y, length):
    draw.line((x, y, x + length - 16, y), fill=MUTED, width=4)
    draw.polygon([(x + length, y), (x + length - 20, y - 11), (x + length - 20, y + 11)], fill=MUTED)


def flow():
    names = [("ready", "Pagar"), ("pending", "Pendiente"), ("confirmed", "Confirmado")]
    sample = phone("ready")
    width, height = sample.size
    margin, gap, label_height = 84, 72, 54
    header = 196
    footer = 96
    canvas_w = margin * 2 + 3 * width + 2 * gap
    canvas_h = header + label_height + height + footer
    canvas = Image.new("RGB", (canvas_w, canvas_h), PAGE)
    draw = ImageDraw.Draw(canvas)

    draw.text((margin, 62), "Recorrido del pago", font=font_title, fill=INK)
    draw.text((margin, 130), "Velzia GO · C10  ·  de pagar a confirmado, sin perder el pedido",
              font=font_sub, fill=MUTED)

    for index, (name, label) in enumerate(names):
        x = margin + index * (width + gap)
        draw.text((x, header), label, font=font_label, fill=INK)
        paste_center(canvas, phone(name), x, header + label_height)
        if index < 2:
            arrow(draw, x + width + 16, header + label_height + height // 2, gap - 32)

    draw.line((margin, canvas_h - footer + 18, canvas_w - margin, canvas_h - footer + 18),
              fill=LINE, width=2)
    draw.text((margin, canvas_h - footer + 38),
              "El estado confirmado solo se muestra tras la confirmación del servidor.",
              font=font_small, fill=MUTED)
    canvas.save(CAPTURES / "flujo-c10.png", optimize=True)
    return canvas.size


if __name__ == "__main__":
    print({"laminas": board(), "flujo": flow()})
