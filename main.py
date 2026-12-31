import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

from services.animation import create_heart_video

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Укажите BOT_TOKEN в .env")

logging.basicConfig(level=logging.INFO)
bot = Bot(TOKEN)
dp = Dispatcher()

def menu():
    kb = InlineKeyboardBuilder()
    kb.button(text="❤️ Создать сердце", callback_data="create")
    kb.button(text="ℹ️ Как это работает", callback_data="help")
    kb.adjust(1)
    return kb.as_markup()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! ❤️\\n\\nЯ создам анимированное сердце из фраз «Я тебя люблю» "
        "на разных языках. Его можно сохранить и отправить близкому человеку.",
        reply_markup=menu()
    )

@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer("Нажми «Создать сердце» — я сгенерирую MP4-анимацию. "
                         "Рендер может занять несколько секунд.")

@dp.callback_query(F.data == "help")
async def help_cb(call: CallbackQuery):
    await call.message.answer("Нажми «Создать сердце». Я построю композицию из "
                              "многоязычных фраз и отправлю готовое видео.")
    await call.answer()

@dp.callback_query(F.data == "create")
async def create(call: CallbackQuery):
    await call.answer()
    status = await call.message.answer("❤️ Создаю сердце… Это может занять немного времени.")
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"heart_{call.from_user.id}_{call.id}.mp4"
    try:
        await asyncio.to_thread(create_heart_video, str(out_path))
        await status.edit_text("Готово! ❤️")
        await call.message.answer_video(
            FSInputFile(out_path),
            caption="Для тебя — с любовью ❤️",
            supports_streaming=True
        )
    except Exception:
        logging.exception("Animation generation failed")
        await status.edit_text("Не получилось создать видео. Попробуй ещё раз позже.")
    finally:
        try:
            out_path.unlink(missing_ok=True)
        except Exception:
            pass

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
