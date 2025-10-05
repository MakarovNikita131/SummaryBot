import io
import time
import telebot
from telebot.types import Message
from main import *
import logging

token = "8271649089:AAG9xWalXYHZtMbzFjGbqJwepAHiGsUjKtE"
bot = telebot.TeleBot(token, parse_mode="HTML")

short_text = 1500
text_limit = 4000
max_file_size_mb = 10

logging.getLogger('telebot').setLevel(logging.CRITICAL)


def auto_summarize(text):
    text = (text or "").strip()
    return summarize_short(text) if len(text) <= short_text else summarize_map_reduce(text)


def _send(chat_id: int, text: str, *, reply_to=None):
    try:
        return bot.send_message(chat_id, text, reply_to_message_id=reply_to)
    except Exception:
        time.sleep(0.8)
        return bot.send_message(chat_id, text, reply_to_message_id=reply_to)


def _send_doc(chat_id: int, file_obj, *, reply_to=None, filename="Summary.txt"):
    try:
        file_obj.name = filename
        return bot.send_document(chat_id, file_obj, reply_to_message_id=reply_to)
    except Exception:
        time.sleep(0.8)
        file_obj.name = filename
        return bot.send_document(chat_id, file_obj, reply_to_message_id=reply_to)


def _send_result(chat_id: int, text: str, *, reply_to=None):
    text = (text or "").strip()
    if not text:
        _send(chat_id, "Пустой результат", reply_to=reply_to)
        return
    if len(text) <= text_limit:
        _send(chat_id, text, reply_to=reply_to)
    else:
        _send(chat_id, "Результат длинный — отправляю файлом", reply_to=reply_to)
        bio = io.BytesIO(text.encode("utf-8"))
        _send_doc(chat_id, bio, reply_to=reply_to, filename="summary.txt")


def _bytes_to_text(data):
    dec = None
    for enc in ("utf-8-sig", "utf-8", "utf-16", "utf-16-le", "utf-16-be", "cp1251", "iso-8859-1"):
        try:
            dec = data.decode(enc)
            break
        except Exception:
            pass
    if dec is None:
        dec = data.decode("utf-8", errors="ignore")
    dec = dec.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").strip()
    return dec


@bot.message_handler(commands=["start"])
def on_start(m: Message):
    _send(
        m.chat.id,
        "Привет 😀\n\nДанный бот предназначен для анализа и краткого содержания исходного текста"
        "\n\nОтправьте текстовое сообщение или файл в формате txt\n",
        reply_to=m.message_id
    )

@bot.message_handler(commands=["description"])
def on_description(m: Message):
    description_text = (
        "🤖 <b>Описание бота</b>\n\n"
        "Данный бот предназначен для анализа текста и создания краткого содержания\n\n"
        "📝 <b>Основные функции:</b>\n"
        "• Анализ текстовых сообщений\n"
        "• Обработка текстовых файлов (.txt)\n"
        "• Автоматическое создание краткого содержания\n"
        "• Поддержка текстов разной длины\n\n"
        "Разработка - Макаров Никита(БПМИ2512)"
    )
    _send(m.chat.id, description_text, reply_to=m.message_id)


@bot.message_handler(content_types=["text"])
def on_text(m: Message):
    try:
        text = (m.text or "").strip()
        if not text:
            _send(m.chat.id, "Пустой текст", reply_to=m.message_id)
            return

        summary = auto_summarize(text)
        _send_result(m.chat.id, summary, reply_to=m.message_id)

    except Exception as e:
        _send(m.chat.id, f"Ошибка: {e}", reply_to=m.message_id)


@bot.message_handler(content_types=["document"])
def on_doc(m: Message):
    try:
        doc = m.document
        if not doc:
            _send(m.chat.id, "Файл отсутствует", reply_to=m.message_id)
            return

        name = (doc.file_name or "").lower()
        if not name.endswith(".txt"):
            _send(m.chat.id, "Разрешены только фойлы формата txt", reply_to=m.message_id)
            return

        size_mb = (doc.file_size or 0) / (1024 * 1024)
        if size_mb > max_file_size_mb:
            _send(m.chat.id, f"Файл слишком большой (>{max_file_size_mb} МБ)", reply_to=m.message_id)
            return

        file_info = bot.get_file(doc.file_id)
        file_bytes = bot.download_file(file_info.file_path)

        text = _bytes_to_text(file_bytes)

        if not text:
            _send(m.chat.id, "Файл пустой или содержит нечитаемый текст", reply_to=m.message_id)
            return

        summary = auto_summarize(text)

        _send_result(m.chat.id, summary, reply_to=m.message_id)

    except Exception as e:
        _send(m.chat.id, f"Ошибка при обработке файла: {e}", reply_to=m.message_id)


bot.infinity_polling(skip_pending=True, timeout=60, long_polling_timeout=50)
