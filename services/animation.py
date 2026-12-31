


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
END_TIME = 4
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
    "Te iubesc", "Ég elska þig",
    "I love you forever", "Je t'adore",
    "Te quiero mucho", "Люблю тебя",
]

COLORS = [
    (255, 65, 120),
    (255, 115, 165),
    (255, 175, 205),
    (255, 90, 145),
]

LATIN_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
CJK_FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def make_music(path):
    # Оригинальная романтическая мелодия в стиле фортепианной баллады
    rate = 22050
    count = int(rate * TOTAL_TIME)
    samples = [0.0] * count

    def add_note(freq, start, duration, volume, piano=True):
        begin = int(start * rate)
        finish = min(count, int((start + duration) * rate))

        for i in range(begin, finish):
            t = (i - begin) / rate
            attack = min(1.0, t / 0.035)
            decay = math.exp(-t * (2.8 if piano else 0.65))
            envelope = attack * decay

            if piano:
                sound = (
                    math.sin(2 * math.pi * freq * t)
                    + 0.35 * math.sin(2 * math.pi * freq * 2 * t)
                    + 0.12 * math.sin(2 * math.pi * freq * 3 * t)
                )
            else:
                sound = math.sin(2 * math.pi * freq * t)

            samples[i] += volume * envelope * sound

    # Мелодия и гармония: C - G - Am - F
    melody = [
        523.25, 493.88, 440.00, 392.00,
        440.00, 523.25, 587.33, 523.25,
        440.00, 392.00, 349.23, 392.00,
        440.00, 523.25, 493.88, 440.00,
        392.00, 440.00, 523.25, 659.25,
        587.33, 523.25, 440.00, 392.00,
    ]

    chords = [
        [261.63, 329.63, 392.00],
        [196.00, 246.94, 392.00],
        [220.00, 261.63, 329.63],
        [174.61, 220.00, 349.23],
    ]

    beat = 0.65

    for i, freq in enumerate(melody):
        add_note(freq, i * beat, 0.85, 0.19)

    for i in range(int(TOTAL_TIME / 2.6) + 1):
        chord = chords[i % len(chords)]
        start = i * 2.6

        for j, freq in enumerate(chord):
            add_note(freq, start + j * 0.45, 2.8, 0.075)
            add_note(freq / 2, start, 2.8, 0.035, False)

    peak = max(abs(x) for x in samples) or 1
    samples = [x / peak * 0.72 for x in samples]

    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(rate)

        audio.writeframes(b"".join(
            struct.pack("<h", int(x * 32767))
            for x in samples
        ))


def create_heart_video(output_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg не найден")

    latin = ImageFont.truetype(LATIN_FONT, 11)
    cjk = ImageFont.truetype(CJK_FONT, 11)

    # Строгое математическое сердце
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)

    points = []

    for i in range(1200):
        t = 2 * math.pi * i / 1200
        x = 16 * math.sin(t) ** 3
        y = (
            13 * math.cos(t)
            - 5 * math.cos(2 * t)
            - 2 * math.cos(3 * t)
            - math.cos(4 * t)
        )

        points.append((
            W / 2 + x * 14,
            H / 2 - y * 14
        ))

    md.polygon(points, fill=255)

    # Заполняем сердце плотными горизонтальными рядами
    placements = []
    phrase_index = 0
    row_step = 19
    gap = 5

    for y in range(140, 620, row_step):
        inside = [
            x for x in range(80, 641)
            if mask.getpixel((x, y)) == 255
        ]

        if not inside:
            continue

        left = min(inside)
        right = max(inside)
        x = left + 2

        while x < right - 25:
            phrase = PHRASES[phrase_index % len(PHRASES)]

            is_cjk = any(ord(c) > 0x3000 for c in phrase)
            font = cjk if is_cjk else latin

            # Длинные фразы немного уменьшаем
            size = 11
            while size > 8:
                font = ImageFont.truetype(
                    CJK_FONT if is_cjk else LATIN_FONT,
                    size
                )
                bbox = font.getbbox(phrase, anchor="mm")
                width = bbox[2] - bbox[0]
                if width <= 105:
                    break
                size -= 1

            bbox = font.getbbox(phrase, anchor="mm")
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]

            center_x = x + width // 2

            # Проверяем всю область текста, а не только центр
            l = int(center_x + bbox[0])
            r = int(center_x + bbox[2])
            top = int(y + bbox[1])
            bottom = int(y + bbox[3])

            if (
                l >= 0 and r < W
                and top >= 0 and bottom < H
                and mask.crop((l, top, r + 1, bottom + 1)).getextrema()[0] == 255
            ):
                placements.append((
                    center_x, y, phrase, size, is_cjk
                ))
                x = r + gap
                phrase_index += 1
            else:
                x += 2

    total_frames = TOTAL_TIME * FPS

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        audio_path = folder / "music.wav"
        make_music(audio_path)

        for frame in range(total_frames):
            seconds = frame / FPS

            im = Image.new("RGB", (W, H), (8, 4, 15))

            # Сердце постепенно заполняется
            if seconds < BUILD_TIME:
                progress = min(1, seconds / BUILD_TIME)
                visible = int(len(placements) * progress)

                glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                gd = ImageDraw.Draw(glow)
                gd.ellipse(
                    (120, 110, 600, 610),
                    fill=(120, 5, 50, 25)
                )
                glow = glow.filter(ImageFilter.GaussianBlur(65))

                im = Image.alpha_composite(
                    im.convert("RGBA"), glow
                ).convert("RGB")

                draw = ImageDraw.Draw(im)

                for j, item in enumerate(placements[:visible]):
                    x, y, phrase, size, is_cjk = item

                    font = ImageFont.truetype(
                        CJK_FONT if is_cjk else LATIN_FONT,
                        size
                    )

                    draw.text(
                        (x, y),
                        phrase,
                        font=font,
                        fill=COLORS[j % len(COLORS)],
                        anchor="mm"
                    )

                # Чёткая внешняя граница
                draw.line(
                    points + [points[0]],
                    fill=(255, 65, 135),
                    width=4
                )

            else:
                # Финальный экран
                glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                gd = ImageDraw.Draw(glow)
                gd.ellipse(
                    (70, 80, 650, 650),
                    fill=(190, 10, 70, 95)
                )
                glow = glow.filter(ImageFilter.GaussianBlur(90))

                im = Image.alpha_composite(
                    im.convert("RGBA"), glow
                ).convert("RGB")

                draw = ImageDraw.Draw(im)

                title = "Я люблю тебя, лиза"
                final_font = ImageFont.truetype(LATIN_FONT, 39)

                draw.text(
                    (W / 2, 315),
                    title,
                    font=final_font,
                    fill=(255, 230, 240),
                    anchor="mm"
                )

                # Большое сердце под надписью
                heart = []
                for i in range(300):
                    t = 2 * math.pi * i / 300
                    x = 16 * math.sin(t) ** 3
                    y = (
                        13 * math.cos(t)
                        - 5 * math.cos(2 * t)
                        - 2 * math.cos(3 * t)
                        - math.cos(4 * t)
                    )
                    heart.append((
                        W / 2 + x * 3.2,
                        490 - y * 3.2
                    ))

                draw.polygon(
                    heart,
                    fill=(255, 45, 110)
                )

            im.save(folder / f"frame_{frame:04d}.png")

        subprocess.run([
            ffmpeg, "-y", "-loglevel", "error",
            "-framerate", str(FPS),
            "-i", str(folder / "frame_%04d.png"),
            "-i", str(audio_path),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "160k",
            "-shortest",
            "-movflags", "+faststart",
            output_path
        ], check=True)
