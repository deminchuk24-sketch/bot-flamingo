import asyncio
import logging
import json
from pathlib import Path

from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage

logging.basicConfig(level=logging.INFO)

API_TOKEN = "8071105344:AAG6vs8G63DRWkI0UllgObIEujRJrd4qdhc"
ADMINS = [7684181394, 1324811979, 7709100396]  # ID админов
OPERATOR_USERNAME = "@flamingooperator"

bot = Bot(API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ====== FSM States ======
class Order(StatesGroup):
    city = State()
    district = State()
    menu = State()
    category = State()
    quantity = State()
    waiting_pdf = State()
    set_payment = State()

# ====== Города и районы ======
CITIES = {
    "Москва": ["Северный", "Восточный", "Южный", "Западный", "Северо-Восточный"],
    "Санкт-Петербург": ["Петроградский", "Кировский", "Красногвардейский", "Выборгский", "Приморский"],
    "Ставрополь": ["Ленинский", "Кировский", "Октябрьский", "Привокзальный", "Железнодорожный"],
    "Киров": ["Ленинский", "Первомайский", "Кировский", "Октябрьский", "Заводской"],
    "Казань": ["Вахитовский", "Приволжский", "Советский", "Московский", "Кировский"],
    "Саратов": ["Волжский", "Фрунзенский", "Кировский", "Ленинский", "Октябрьский"],
    "Пермь": ["Дзержинский", "Индустриальный", "Кировский", "Ленинский", "Мотовилихинский"],
    "Барнаул": ["Октябрьский", "Ленинский", "Железнодорожный", "Кировский", "Советский"],
    "Краснодар": ["Центральный", "Прикубанский", "Фестивальный", "Карасунский", "Западный"],
    "Рязань": ["Северный", "Южный", "Центральный", "Октябрьский", "Лесопарковый"],
    "Самара": ["Кировский", "Самарский", "Ленинский", "Советский", "Железнодорожный"],
    "Севастополь": ["Гагаринский", "Нахимовский", "Горпищенко", "Балаклавский", "Инкерманский"]
}

PRICES = {
    "Экстази Mushrooms": {1: 2350, 2: 4450, 3: 6200},
    "Экстази Hearts": {1: 2300, 2: 4400, 3: 6150},
    "Экстази Red-Bull": {1: 2450, 2: 4550, 3: 6250},
    "Гаш Amnesia": {1: 3150, 2: 5850, 3: 7300},
    "Меф Кристалл": {1: 4200, 2: 8250, 3: 12450},
    "СК Соль Альфа PVP": {1: 4800, 2: 8500, 3: 12350},
}

# ====== JSON файлы ======
PAYMENT_FILE = Path("payment.json")
PDFS_FILE = Path("pdfs.json")

# загрузка реквизитов
if PAYMENT_FILE.exists():
    with open(PAYMENT_FILE, "r", encoding="utf-8") as f:
        payment_text = json.load(f).get("payment", "")
else:
    payment_text = "Реквизиты для оплаты:\n2200 7010 2518 4448 Т-Банк\n\n❗️ После оплаты отправьте PDF-квитанцию"

# ====== Клавиатуры ======
def get_city_menu():
    keyboard = []
    row = []
    for i, city in enumerate(CITIES.keys(), start=1):
        row.append(KeyboardButton(text=city))
        if i % 2 == 0:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append([KeyboardButton(text="Назад")])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_district_menu(city):
    keyboard = []
    row = []
    for i, district in enumerate(CITIES[city], start=1):
        row.append(KeyboardButton(text=district))
        if i % 2 == 0:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append([KeyboardButton(text="Назад")])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_main_menu(user_id):
    buttons = [[KeyboardButton(text="Товар"), KeyboardButton(text="Оператор")]]
    if user_id in ADMINS:
        buttons.append([KeyboardButton(text="Изменить реквизиты"), KeyboardButton(text="Список PDF")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

categories_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Экстази Mushrooms"), KeyboardButton(text="Экстази Hearts")],
        [KeyboardButton(text="Экстази Red-Bull"), KeyboardButton(text="Гаш Amnesia")],
        [KeyboardButton(text="Меф Кристалл"), KeyboardButton(text="СК Соль Альфа PVP")],
        [KeyboardButton(text="Назад")]
    ],
    resize_keyboard=True
)

quantity_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="1"), KeyboardButton(text="2"), KeyboardButton(text="3")],
        [KeyboardButton(text="Назад")]
    ],
    resize_keyboard=True
)

back_menu = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="Назад")]],
    resize_keyboard=True
)

# ====== /start ======
@dp.message(CommandStart())
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    await state.update_data(payment_text=payment_text)
    await message.answer("Выберите город:", reply_markup=get_city_menu())
    await state.set_state(Order.city)

# ====== Выбор города ======
@dp.message(Order.city)
async def city_selected(message: types.Message, state: FSMContext):
    if message.text == "Назад":
        await message.answer("Вы в меню:", reply_markup=get_main_menu(message.from_user.id))
        await state.set_state(Order.menu)
        return
    if message.text not in CITIES:
        await message.answer("Выберите город кнопкой.")
        return
    await state.update_data(city=message.text)
    await message.answer("Выберите район:", reply_markup=get_district_menu(message.text))
    await state.set_state(Order.district)

# ====== Выбор района ======
@dp.message(Order.district)
async def district_selected(message: types.Message, state: FSMContext):
    if message.text == "Назад":
        await message.answer("Выберите город:", reply_markup=get_city_menu())
        await state.set_state(Order.city)
        return
    data = await state.get_data()
    city = data["city"]
    if message.text not in CITIES[city]:
        await message.answer("Выберите район кнопкой.")
        return
    await state.update_data(district=message.text)
    await message.answer("Выберите действие:", reply_markup=get_main_menu(message.from_user.id))
    await state.set_state(Order.menu)

# ====== Оператор ======
@dp.message(Order.menu, lambda m: m.text == "Оператор")
async def operator(message: types.Message):
    await message.answer(f"Связь с оператором: {OPERATOR_USERNAME}")

# ====== Изменить реквизиты ======
@dp.message(Order.menu, lambda m: m.text == "Изменить реквизиты")
async def change_payment(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMINS:
        await message.answer("❌ У вас нет прав для изменения реквизитов.")
        return
    await message.answer("Введите новые реквизиты:", reply_markup=back_menu)
    await state.set_state(Order.set_payment)

@dp.message(Order.set_payment)
async def set_payment_state(message: types.Message, state: FSMContext):
    global payment_text
    if message.text == "Назад":
        await message.answer("Вы вернулись в меню:", reply_markup=get_main_menu(message.from_user.id))
        await state.set_state(Order.menu)
        return
    payment_text = message.text
    with open(PAYMENT_FILE, "w", encoding="utf-8") as f:
        json.dump({"payment": payment_text}, f, ensure_ascii=False)
    await message.answer(f"✅ Реквизиты обновлены:\n{payment_text}", reply_markup=get_main_menu(message.from_user.id))
    await state.set_state(Order.menu)

# ====== Список PDF ======
@dp.message(Order.menu, lambda m: m.text == "Список PDF")
async def list_pdfs(message: types.Message):
    if message.from_user.id not in ADMINS:
        await message.answer("❌ Нет доступа")
        return
    if not PDFS_FILE.exists():
        await message.answer("Список PDF пуст.")
        return
    with open(PDFS_FILE, "r", encoding="utf-8") as f:
        pdfs = json.load(f)
    if not pdfs:
        await message.answer("Список PDF пуст.")
        return
    text = "Присланные PDF:\n"
    for item in pdfs[-20:]:  # последние 20
        text += f"- {item}\n"
    await message.answer(text)

# ====== Товар ======
@dp.message(Order.menu, lambda m: m.text == "Товар")
async def choose_category(message: types.Message, state: FSMContext):
    await message.answer("Выберите категорию товара:", reply_markup=categories_menu)
    await state.set_state(Order.category)

# ====== Выбор категории ======
@dp.message(Order.category)
async def category_selected(message: types.Message, state: FSMContext):
    if message.text == "Назад":
        await message.answer("Выберите действие:", reply_markup=get_main_menu(message.from_user.id))
        await state.set_state(Order.menu)
        return
    if message.text not in PRICES:
        await message.answer("Выберите категорию кнопкой.")
        return
    await state.update_data(category=message.text)
    p = PRICES[message.text]
    await message.answer(
        f"Цены для {message.text}:\n1 шт — {p[1]} руб.\n2 шт — {p[2]} руб.\n3 шт — {p[3]} руб.\n\nВведите количество (1–3):",
        reply_markup=quantity_menu
    )
    await state.set_state(Order.quantity)

# ====== Количество ======
@dp.message(Order.quantity)
async def quantity_selected(message: types.Message, state: FSMContext):
    if message.text == "Назад":
        await message.answer("Выберите категорию:", reply_markup=categories_menu)
        await state.set_state(Order.category)
        return
    if message.text not in ["1", "2", "3"]:
        await message.answer("Введите 1, 2 или 3.")
        return
    data = await state.get_data()
    category = data["category"]
    qty = int(message.text)
    total = PRICES[category][qty]
    payment_now = data.get("payment_text", payment_text)
    await message.answer(
        f"Вы выбрали:\n{category}\nКоличество: {qty}\nСумма: {total} руб.\n\n{payment_now}",
        reply_markup=back_menu
    )
    await state.set_state(Order.waiting_pdf)

# ====== Ожидание PDF ======
@dp.message(Order.waiting_pdf)
async def wait_pdf(message: types.Message, state: FSMContext):
    if message.text == "Назад":
        await message.answer("Введите количество (1–3):", reply_markup=quantity_menu)
        await state.set_state(Order.quantity)
        return
    if not message.document or message.document.mime_type != "application/pdf":
        await message.answer("❗️ Отправьте PDF-файл.")
        return
    # пересылаем сразу всем администраторам
    for admin_id in ADMINS:
        await bot.send_document(
            chat_id=admin_id,
            document=message.document.file_id,
            caption=f"Новая оплата от @{message.from_user.username or message.from_user.full_name}"
        )
    # сохраняем PDF в JSON
    pdfs = []
    if PDFS_FILE.exists():
        with open(PDFS_FILE, "r", encoding="utf-8") as f:
            pdfs = json.load(f)
    pdfs.append(f"{message.from_user.full_name} ({message.from_user.id})")
    with open(PDFS_FILE, "w", encoding="utf-8") as f:
        json.dump(pdfs, f, ensure_ascii=False)
    await message.answer(
        "✅ PDF отправлен админам.\nЕсли оплата прошла — место будет выдано в течение часа.",
        reply_markup=get_main_menu(message.from_user.id)
    )
    await state.set_state(Order.menu)

# ====== Запуск ======
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
