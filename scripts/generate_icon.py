from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SIZE = 512
BG_TOP = (36, 56, 86)
BG_BOTTOM = (24, 36, 54)
FG = (255, 255, 255, 230)
ACCENT = (74, 158, 255)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = PROJECT_ROOT / "assets"
FONTS_DIR = PROJECT_ROOT / "fonts"
PNG_PATH = ASSETS_DIR / "videopanel_icon.png"
ICO_PATH = ASSETS_DIR / "videopanel_icon.ico"


def make_linear_gradient(width: int, height: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (width, height), top)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        r = int(top[0] + (bottom[0] - top[0]) * (y / (height - 1)))
        g = int(top[1] + (bottom[1] - top[1]) * (y / (height - 1)))
        b = int(top[2] + (bottom[2] - top[2]) * (y / (height - 1)))
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    return img


def draw_play_symbol(draw: ImageDraw.ImageDraw, center: tuple[int, int], scale: float = 0.5):
    cx, cy = center
    size = int(SIZE * scale)
    tri_w = size // 2
    tri_h = int(size * 0.6)
    # Triangle points (play icon)
    p1 = (cx - tri_w // 3, cy - tri_h // 2)
    p2 = (cx - tri_w // 3, cy + tri_h // 2)
    p3 = (cx + tri_w, cy)
    draw.polygon([p1, p2, p3], fill=FG)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    base = make_linear_gradient(SIZE, SIZE, BG_TOP, BG_BOTTOM).convert("RGBA")
    draw = ImageDraw.Draw(base)

    # Outer rounded rectangle
    margin = SIZE // 14
    rect = [margin, margin, SIZE - margin, SIZE - margin]
    draw.rounded_rectangle(rect, radius=SIZE // 10, outline=ACCENT, width=6)

    # Inner subtle glow
    glow_margin = margin + 10
    glow_rect = [glow_margin, glow_margin, SIZE - glow_margin, SIZE - glow_margin]
    draw.rounded_rectangle(glow_rect, radius=SIZE // 12, outline=(255, 255, 255, 50), width=4)

    # Play symbol
    draw_play_symbol(draw, center=(SIZE // 2, int(SIZE * 0.46)), scale=0.42)

    # Text 'VP'
    try:
        font_path = FONTS_DIR / "Montserrat-VariableFont_wght.ttf"
        font = ImageFont.truetype(str(font_path), SIZE // 6)
    except Exception:
        font = ImageFont.load_default()

    text = "VP"
    tw, th = draw.textlength(text, font=font), SIZE // 6
    tx = (SIZE - tw) // 2
    ty = int(SIZE * 0.72)
    draw.text((tx, ty), text, font=font, fill=FG)

    # Save PNG
    base.save(PNG_PATH, format="PNG")

    # Save multi-size ICO for Windows
    ico_sizes = [(s, s) for s in (16, 32, 48, 64, 128, 256)]
    base.save(ICO_PATH, format="ICO", sizes=ico_sizes)

    print(f"Icon written:\n - {PNG_PATH}\n - {ICO_PATH}")


if __name__ == "__main__":
    main()
