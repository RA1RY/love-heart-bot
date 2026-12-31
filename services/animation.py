
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

W, H = 720, 720
FPS = 20
BUILD_TIME = 15
HOLD_TIME = 2

PHRASES = [
    "Я тебя люблю", "I love you", "Je t'aime",
    "Te amo", "Ti amo", "Ich liebe dich",
    "愛してる", "사랑해", "Seni seviyorum",
    "Te quiero", "Eu te amo", "Mon amour",
    "Kocham cię", "Szeretlek", "أحبك"
]

COLORS = [
    (255, 75, 125),
    (255, 145, 185),
    (255, 205, 225),
    (255, 105, 155)
]


def create_heart_video(output_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg не найден")

    fontfile = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font = ImageFont.truetype(fontfile, 11)

    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)

    points = []
    for i in range(600):
        t = 2 * math.pi * i / 600
        x = 16 * math.sin(t) ** 3
        y = (
            13 * math.cos(t)
            - 5 * math.cos(2 * t)
            - 2 * math.cos(3 * t)
            - math.cos(4 * t)
        )
        points.append((W / 2 + x * 15, H / 2 - y * 15))

    md.polygon(points, fill=255)

    # Редкая сетка: между фразами остаются промежутки
    locations = []
    row = 0

    for y in range(110, 630, 30):
        offset = 0 if row % 2 == 0 else 55

        for x in range(130 + offset, 610, 110):
            if mask.getpixel((x, y)) > 0:
                locations.append((x, y))
        row += 1

    total_frames = (BUILD_TIME + HOLD_TIME) * FPS

    with tempfile.TemporaryDirectory() as tmp:
        frames = Path(tmp)

        for frame in range(total_frames):
            progress = min(1, frame / (BUILD_TIME * FPS))
            visible = int(len(locations) * progress)

            im = Image.new("RGB", (W, H), (8, 5, 14))

            halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            hd = ImageDraw.Draw(halo)
            hd.ellipse(
                (120, 120, 600, 600),
                fill=(160, 10, 65, 35)
            )
            halo = halo.filter(ImageFilter.GaussianBlur(75))
            im = Image.alpha_composite(
                im.convert("RGBA"), halo
            ).convert("RGB")

            draw = ImageDraw.Draw(im)

            for j, (x, y) in enumerate(locations[:visible]):
                phrase = PHRASES[j % len(PHRASES)]
                color = COLORS[j % len(COLORS)]

                draw.text(
                    (x, y),
                    phrase,
                    font=font,
                    fill=color,
                    anchor="mm"
                )

            # Тонкий контур сердца
            if progress >= 1:
                draw.line(
                    points + [points[0]],
                    fill=(255, 90, 150),
                    width=2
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
