
from PIL import Image, ImageDraw, ImageFont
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
    "Te quiero", "Eu te amo", "Mon amour",
    "Kocham cię", "Szeretlek", "Miluji tě",
    "Ik hou van jou", "Jag älskar dig",
    "Jeg elsker dig", "Amo-te", "Volim te",
    "Обичам те", "Те сакам", "Я кохаю тебе",
    "愛してる", "大好きだよ", "사랑해",
    "사랑합니다", "我爱你", "我喜歡你",
    "Seni seviyorum", "Mahal kita",
    "Nakupenda", "Aloha wau ia ʻoe",
    "Main tumse pyar karta hoon",
    "T'estimo", "Te iubesc", "Ég elska þig",
]

COLORS = [
    (255, 75, 125),
    (255, 130, 175),
    (255, 190, 215),
    (255, 100, 150),
]

LATIN_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
CJK_FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def create_heart_video(output_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg не найден")

    # Создаём точную маску сердца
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

    # Расставляем надписи с промежутками
    locations = []
    step_x = 95
    step_y = 25

    for y in range(145, 615, step_y):
        row = (y - 145) // step_y
        offset = 0 if row % 2 == 0 else step_x // 2

        for x in range(110 + offset, 620, step_x):
            phrase_index = len(locations) % len(PHRASES)
            phrase = PHRASES[phrase_index]

            has_cjk = any(
                ord(c) > 0x3000 for c in phrase
            )
            font_path = CJK_FONT if has_cjk else LATIN_FONT

            font = ImageFont.truetype(font_path, 10)
            box = font.getbbox(phrase)
            text_w = box[2] - box[0]
            text_h = box[3] - box[1]

            # Уменьшаем шрифт, если фраза длинная
            while text_w > 88 and font.size > 7:
                font = ImageFont.truetype(
                    font_path, font.size - 1
                )
                box = font.getbbox(phrase)
                text_w = box[2] - box[0]
                text_h = box[3] - box[1]

            # Проверяем, что вся надпись внутри сердца
            left = int(x - text_w / 2 - 3)
            right = int(x + text_w / 2 + 3)
            top = int(y - text_h / 2 - 3)
            bottom = int(y + text_h / 2 + 3)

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

    total_frames = (BUILD_TIME + HOLD_TIME) * FPS

    with tempfile.TemporaryDirectory() as tmp:
        frames = Path(tmp)

        for frame in range(total_frames):
            progress = min(1, frame / (BUILD_TIME * FPS))
            visible = int(len(locations) * progress)

            im = Image.new("RGB", (W, H), (8, 5, 14))
            draw = ImageDraw.Draw(im)

            for j, (x, y) in enumerate(locations[:visible]):
                phrase = PHRASES[j % len(PHRASES)]

                has_cjk = any(
                    ord(c) > 0x3000 for c in phrase
                )
                font_path = CJK_FONT if has_cjk else LATIN_FONT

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

            # Чёткий контур появляется в конце
            if progress >= 1:
                draw.line(
                    points + [points[0]],
                    fill=(255, 100, 160),
                    width=3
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
