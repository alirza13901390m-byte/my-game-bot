
import asyncio
import os
import random
from io import BytesIO

from PIL import Image, ImageDraw
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    BufferedInputFile,
    InputMediaPhoto
)

# -----------------------------
# CONFIG
# -----------------------------

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is not configured!")

bot = Bot(token=TOKEN)
dp = Dispatcher()

WORLD_SIZE = 1000
CELL_SIZE = 76
VIEW_SIZE = 9
STEP = 20

# موقعیت قلعه بازیکن (نسخه آزمایشی)
PLAYER_CASTLE = (125, 87)

# وضعیت دید نقشه هر بازیکن
map_positions = {}

# مالک هر پیام نقشه
map_owners = {}


# -----------------------------
# MAP GENERATOR
# -----------------------------

def terrain_at(x, y):
    """تولید زمین ثابت بر اساس مختصات"""

    rng = random.Random(x * 92821 + y * 68917)

    terrains = [
        ("plain", 40),
        ("forest", 25),
        ("mountain", 18),
        ("desert", 12),
        ("water", 5)
    ]

    return rng.choices(
        [item[0] for item in terrains],
        weights=[item[1] for item in terrains]
    )[0]


def generate_map(center_x, center_y):
    width = VIEW_SIZE * CELL_SIZE + 80
    height = VIEW_SIZE * CELL_SIZE + 130

    image = Image.new("RGB", (width, height), "#292d32")
    draw = ImageDraw.Draw(image)

    # عنوان نقشه
    draw.text(
        (30, 15),
        "SHAHAN PARS - WORLD MAP",
        fill="white"
    )

    draw.text(
        (30, 40),
        f"X: {center_x}   Y: {center_y}",
        fill="#ffd166"
    )

    start_x = center_x - (VIEW_SIZE // 2) * STEP
    start_y = center_y - (VIEW_SIZE // 2) * STEP

    colors = {
        "plain": "#b5a16a",
        "forest": "#386641",
        "mountain": "#777777",
        "desert": "#d6ad60",
        "water": "#287aa9"
    }

    symbols = {
        "plain": "",
        "forest": "T",
        "mountain": "^",
        "desert": ".",
        "water": "~"
    }

    for row in range(VIEW_SIZE):
        for col in range(VIEW_SIZE):

            x = start_x + col * STEP
            y = start_y + row * STEP

            px = 40 + col * CELL_SIZE
            py = 90 + row * CELL_SIZE

            terrain = terrain_at(x, y)
            color = colors[terrain]

            draw.rectangle(
                [
                    px,
                    py,
                    px + CELL_SIZE,
                    py + CELL_SIZE
                ],
                fill=color,
                outline="#292d32",
                width=2
            )

            symbol = symbols[terrain]

            if symbol:
                draw.text(
                    (px + 28, py + 25),
                    symbol,
                    fill="white"
                )

            # مختصات خانه
            draw.text(
                (px + 3, py + 3),
                f"{x},{y}",
                fill="#222222"
            )

            # قلعه بازیکن
            if (x, y) == PLAYER_CASTLE:
                draw.rectangle(
                    [
                        px + 17,
                        py + 17,
                        px + 59,
                        py + 59
                    ],
                    fill="#8b0000",
                    outline="white",
                    width=2
                )

                draw.text(
                    (px + 26, py + 29),
                    "C",
                    fill="white"
                )

            # علامت مرکز دید نقشه
            if row == VIEW_SIZE // 2 and col == VIEW_SIZE // 2:
                draw.rectangle(
                    [
                        px + 5,
                        py + 5,
                        px + CELL_SIZE - 5,
                        py + CELL_SIZE - 5
                    ],
                    outline="#ffcc00",
                    width=3
                )

    # راهنمای نقشه
    bottom = 90 + VIEW_SIZE * CELL_SIZE + 10

    draw.text(
        (30, bottom),
        "C = Your Castle | ^ = Mountain | T = Forest",
        fill="white"
    )

    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)

    return output.getvalue()


# -----------------------------
# KEYBOARD
# -----------------------------

def map_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬆️",
                    callback_data="pan:0:-1"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️",
                    callback_data="pan:-1:0"
                ),
                InlineKeyboardButton(
                    text="🏰 قلعه من",
                    callback_data="home"
                ),
                InlineKeyboardButton(
                    text="➡️",
                    callback_data="pan:1:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬇️",
                    callback_data="pan:0:1"
                )
            ]
        ]
    )


# -----------------------------
# MAP COMMAND
# -----------------------------

@dp.message(Command("map"))
async def show_map(message: Message):

    user_id = message.from_user.id
    chat_id = message.chat.id

    center_x, center_y = PLAYER_CASTLE

    map_positions[(chat_id, user_id)] = (
        center_x,
        center_y
    )

    picture = generate_map(center_x, center_y)

    sent = await message.answer_photo(
        photo=BufferedInputFile(
            picture,
            filename="world_map.png"
        ),
        caption=(
            "🗺 نقشه جهان شاهان پارس\n\n"
            f"📍 مختصات: {center_x}, {center_y}"
        ),
        reply_markup=map_keyboard()
    )

    map_owners[(chat_id, sent.message_id)] = user_id


# -----------------------------
# MOVE MAP
# -----------------------------

@dp.callback_query(F.data.startswith("pan:"))
async def move_map(callback: CallbackQuery):

    if not callback.message:
        await callback.answer()
        return

    chat_id = callback.message.chat.id
    message_id = callback.message.message_id
    user_id = callback.from_user.id

    # فقط صاحب نقشه اجازه حرکت دارد
    if map_owners.get((chat_id, message_id)) != user_id:
        await callback.answer(
            "این نقشه متعلق به شما نیست!",
            show_alert=True
        )
        return

    _, dx, dy = callback.data.split(":")

    dx = int(dx)
    dy = int(dy)

    center_x, center_y = map_positions.get(
        (chat_id, user_id),
        PLAYER_CASTLE
    )

    center_x += dx * STEP
    center_y += dy * STEP

    center_x = max(0, min(WORLD_SIZE - 1, center_x))
    center_y = max(0, min(WORLD_SIZE - 1, center_y))

    map_positions[(chat_id, user_id)] = (
        center_x,
        center_y
    )

    picture = generate_map(center_x, center_y)

    media = InputMediaPhoto(
        media=BufferedInputFile(
            picture,
            filename="world_map.png"
        ),
        caption=(
            "🗺 نقشه جهان شاهان پارس\n\n"
            f"📍 مختصات: {center_x}, {center_y}"
        )
    )

    await callback.message.edit_media(
        media=media,
        reply_markup=map_keyboard()
    )

    await callback.answer("نقشه جابه‌جا شد!")


# -----------------------------
# RETURN TO CASTLE
# -----------------------------

@dp.callback_query(F.data == "home")
async def return_home(callback: CallbackQuery):

    if not callback.message:
        await callback.answer()
        return

    chat_id = callback.message.chat.id
    message_id = callback.message.message_id
    user_id = callback.from_user.id

    if map_owners.get((chat_id, message_id)) != user_id:
        await callback.answer(
            "این نقشه متعلق به شما نیست!",
            show_alert=True
        )
        return

    center_x, center_y = PLAYER_CASTLE

    map_positions[(chat_id, user_id)] = (
        center_x,
        center_y
    )

    picture = generate_map(center_x, center_y)

    media = InputMediaPhoto(
        media=BufferedInputFile(
            picture,
            filename="world_map.png"
        ),
        caption=(
            "🏰 بازگشت به قلعه شما\n\n"
            f"📍 مختصات: {center_x}, {center_y}"
        )
    )

    await callback.message.edit_media(
        media=media,
        reply_markup=map_keyboard()
    )

    await callback.answer("به قلعه خود برگشتید!")


# -----------------------------
# START BOT
# -----------------------------

async def main():
    print("SHAHAN PARS BOT STARTED")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
    
