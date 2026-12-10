import asyncio
import html
import logging
import os
import re

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
# .env ichida: ADMINS=123456789,987654321
ADMINS = [int(x) for x in os.getenv("ADMINS", "").replace(" ", "").split(",") if x]

router = Router()


class Form(StatesGroup):
    photo = State()
    fish = State()
    group = State()
    direction = State()
    phone = State()


cancel_hint = "\n\n<i>Bekor qilish uchun /cancel</i>"

# Faqat lotin harflari, raqamlar, bo'sh joy va o'zbekcha tutuq belgilari (o', g')
LATIN_RE = re.compile(r"^[A-Za-z0-9\s'`ʻʼ‘’.,\-]+$")
LATIN_NAME_RE = re.compile(r"^[A-Za-z\s'`ʻʼ‘’.\-]+$")
latin_hint = "Faqat lotin alifbosida yozing (kirill harflari qabul qilinmaydi)."

phone_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)]],
    resize_keyboard=True,
    one_time_keyboard=True,
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Salom malumot yuborish uchun /add buyrug'ini yuboring")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Bekor qilindi. Qaytadan boshlash uchun /add", reply_markup=ReplyKeyboardRemove()
    )


@router.message(Command("add"))
async def cmd_add(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Form.photo)
    await message.answer("1. Rasmingizni yuboring 🖼" + cancel_hint)


# 1. Rasm
@router.message(Form.photo, F.photo)
async def get_photo(message: Message, state: FSMContext):
    await state.update_data(photo=message.photo[-1].file_id)
    await state.set_state(Form.fish)
    await message.answer("2. F.I.SH ni kiriting (Familiya Ism Sharif)" + cancel_hint)


@router.message(Form.photo)
async def wrong_photo(message: Message):
    await message.answer("Iltimos, rasm yuboring (fayl emas, rasm sifatida).")


# 2. FISH
@router.message(Form.fish, F.text)
async def get_fish(message: Message, state: FSMContext):
    fish = message.text.strip()
    if len(fish) < 3 or fish.startswith("/"):
        await message.answer("F.I.SH ni to'g'ri kiriting.")
        return
    if not LATIN_NAME_RE.match(fish):
        await message.answer("F.I.SH ni to'g'ri kiriting. " + latin_hint)
        return
    words = fish.split()
    if not 3 <= len(words) <= 4:
        await message.answer(
            "F.I.SH to'liq bo'lishi kerak: Familiya Ism Sharif (3-4 so'z).\n"
            "Masalan: <i>Abdumo'minov Alisher Akmal o'g'li</i>"
        )
        return
    fish = " ".join(words)
    await state.update_data(fish=fish)
    await state.set_state(Form.group)
    await message.answer("3. Guruhingizni kiriting" + cancel_hint)


# 3. Guruh
@router.message(Form.group, F.text)
async def get_group(message: Message, state: FSMContext):
    group = message.text.strip()
    if not group or group.startswith("/"):
        await message.answer("Guruhni to'g'ri kiriting.")
        return
    if not LATIN_RE.match(group):
        await message.answer("Guruhni to'g'ri kiriting. " + latin_hint)
        return
    await state.update_data(group=group)
    await state.set_state(Form.direction)
    await message.answer("4. Yo'nalishingizni kiriting" + cancel_hint)


# 4. Yo'nalish
@router.message(Form.direction, F.text)
async def get_direction(message: Message, state: FSMContext):
    direction = message.text.strip()
    if len(direction) < 2 or direction.startswith("/"):
        await message.answer("Yo'nalishni to'g'ri kiriting.")
        return
    if not LATIN_RE.match(direction):
        await message.answer("Yo'nalishni to'g'ri kiriting. " + latin_hint)
        return
    await state.update_data(direction=direction)
    await state.set_state(Form.phone)
    await message.answer(
        "5. Telefon raqamingizni yuboring (tugmani bosing yoki yozing, masalan +998901234567)"
        + cancel_hint,
        reply_markup=phone_kb,
    )


# 5. Telefon
PHONE_RE = re.compile(r"^\+?\d{9,15}$")


@router.message(Form.phone, F.contact | F.text)
async def get_phone(message: Message, state: FSMContext, bot: Bot):
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = re.sub(r"[\s\-()]", "", message.text)
        if not PHONE_RE.match(phone):
            await message.answer("Telefon raqam noto'g'ri. Masalan: +998901234567")
            return

    data = await state.update_data(phone=phone)
    await state.clear()

    user = message.from_user
    username = f"@{user.username}" if user.username else "yo'q"
    caption = (
        "📥 <b>Yangi ma'lumot</b>\n\n"
        f"👤 <b>F.I.SH:</b> {html.escape(data['fish'])}\n"
        f"👥 <b>Guruh:</b> {html.escape(data['group'])}\n"
        f"🎓 <b>Yo'nalish:</b> {html.escape(data['direction'])}\n"
        f"📞 <b>Telefon:</b> {html.escape(data['phone'])}\n\n"
        f"🆔 Yuboruvchi: <a href=\"tg://user?id={user.id}\">{html.escape(user.full_name)}</a> "
        f"({username}, <code>{user.id}</code>)"
    )

    sent = 0
    for admin_id in ADMINS:
        try:
            await bot.send_photo(admin_id, photo=data["photo"], caption=caption)
            sent += 1
        except Exception as e:
            logging.warning("Admin %s ga yuborilmadi: %s", admin_id, e)

    if sent:
        await message.answer(
            "✅ Ma'lumotlaringiz qabul qilindi. Rahmat!", reply_markup=ReplyKeyboardRemove()
        )
    else:
        await message.answer(
            "⚠️ Ma'lumot yuborishda xatolik. Keyinroq urinib ko'ring.",
            reply_markup=ReplyKeyboardRemove(),
        )


@router.message(StateFilter(Form.fish, Form.group, Form.direction, Form.phone))
async def wrong_input(message: Message):
    await message.answer("Iltimos, matn ko'rinishida yuboring.")


async def main():
    logging.basicConfig(level=logging.INFO)
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN topilmadi. .env faylga BOT_TOKEN=... yozing.")
    if not ADMINS:
        logging.warning("ADMINS bo'sh! .env faylga ADMINS=123456789 yozing.")

    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
