# ============================================================
# TG-бот для приёма заявок. Настройки — только в этом блоке.
# ============================================================
BOT_TOKEN   = "PASTE_TOKEN_FROM_BOTFATHER"   # токен из @BotFather
ADMIN_ID    = 5071307168                              # ваш Telegram ID (узнать: @userinfobot)
BRAND       = "ВАШЕ ИМЯ"                     # имя студии, показывается в сообщениях бота
# ============================================================

import csv
import datetime
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove

LEADS_FILE = os.path.join(os.path.dirname(__file__), "leads.csv")

SERVICES = ["🤖 Telegram-бот", "🖥 Сайт / лендинг", "⚙️ Автоматизация с ИИ", "❓ Не знаю, нужна консультация"]
BUDGETS = ["до 10 000 ₽", "10–25 000 ₽", "25–50 000 ₽", "50 000 ₽+ / обсудим"]

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())


class Form(StatesGroup):
    name = State()
    service = State()
    budget = State()
    details = State()


def kb(options: list[str]) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=o)] for o in options],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def save_lead(username: str, data: dict) -> None:
    is_new = not os.path.exists(LEADS_FILE)
    with open(LEADS_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(["date", "username", "name", "service", "budget", "details"])
        writer.writerow([datetime.datetime.now().isoformat(timespec="seconds"), username,
                         data.get("name", ""), data.get("service", ""), data.get("budget", ""),
                         data.get("details", "").replace("\n", " ")])


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(Form.name)
    await message.answer(
        f"Привет! Я бот студии <b>{BRAND}</b>. 👋\n\n"
        "Помогаю бизнесу с ботами, сайтами и автоматизацией на ИИ.\n"
        "Заполните короткую заявку — вернусь с оценкой в течение дня.\n\n"
        "<b>Шаг 1 из 4.</b> Как вас зовут?",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Command("id"))
async def send_id(message: Message) -> None:
    with open(os.path.join(os.path.dirname(__file__), "ids.csv"), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([datetime.datetime.now().isoformat(timespec="seconds"),
                                message.from_user.id, message.from_user.username])
    await message.answer(f"Твой Telegram ID: <code>{message.from_user.id}</code>")


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Заявка отменена. Чтобы начать заново — /start", reply_markup=ReplyKeyboardRemove())


@dp.message(Form.name)
async def process_name(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text[:100])
    await state.set_state(Form.service)
    await message.answer("<b>Шаг 2 из 4.</b> Что вам нужно?", reply_markup=kb(SERVICES))


@dp.message(Form.service)
async def process_service(message: Message, state: FSMContext) -> None:
    if message.text not in SERVICES:
        await message.answer("Выберите вариант из списка 🙂")
        return
    await state.update_data(service=message.text)
    await state.set_state(Form.budget)
    await message.answer("<b>Шаг 3 из 4.</b> Какой у вас ориентир по бюджету?", reply_markup=kb(BUDGETS))


@dp.message(Form.budget)
async def process_budget(message: Message, state: FSMContext) -> None:
    if message.text not in BUDGETS:
        await message.answer("Выберите вариант из списка 🙂")
        return
    await state.update_data(budget=message.text)
    await state.set_state(Form.details)
    await message.answer(
        "<b>Шаг 4 из 4.</b> Опишите задачу в 2–3 предложениях:\n"
        "кто вы, какая проблема, что должно получиться в итоге.",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Form.details)
async def process_details(message: Message, state: FSMContext) -> None:
    data = await state.update_data(details=message.text[:2000])
    await state.clear()

    username = f"@{message.from_user.username}" if message.from_user.username else "нет username"
    save_lead(username, data)

    summary = (
        "🔔 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"🔗 Контакт: {username} (id: <code>{message.from_user.id}</code>)\n"
        f"📦 Услуга: {data.get('service')}\n"
        f"💰 Бюджет: {data.get('budget')}\n\n"
        f"📝 {data.get('details')}"
    )
    if ADMIN_ID:
        await bot.send_message(ADMIN_ID, summary)

    await message.answer(
        "Спасибо, заявка принята! ✅\n\n"
        f"Я передал её {BRAND}. Обычно отвечаю в течение дня.\n"
        "Если срочно — напишите напрямую в личку.",
    )


async def main() -> None:
    print(f"Бот запущен. Лиды сохраняются в {LEADS_FILE}")
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
