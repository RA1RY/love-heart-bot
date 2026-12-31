from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os, shutil, subprocess, tempfile
from pathlib import Path

W, H = 720, 720
FPS, DURATION = 20, 7

PHRASES = [
    "Я тебя люблю", "I love you", "Je t'aime",
    "Te amo", "Ti amo", "Ich liebe dich",
    "愛してる", "사랑해", "Seni seviyorum",
    "Te quiero", "Eu te amo", "Mon amour",
    "Kocham cię", "Szeretlek", "أحبك",
    "Love forever", "Miłość", "Люблю тебя"
]

COLORS = [
    (255, 70, 120), (255, 140, 180),
    (255, 210, 230), (255, 100, 150)
]

def create_heart_video(output_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg не найден")

    fontfile = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font = ImageFont.truetype(fontfile, 11)
    center_font = ImageFont.truetype(fontfile, 34)

    locations = []

    for row in range(-10, 11):
        for col in range(-13, 14):
            x = col * 0.095
            y = row * 0.105

            heart = (x*x + y*y - 1)**3 - x*x*y*y*y

            if heart <= 0:
                px = int(W/2 + x*235)
                py = int(H/2 - y*205)
                locations.append((px, py, len(locations)))

    locations.sort(
        key=lambda p: math.sin(p[2]*12.9898)*43758.5453 % 1
    )

    with tempfile.TemporaryDirectory() as tmp:
        frames = Path(tmp)

        for frame in range(FPS * DURATION):
            progress = frame / (FPS * DURATION - 1)

            im = Image.new("RGB", (W, H), (7, 5, 12))
            draw = ImageDraw.Draw(im)

            halo = Image.new("RGBA", (W, H), (0,0,0,0))
            hd = ImageDraw.Draw(halo)
            hd.ellipse((150, 150, 570, 570),
                       fill=(140, 10, 55, 35))
            halo = halo.filter(ImageFilter.GaussianBlur(65))
            im = Image.alpha_composite(
                im.convert("RGBA"), halo
            ).convert("RGB")
            draw = ImageDraw.Draw(im)

            visible = int(len(locations) * min(1, progress * 1.6))

            for j, (x, y, idx) in enumerate(locations[:visible]):
                phrase = PHRASES[j % len(PHRASES)]
                color = COLORS[j % len(COLORS)]

                draw.text(
                    (x, y),
                    phrase,
                    font=font,
                    fill=color,
                    anchor="mm"
                )

            if progress > 0.75:
                draw.text(
                    (W/2, H/2),
                    "Я тебя люблю",
                    font=center_font,
                    fill=(255, 235, 245),
                    anchor="mm",
                    stroke_width=2,
                    stroke_fill=(100, 10, 40)
                )

            im.save(frames / f"frame_{frame:04d}.png")

        subprocess.run([
            ffmpeg, "-y", "-loglevel", "error",
            "-framerate", str(FPS),
            "-i", str(frames / "frame_%04d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            output_path
        ], check=True)
