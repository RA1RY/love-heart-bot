from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

W, H = 720, 720
FPS = 20
DURATION = 7
PHRASES = [
    "Я тебя люблю", "I love you", "Je t’aime", "Te amo", "Ti amo",
    "Ich liebe dich", "愛してる", "사랑해", "Seni seviyorum",
    "Я люблю тебя", "Te quiero", "Eu te amo", "Ik hou van jou",
    "Люблю тебя", "愛しています", "أحبك", "אני אוהב אותך",
    "Kocham cię", "Szeretlek", "Ik hou van dig", "Mahal kita",
    "Ngiyakuthanda", "Aşkım", "Mon amour", "Miłość", "Love you"
]
COLORS = [(255, 80, 120), (255, 145, 180), (255, 220, 235), (245, 60, 100)]

def font_path():
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf"
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None

def heart_xy(t):
    # Classic parametric heart; normalized to a centered composition.
    x = 16 * math.sin(t) ** 3
    y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
    return x, y

def points_inside_heart():
    pts = []
    # Rows of points inside a heart-shaped silhouette.
    for row in range(-13, 14):
        for col in range(-16, 17):
            x, y = col / 16, row / 13
            # Implicit heart curve; slightly generous fill area.
            q = (x*x + y*y - 1)**3 - x*x*y*y*y
            if q <= 0.035:
                pts.append((x, y))
    return pts

def create_heart_video(output_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg не найден. Установите FFmpeg и добавьте его в PATH.")
    fontfile = font_path()
    if not fontfile:
        raise RuntimeError("Не найден шрифт. Установите DejaVu Sans или Arial.")

    font = ImageFont.truetype(fontfile, 18)
    center_font = ImageFont.truetype(fontfile, 35)
    pts = points_inside_heart()
    # Deterministic shuffle-like order: outside-to-inside reveal with variation.
    pts.sort(key=lambda p: (abs(p[0]) + abs(p[1])) + 0.25 * math.sin(p[0]*15))
    locations = []
    for i, (x, y) in enumerate(pts):
        px = int(W/2 + x*W*0.022)
        py = int(H/2 - y*H*0.022)
        locations.append((px, py, i))

    with tempfile.TemporaryDirectory() as tmp:
        frames = Path(tmp)
        total = FPS * DURATION
        for frame_no in range(total):
            progress = frame_no / max(1, total-1)
            im = Image.new("RGB", (W, H), (7, 5, 12))
            draw = ImageDraw.Draw(im)
            # Subtle ambient halo.
            halo = Image.new("RGBA", (W, H), (0,0,0,0))
            hd = ImageDraw.Draw(halo)
            pulse = 1 + 0.025 * math.sin(progress * math.pi * 4)
            hd.ellipse((W/2-210*pulse, H/2-210*pulse, W/2+210*pulse, H/2+210*pulse),
                       fill=(130, 10, 50, 25))
            halo = halo.filter(ImageFilter.GaussianBlur(65))
            im = Image.alpha_composite(im.convert("RGBA"), halo).convert("RGB")
            draw = ImageDraw.Draw(im)

            visible = int(len(locations) * min(1, progress * 1.65))
            for j, (x, y, idx) in enumerate(locations[:visible]):
                phrase = PHRASES[idx % len(PHRASES)]
                color = COLORS[(idx + j) % len(COLORS)]
                # Tiny size variety for organic typography.
                f = font if idx % 5 else ImageFont.truetype(fontfile, 20)
                draw.text((x, y), phrase, font=f, fill=color, anchor="mm")

            if progress > 0.72:
                alpha = min(1, (progress - 0.72) / 0.18)
                text = "Я тебя люблю"
                bbox = draw.textbbox((0,0), text, font=center_font)
                tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
                # Soft dark pill keeps the center message legible.
                draw.rounded_rectangle((W/2-tw/2-18, H/2-th/2-14, W/2+tw/2+18, H/2+th/2+14),
                                       radius=18, fill=(15, 5, 12))
                draw.text((W/2, H/2), text, font=center_font,
                          fill=(255, 235, 245), anchor="mm")
            im.save(frames / f"frame_{frame_no:04d}.png")

        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-framerate", str(FPS), "-i", str(frames / "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", output_path
        ]
        subprocess.run(cmd, check=True)
