

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import shutil
import subprocess
import tempfile
import wave
import struct
from pathlib import Path

W, H = 720, 720
FPS = 20
BUILD_TIME = 14
END_TIME = 3
TOTAL_TIME = BUILD_TIME + END_TIME

PHRASES = [
    "Я тебя люблю", "I love you", "Je t'aime",
    "Te amo", "Ti amo", "Ich liebe dich",
    "Te quiero", "Eu te amo", "Mon amour",
    "Kocham cię", "Szeretlek", "Miluji tě",
    "Ik hou van jou", "Jag älskar dig",
    "Jeg elsker dig", "Amo-te", "Volim te",
    "Обичам те", "Те сакам", "Я кохаю тебе",
    "愛してる", "大好きだよ", "사랑해",
    "我爱你", "我喜歡你", "Seni seviyorum",
    "Mahal kita", "Nakupenda", "T'estimo",
    "Te iubesc", "Ég elska þig"
]

COLORS = [
    (255, 75, 125),
    (255, 130, 175),
    (255, 190, 215),
    (255, 100, 150)
]

LATIN_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
CJK_FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def make_music(path):
    rate = 44100
    duration = TOTAL_TIME
    notes = [
        261.63, 329.63, 392.00, 329.63,
        293.66, 349.23, 440.00, 349.23,
        261.63, 329.63, 392.00, 523.25,
        440.00, 392.00, 329.63, 261.63
    ]

    samples = [0.0] * int(rate * duration)
    note_length = 0.9

    for index, freq in enumerate(notes * 2):
        start = int(index * note_length * rate)
        end = min(len(samples), start + int(note_length * rate))

        for i in range(start, end):
            t = (i - start) / rate
            envelope = min(1, t * 5) * min(
                1, (note_length - t) * 2
            )
            tone = (
                math.sin(2 * math.pi * freq * t)
                + 0.25 * math.sin(4 * math.pi * freq * t)
            )
            samples[i] += 0.12 * tone * max(0, envelope)

    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(rate)

        audio.writeframes(b"".join(
            struct.pack(
                "<h",
                int(max(-1, min(1, sample)) * 32767)
            )
            for sample in samples
        ))


def create_heart_video(output_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg не найден")

    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)

    points = []
    for i in range(1000):
        t = 2 * math.pi * i / 1000
        x = 16 * math.sin(t) ** 3
        y = (
            13 * math.cos(t)
            - 5 * math.cos(2 * t)
            - 2 * math.cos(3 * t)
            - math.cos(4 * t)
        )
        points.append((W / 2 + x * 14, H / 2 - y * 14))

    md.polygon(points, fill=255)

    locations = []
    step_x = 95
    step_y = 25

    for y in range(145, 615, step_y):
        row = (y - 145) // step_y
        offset = 0 if row % 2 == 0 else step_x // 2

        for x in range(110 + offset, 620, step_x):
            phrase = PHRASES[len(locations) % len(PHRASES)]
            font_path = (
                CJK_FONT if any(ord(c) > 0x3000 for c in phrase)
                else LATIN_FONT
            )
            font = ImageFont.truetype(font_path, 10)
            box = font.getbbox(phrase)
            text_w = box[2] - box[0]

            while text_w > 88 and font.size > 7:
                font = ImageFont.truetype(
                    font_path, font.size - 1
                )
                box = font.getbbox(phrase)
                text_w = box[2] - box[0]

            left = int(x - text_w / 2 - 3)
            right = int(x + text_w / 2 + 3)
            top = y - 10
            bottom = y + 10

            corners = [
                (left, top), (right, top),
                (left, bottom), (right, bottom)
            ]

            if all(
                0 <= px < W and 0 <= py < H
                and mask.getpixel((px, py)) > 0
                for px, py in corners
            ):
                locations.append((x, y))

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        audio_path = folder / "music.wav"
        make_music(audio_path)

        total_frames = TOTAL_TIME * FPS

        for frame in range(total_frames):
            seconds = frame / FPS
            im = Image.new("RGB", (W, H), (8, 5, 14))
            draw = ImageDraw.Draw(im)

            if seconds < BUILD_TIME:
                progress = min(1, seconds / BUILD_TIME)
                visible = int(len(locations) * progress)

                for j, (x, y) in enumerate(locations[:visible]):
                    phrase = PHRASES[j % len(PHRASES)]
                    font_path = (
                        CJK_FONT if any(ord(c) > 0x3000 for c in phrase)
                        else LATIN_FONT
                    )
                    font = ImageFont.truetype(font_path, 10)
                    box = font.getbbox(phrase)
                    text_w = box[2] - box[0]

                    while text_w > 88 and font.size > 7:
                        font = ImageFont.truetype(
                            font_path, font.size - 1
                        )
                        box = font.getbbox(phrase)
                        text_w = box[2] - box[0]

                    draw.text(
                        (x, y),
                        phrase,
                        font=font,
                        fill=COLORS[j % len(COLORS)],
                        anchor="mm"
                    )

                if progress >= 1:
                    draw.line(
                        points + [points[0]],
                        fill=(255, 100, 160),
                        width=3
                    )

            else:
                # Финальный экран
                glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                gd = ImageDraw.Draw(glow)
                gd.ellipse(
                    (100, 120, 620, 620),
                    fill=(180, 15, 75, 90)
                )
                glow = glow.filter(ImageFilter.GaussianBlur(85))
                im = Image.alpha_composite(
                    im.convert("RGBA"), glow
                ).convert("RGB")
                draw = ImageDraw.Draw(im)

                final_font = ImageFont.truetype(LATIN_FONT, 43)
                draw.text(
                    (W / 2, 330),
                    "Я люблю тебя, лиза",
                    font=final_font,
                    fill=(255, 225, 240),
                    anchor="mm"
                )

                # Рисуем большое красное сердце
                heart = []
                for i in range(200):
                    t = 2 * math.pi * i / 200
                    x = 16 * math.sin(t) ** 3
                    y = (
                        13 * math.cos(t)
                        - 5 * math.cos(2 * t)
                        - 2 * math.cos(3 * t)
                        - math.cos(4 * t)
                    )
                    heart.append((W / 2 + x * 3, 475 - y * 3))

                draw.polygon(heart, fill=(255, 45, 105))

            im.save(folder / f"frame_{frame:04d}.png")

        subprocess.run([
            ffmpeg, "-y", "-loglevel", "error",
            "-framerate", str(FPS),
            "-i", str(folder / "frame_%04d.png"),
            "-i", str(audio_path),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            "-movflags", "+faststart",
            output_path
        ], check=True)
