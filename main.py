import os
from dotenv import load_dotenv
import asyncio
from aiogram import Bot, Dispatcher
# ... твои остальные импорты (types, F, и т.д.) ...

# ЭТА СТРОКА ЗАГРУЖАЕТ ДАННЫЕ ИЗ .env
load_dotenv()

# ЭТА СТРОКА БЕРЕТ ТОКЕН ИЗ ФАЙЛА
TOKEN = os.getenv("BOT_TOKEN")

# ПРОВЕРКА (необязательно, но полезно):
if not TOKEN:
    print("ОШИБКА: Токен не найден! Проверь файл .env")
import requests
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.enums import ParseMode

# --- НАСТРОЙКИ ---
bot = Bot(token=TOKEN)
dp = Dispatcher()

logging.basicConfig(level=logging.INFO)


class ConvStates(StatesGroup):
    waiting_amount = State()


def get_rates():
    urls = [
        "https://open.er-api.com/v6/latest/USD",
        "https://api.exchangerate-api.com/v4/latest/USD",
        "https://api.coinbase.com/v2/exchange-rates?currency=USD"
    ]
    for url in urls:
        try:
            res = requests.get(url, timeout=5)
            if res.status_code == 200:
                data = res.json()
                return data['data']['rates'] if "coinbase" in url else data['rates']
        except:
            continue
    return None


def main_kb():
    builder = InlineKeyboardBuilder()
    # 👇 ДОБАВИЛ СИНИЙ ЦВЕТ (primary) НА ВСЕ ВАЛЮТЫ 👇
    builder.row(
        types.InlineKeyboardButton(text="🇺🇸 USD ➔ 🇰🇬 KGS", callback_data="set_usd_kgs", style="primary"),
        types.InlineKeyboardButton(text="🇰🇬 KGS ➔ 🇺🇸 USD", callback_data="set_kgs_usd", style="primary")
    )
    builder.row(
        types.InlineKeyboardButton(text="🇪🇺 EUR ➔ 🇰🇬 KGS", callback_data="set_eur_kgs", style="primary"),
        types.InlineKeyboardButton(text="🇨🇳 CNY ➔ 🇰🇬 KGS", callback_data="set_cny_kgs", style="primary")
    )
    builder.row(
        types.InlineKeyboardButton(text="🇷🇺 RUB ➔ 🇰🇬 KGS", callback_data="set_rub_kgs", style="primary")
    )
    # ЗЕЛЕНАЯ И КРАСНАЯ КНОПКИ
    builder.row(types.InlineKeyboardButton(text="🔄 Обновить данные биржи", callback_data="main_home", style="success"))
    builder.row(types.InlineKeyboardButton(text="🏠 В главное меню", callback_data="main_home", style="danger"))
    return builder.as_markup()


def back_kb(pair: str):
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🔄 Обновить текущий курс", callback_data=f"set_{pair}", style="success"))
    builder.row(types.InlineKeyboardButton(text="🏠 Отмена (В меню)", callback_data="main_home", style="danger"))
    return builder.as_markup()


@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    welcome_text = (
        "🏦 <b>G L O B A L   E X C H A N G E</b>\n"
        "══════════════════════\n"
        "⚡️ <i>Быстрая и точная конвертация по актуальному курсу.</i>\n\n"
        "📍 <b>Регион:</b> Кыргызстан\n"
        f"🕒 <b>Дата:</b> {datetime.now().strftime('%d.%m.%Y')}\n"
        "══════════════════════\n"
        "👇 <b>Выберите направление обмена:</b>"
    )
    await message.answer(welcome_text, reply_markup=main_kb(), parse_mode=ParseMode.HTML)


@dp.callback_query(F.data == "main_home")
async def handle_main_nav(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    welcome_text = (
        "🏦 <b>G L O B A L   E X C H A N G E</b>\n"
        "══════════════════════\n"
        "⚡️ <i>Быстрая и точная конвертация по актуальному курсу.</i>\n\n"
        "📍 <b>Регион:</b> Кыргызстан\n"
        f"🕒 <b>Дата:</b> {datetime.now().strftime('%d.%m.%Y')}\n"
        "══════════════════════\n"
        "👇 <b>Выберите направление обмена:</b>"
    )
    await callback.message.edit_text(welcome_text, reply_markup=main_kb(), parse_mode=ParseMode.HTML)
    await callback.answer()


@dp.callback_query(F.data.startswith("set_"))
async def start_conv(callback: types.CallbackQuery, state: FSMContext):
    pair = callback.data.replace("set_", "")
    rates = get_rates()

    if not rates:
        await callback.answer("⚠️ Ошибка связи с сервером!", show_alert=True)
        return

    # Курсы
    u_kgs = float(rates.get('KGS', 89.5))
    e_usd = float(rates.get('EUR', 0.92))
    c_usd = float(rates.get('CNY', 7.23))
    r_usd = float(rates.get('RUB', 92.0))

    rate_val = 0
    if pair == "usd_kgs":
        rate_val = u_kgs
    elif pair == "kgs_usd":
        rate_val = 1 / u_kgs
    elif pair == "eur_kgs":
        rate_val = u_kgs / e_usd
    elif pair == "cny_kgs":
        rate_val = u_kgs / c_usd
    elif pair == "rub_kgs":
        rate_val = u_kgs / r_usd

    await state.update_data(rate=rate_val, pair=pair)
    await state.set_state(ConvStates.waiting_amount)

    base_cur = pair.split('_')[0].upper()
    labels = {"USD": "USD ($)", "EUR": "EUR (€)", "CNY": "CNY (¥)", "RUB": "RUB (₽)", "KGS": "KGS (с)"}
    base_str = labels.get(base_cur, base_cur)
    target_str = "доллары" if pair == "kgs_usd" else "сомы"

    if pair == "kgs_usd":
        rate_str = f"1 KGS = {rate_val:.4f} USD"
    else:
        rate_str = f"1 {base_cur} = {rate_val:.2f} KGS"

    prompt_text = (
        "💱 <b>ВВОД ДАННЫХ</b>\n"
        "══════════════════════\n"
        "📊 <b>Фиксированный курс:</b>\n"
        f"<blockquote><code>{rate_str}</code></blockquote>\n"
        f"📥 Укажите сумму в <b>{base_str}</b>:\n\n"
        "<i>✍️ Напишите число прямо в чат...</i>"
    )

    from aiogram.exceptions import TelegramBadRequest  # Проверь, чтобы этот импорт был в самом верху

    # ... твой код ...

    try:
        await callback.message.edit_text(
            prompt_text,
            reply_markup=back_kb(pair),
            parse_mode=ParseMode.HTML
        )
    except TelegramBadRequest as e:
        if "message is not modified" in e.message:
            # Если данные те же самые, просто уведомляем пользователя
            await callback.answer("Данные актуальны (обновлений нет)")
        else:
            # Если произошла другая ошибка — сообщаем о ней
            raise e
    else:
        # Если всё прошло успешно и текст обновился
        await callback.answer()


@dp.message(ConvStates.waiting_amount)
async def process_calc(message: types.Message, state: FSMContext):
    if not message.text:
        return

    text = message.text.replace(',', '.')
    try:
        amount = float(text)
    except ValueError:
        await message.answer("⚠️ <b>Ошибка!</b> Отправьте только цифры (например: 500)", parse_mode=ParseMode.HTML)
        return

    data = await state.get_data()
    rate = data.get('rate')
    pair = data.get('pair')

    if not rate or not pair:
        await message.answer("❌ Сессия сброшена. Нажмите /start")
        await state.clear()
        return

    res = amount * rate
    target = "USD" if pair == "kgs_usd" else "KGS"
    base_cur = pair.split('_')[0].upper()

    if pair == "kgs_usd":
        rate_str = f"1 KGS = {rate:.4f} USD"
    else:
        rate_str = f"1 {base_cur} = {rate:.2f} KGS"

    result_text = (
        "✅ <b>РАСЧЕТ ВЫПОЛНЕН</b>\n"
        "══════════════════════\n"
        f"📉 <i>Курс обмена: {rate_str}</i>\n\n"
        "💵 <b>Ваша сумма:</b>\n"
        f"<blockquote>{amount:,.2f} {base_cur}</blockquote>\n"
        "🔥 <b>ИТОГО К ПОЛУЧЕНИЮ:</b>\n"
        f"<pre> {res:,.2f} {target} </pre>\n"
        "══════════════════════\n"
        "👇 <i>Новый расчет:</i>"
    )

    await message.answer(result_text, reply_markup=main_kb(), parse_mode=ParseMode.HTML)
    await state.clear()


async def main():
    print("🚀 TERMINAL ONLINE. Все кнопки стали цветными!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())