"""16:9 YouTube thumbnail from the dashboard screenshot (Nano Banana alternative)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
shot = Image.open(ROOT / "content/screenshot-dashboard.png").convert("RGB")
W, H = 1920, 1080
canvas = Image.new("RGB", (W, H), (16, 42, 67))
# screenshot across the top 62%, cropped to fill width
shot_w = W
shot_h = int(shot.height * W / shot.width)
shot = shot.resize((shot_w, shot_h))
canvas.paste(shot.crop((0, 0, W, min(shot_h, 670))), (0, 0))

draw = ImageDraw.Draw(canvas)
font_big = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 118)
font_mid = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 64)
draw.rectangle([0, 670, W, H], fill=(14, 124, 74))
draw.text((48, 712), "MEMORY ON vs OFF", font=font_big, fill="white")
draw.text((52, 862), "My agent remembered every objection", font=font_mid, fill=(220, 240, 230))
draw.text((52, 940), "with Hindsight", font=font_mid, fill="white")
out = ROOT / "content/thumbnail.png"
canvas.save(out)
print("THUMBNAIL:", out, canvas.size)
