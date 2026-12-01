from pathlib import Path
from typing import Tuple
from PIL import Image, ImageDraw

from app.config import IMAGES_DIR


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (140, 45, 80)
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore


def _shade(rgb: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor))) for c in rgb)  # type: ignore


def _tint(rgb: Tuple[int, int, int], amount: float) -> Tuple[int, int, int]:
    return tuple(
        max(0, min(255, int(c + (255 - c) * amount))) for c in rgb
    )  # type: ignore


def generate_garment_image(
    filename: str,
    sub_category: str,
    color_hex: str,
    pattern: str = "embroidered",
) -> Path:
    """
    Generate a clean studio fashion illustration PNG with distinct garment silhouettes,
    color palettes, and texture details for UI display and real CV feature extraction.
    """
    out_path = IMAGES_DIR / filename
    W, H = 480, 640
    base = _hex_to_rgb(color_hex)
    dark = _shade(base, 0.72)
    light = _tint(base, 0.35)
    gold = (224, 184, 98)

    # Soft warm studio backdrop
    img = Image.new("RGB", (W, H), (249, 245, 243))
    draw = ImageDraw.Draw(img)

    # Subtle studio gradient arch
    for y in range(40, H - 30):
        t = (y - 40) / (H - 70)
        bg_c = (
            int(252 - t * 10),
            int(246 - t * 12),
            int(244 - t * 10),
        )
        draw.line([(36, y), (W - 36, y)], fill=bg_c)

    # Studio shadow at bottom
    draw.ellipse([130, 565, 350, 595], fill=(232, 224, 221))

    sc = sub_category.lower()

    if sc in ("lehenga", "anarkali", "gown"):
        # Bodice / Choli
        draw.polygon([(195, 110), (285, 110), (275, 220), (205, 220)], fill=dark, outline=dark)
        # Neckline scoop
        draw.pieslice([216, 95, 264, 145], start=0, end=180, fill=(249, 245, 243))
        if sc == "gown":
            # Cape sleeves for gown
            draw.polygon([(195, 115), (130, 320), (175, 330), (205, 190)], fill=light)
            draw.polygon([(285, 115), (350, 320), (305, 330), (275, 190)], fill=light)
        # Flared skirt
        flare = 105 if sc == "lehenga" else 90
        draw.polygon(
            [(202, 224), (278, 224), (278 + flare, 560), (202 - flare, 560)],
            fill=base,
            outline=dark,
        )
        # Pleat lines
        for px in range(-3, 4):
            top_x = 240 + px * 11
            bot_x = 240 + px * 36
            draw.line([(top_x, 226), (bot_x, 558)], fill=dark, width=2)
        # Hem border
        draw.polygon(
            [(202 - flare + 6, 535), (278 + flare - 6, 535), (278 + flare, 560), (202 - flare, 560)],
            fill=gold if "embroider" in pattern or "zari" in pattern else dark,
        )

    elif sc == "saree":
        # Fitted blouse
        draw.polygon([(195, 110), (285, 110), (275, 210), (205, 210)], fill=dark)
        draw.pieslice([216, 98, 264, 142], start=0, end=180, fill=(249, 245, 243))
        # Draped skirt
        draw.polygon([(198, 212), (282, 212), (312, 560), (168, 560)], fill=base)
        # Diagonal pallu drape
        draw.polygon([(195, 112), (235, 112), (315, 360), (265, 385)], fill=light, outline=gold)
        # Vertical pleats
        for x_off in (-16, -6, 4, 14):
            draw.line([(240 + x_off, 215), (240 + x_off * 2, 558)], fill=dark, width=2)
        # Gold zari border
        draw.rectangle([168, 540, 312, 560], fill=gold)

    elif sc in ("kurta", "sherwani"):
        # Sleeves
        draw.polygon([(185, 120), (135, 290), (168, 300), (195, 175)], fill=dark)
        draw.polygon([(295, 120), (345, 290), (312, 300), (285, 175)], fill=dark)
        # Kurta / Sherwani body
        draw.polygon([(185, 115), (295, 115), (318, 445), (162, 445)], fill=base, outline=dark)
        # Collar & placket
        draw.rectangle([232, 115, 248, 260], fill=gold if sc == "sherwani" else light)
        # Trousers / Churidar below
        draw.rectangle([196, 445, 232, 560], fill=light)
        draw.rectangle([248, 445, 284, 560], fill=light)

    elif sc in ("dress", "blazer", "suit"):
        if sc == "blazer":
            draw.polygon([(180, 115), (300, 115), (320, 340), (160, 340)], fill=base)
            draw.polygon([(180, 115), (140, 290), (170, 295), (195, 165)], fill=dark)
            draw.polygon([(300, 115), (340, 290), (310, 295), (285, 165)], fill=dark)
            # Lapels
            draw.polygon([(215, 115), (240, 225), (265, 115)], fill=(245, 242, 240))
            # Trousers
            draw.polygon([(185, 342), (235, 342), (225, 560), (175, 560)], fill=dark)
            draw.polygon([(245, 342), (295, 342), (305, 560), (255, 560)], fill=dark)
        else:
            # Midi/Wrap dress
            draw.polygon([(195, 115), (285, 115), (272, 235), (208, 235)], fill=dark)
            draw.pieslice([215, 100, 265, 155], start=0, end=180, fill=(249, 245, 243))
            draw.polygon([(205, 235), (275, 235), (335, 520), (145, 520)], fill=base)
            draw.rectangle([203, 228, 277, 244], fill=gold)

    elif sc == "blouse":
        draw.polygon([(170, 175), (310, 175), (295, 360), (185, 360)], fill=base, outline=dark)
        draw.polygon([(170, 175), (125, 265), (155, 275), (185, 215)], fill=light)
        draw.polygon([(310, 175), (355, 265), (325, 275), (295, 215)], fill=light)
        draw.pieslice([205, 160, 275, 220], start=0, end=180, fill=(249, 245, 243))

    elif sc in ("jewelry", "earrings", "choker"):
        # Necklace arc + matching earrings
        draw.arc([145, 140, 335, 340], start=15, end=165, fill=gold, width=10)
        for angle_x in range(165, 320, 22):
            y_drop = 310 + int(30 * (1 - abs(angle_x - 240) / 90))
            draw.ellipse([angle_x - 8, y_drop, angle_x + 8, y_drop + 18], fill=base, outline=gold, width=2)
        # Jhumka pair
        for ex in (140, 340):
            draw.ellipse([ex - 14, 385, ex + 14, 413], fill=gold)
            draw.polygon([(ex - 22, 445), (ex + 22, 445), (ex + 12, 415), (ex - 12, 415)], fill=base, outline=gold)

    elif sc in ("clutch", "potli", "bag"):
        # Luxury clutch / potli bag
        draw.arc([195, 175, 285, 255], start=180, end=360, fill=gold, width=6)
        draw.rounded_rectangle([140, 240, 340, 420], radius=24, fill=base, outline=gold, width=4)
        draw.polygon([(145, 248), (240, 330), (335, 248)], fill=light, outline=gold)
        draw.ellipse([230, 322, 250, 342], fill=gold)

    else:
        # Heels / Footwear
        for offset_x in (-55, 55):
            cx = 240 + offset_x
            draw.polygon(
                [(cx - 38, 390), (cx + 42, 435), (cx + 46, 455), (cx - 42, 425)],
                fill=base,
                outline=dark,
            )
            # Stiletto / block heel
            draw.rectangle([cx - 38, 425, cx - 24, 515], fill=gold)
            draw.arc([cx - 20, 355, cx + 35, 425], start=190, end=350, fill=gold, width=4)

    # Decorative embroidery / sequin / floral texture overlay
    pat = pattern.lower()
    if any(k in pat for k in ("embroider", "zari", "sequin", "mirror")):
        step_y = 28
        for idx_y, py in enumerate(range(245, 525, step_y)):
            span = 40 + (py - 245) // 4
            for px in range(240 - span, 240 + span + 1, 24):
                if sc in ("jewelry", "clutch", "heels", "sandals"):
                    continue
                dot_c = gold if (idx_y + px) % 2 == 0 else light
                draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=dot_c)
    elif "floral" in pat:
        for px, py in [(215, 280), (265, 320), (195, 390), (255, 430), (220, 490)]:
            draw.ellipse([px - 9, py - 9, px + 9, py + 9], fill=light)
            draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=gold)
    elif "stripe" in pat:
        for py in range(240, 520, 22):
            draw.line([(175, py), (305, py)], fill=light, width=3)

    img.save(out_path, format="PNG")
    return out_path
