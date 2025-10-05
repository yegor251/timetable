import asyncio
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, KeyboardButton, ReplyKeyboardMarkup
import json

# Import the existing data retrieval function
def find_date_in_jsons(date_input, directory="jsons"):
    clean_date_input = date_input.replace(" ", "")

    found_objects = []

    if not os.path.exists(directory):
        return found_objects

    for filename in os.listdir(directory):
        if filename.endswith('.json'):
            file_path = os.path.join(directory, filename)

            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    data = json.load(file)

                subject_name = filename[:-5]

                def find_date(obj, path=""):
                    if isinstance(obj, dict):
                        for key, value in obj.items():
                            current_path = f"{path}.{key}" if path else key

                            if key.lower() == "дата":
                                if isinstance(value, str):
                                    clean_value = value.replace(" ", "")
                                    if clean_value == clean_date_input:
                                        result_obj = obj.copy()
                                        result_obj["предмет"] = subject_name

                                        found_objects.append(result_obj)

                            find_date(value, current_path)

                    elif isinstance(obj, list):
                        for i, item in enumerate(obj):
                            find_date(item, f"{path}[{i}]")

                find_date(data)

            except Exception as e:
                print(f"Ошибка при обработке файла {filename}: {e}")

    return found_objects


class AskDate(StatesGroup):
    waiting_date = State()


def build_main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="Расписание на сегодня"),
                KeyboardButton(text="Расписание на завтра"),
            ],
            [KeyboardButton(text="Расписание на выбранную дату")],
        ],
        resize_keyboard=True,
    )


def normalize_user_date(text: str) -> str:
    """Accepts formats like '29.08', '29:08', with/without spaces. Replaces ':' with '.'"""
    cleaned = (text or "").strip().replace(":", ".").replace(" ", "")
    return cleaned


def date_to_str(date_obj: datetime) -> str:
    # Pad month without leading zero if data files use single-digit months; maintain both options in search
    # We'll first try zero-padded (DD.MM), and if not found, we'll also try non-padded (D.M)
    return date_obj.strftime("%d.%m")


def format_entry(entry: Dict[str, Any]) -> str:
    subject = str(entry.get("предмет", "?"))
    # Build lines of key: value for primitive fields only for readability
    lines: List[str] = []
    lines.append(f"Предмет: {subject}")
    for key, value in entry.items():
        if key == "предмет":
            continue
        if isinstance(value, (dict, list)):
            continue
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


def format_results(results: List[Dict[str, Any]]) -> str:
    if not results:
        return "Ничего не найдено."
    parts = [format_entry(item) for item in results]
    return "\n\n".join(parts)


def chunk_text(text: str, limit: int = 4096) -> List[str]:
    if len(text) <= limit:
        return [text]
    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(start + limit, len(text))
        # try to split on paragraph boundary
        split_pos = text.rfind("\n\n", start, end)
        if split_pos == -1 or split_pos <= start:
            split_pos = text.rfind("\n", start, end)
        if split_pos == -1 or split_pos <= start:
            split_pos = end
        chunks.append(text[start:split_pos])
        start = split_pos
    return [c for c in chunks if c]


async def handle_and_reply(message: Message, date_str: str):
    # Try strict input first
    results = find_date_in_jsons(date_str)
    # If nothing found, try non-padded variant like D.M
    if not results:
        try:
            dt = datetime.strptime(date_str, "%d.%m")
            alt = dt.strftime("%-d.%-m") if os.name != "nt" else f"{dt.day}.{dt.month}"
            results = find_date_in_jsons(alt)
        except Exception:
            pass

    text = format_results(results)
    for chunk in chunk_text(text):
        await message.answer(chunk)


async def on_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Выберите действие:",
        reply_markup=build_main_keyboard(),
    )


async def on_today(message: Message):
    today = datetime.now()
    date_str = date_to_str(today)
    await handle_and_reply(message, date_str)


async def on_tomorrow(message: Message):
    tomorrow = datetime.now() + timedelta(days=1)
    date_str = date_to_str(tomorrow)
    await handle_and_reply(message, date_str)


async def on_choose_date(message: Message, state: FSMContext):
    await state.set_state(AskDate.waiting_date)
    await message.answer("Введите дату в формате 29.08 или 29:08")


async def on_date_input(message: Message, state: FSMContext):
    user_input = normalize_user_date(message.text)
    # Validate quickly
    try:
        datetime.strptime(user_input, "%d.%m")
    except ValueError:
        await message.answer("Неверный формат. Пример: 29.08")
        return

    await state.clear()
    await handle_and_reply(message, user_input)


def get_token() -> str:
    token = "8060107470:AAGD9BQQ6p77Ivho9SlADf2tCXTCGZ9qS04"
    return token


async def main() -> None:
    token = get_token()
    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.register(on_start, CommandStart())
    dp.message.register(on_today, F.text == "Расписание на сегодня")
    dp.message.register(on_tomorrow, F.text == "Расписание на завтра")
    dp.message.register(on_choose_date, F.text == "Расписание на выбранную дату")
    dp.message.register(on_date_input, AskDate.waiting_date)

    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())


