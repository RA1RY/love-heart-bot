# Love Heart Telegram Bot ❤️

Telegram-бот создаёт MP4-анимацию из многоязычных фраз о любви, которые постепенно заполняют форму сердца.

## Требования
- Python 3.12+
- FFmpeg установлен и доступен в PATH
- Токен бота от @BotFather

## Установка

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Установи зависимости:
```bash
pip install -r requirements.txt
```

Скопируй `.env.example` в `.env` и добавь токен:
```env
BOT_TOKEN=токен_от_BotFather
```

## Запуск

```bash
python main.py
```

Открой бота в Telegram и нажми `/start`, затем «Создать сердце».

## Примечания
- Анимация рендерится локально через Pillow и FFmpeg.
- Видеофайлы временно сохраняются в `output/` и удаляются после отправки.
- Для production-развёртывания добавь мониторинг, ограничения частоты запросов и запуск через systemd/Docker.
