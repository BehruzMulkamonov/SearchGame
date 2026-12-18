
import os
import html
import logging
import asyncio

import httpx

from urllib.parse import quote_plus
from google_play_scraper import search, app

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)

from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)


# ==========================================
# GAME FINDER PRO
# ==========================================

BOT_TOKEN = "9233038768:AAGtoubHHId7I6szUjiAMiqMhG9-acDMtzM"

STEAM_SEARCH = "https://store.steampowered.com/api/storesearch/"
STEAM_DETAILS = "https://store.steampowered.com/api/appdetails"

MAX_RESULTS = 6

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("GAME_FINDER")


# ==========================================
# ASOSIY MENYU
# ==========================================

def main_menu():

    keyboard = [
        [
            InlineKeyboardButton(
                "🎮 Barcha platformalar",
                callback_data="platform:all"
            )
        ],
        [
            InlineKeyboardButton(
                "💻 Steam",
                callback_data="platform:steam"
            ),
            InlineKeyboardButton(
                "📱 Play Market",
                callback_data="platform:play"
            )
        ],
        [
            InlineKeyboardButton(
                "🌐 Boshqa do'konlar",
                callback_data="platform:other"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    context.user_data["platform"] = "all"

    await update.message.reply_text(
        "🎮 <b>GAME FINDER PRO</b>\n\n"
        "Assalomu alaykum!\n"
        "Men sizga internetdagi o'yinlarni topib beraman.\n\n"
        "🔍 O'yin nomini yozing.\n"
        "Masalan:\n"
        "• GTA 5\n"
        "• Minecraft\n"
        "• PUBG Mobile\n"
        "• Free Fire\n"
        "• Counter Strike 2\n\n"
        "Qidiruv platformasini tanlang:",
        parse_mode=ParseMode.HTML,
        reply_markup=main_menu()
    )


# ==========================================
# STEAM QIDIRUV
# ==========================================

async def steam_search(query):

    params = {
        "term": query,
        "l": "english",
        "cc": "us"
    }

    async with httpx.AsyncClient(timeout=20) as client:

        response = await client.get(
            STEAM_SEARCH,
            params=params
        )

        response.raise_for_status()

        data = response.json()

        return data.get("items", [])[:MAX_RESULTS]


async def steam_details(app_id):

    params = {
        "appids": app_id,
        "l": "english",
        "cc": "us"
    }

    async with httpx.AsyncClient(timeout=20) as client:

        response = await client.get(
            STEAM_DETAILS,
            params=params
        )

        response.raise_for_status()

        data = response.json()

        result = data.get(str(app_id), {})

        if result.get("success"):
            return result.get("data")

        return None


# ==========================================
# GOOGLE PLAY QIDIRUV
# ==========================================

async def play_search(query):

    results = await asyncio.to_thread(
        search,
        query,
        lang="en",
        country="us",
        n=MAX_RESULTS
    )

    return results


async def play_details(app_id):

    result = await asyncio.to_thread(
        app,
        app_id,
        lang="en",
        country="us"
    )

    return result


# ==========================================
# NARX FORMATI
# ==========================================

def steam_price(game):

    price = game.get("price")

    if not price:
        return "Bepul yoki narx mavjud emas"

    final = price.get("final", 0)

    if final == 0:
        return "Bepul"

    return f"${final / 100:.2f}"


def play_price(game):

    if game.get("free"):
        return "Bepul"

    price = game.get("price", 0)
    currency = game.get("currency", "USD")

    return f"{price} {currency}"


# ==========================================
# STEAM NATIJALARI
# ==========================================

async def show_steam_results(update, query):

    games = await steam_search(query)

    keyboard = []

    for game in games:

        name = game.get("name", "Unknown")
        game_id = game.get("id")

        if not game_id:
            continue

        price = steam_price(game)

        keyboard.append([
            InlineKeyboardButton(
                f"🎮 {name} | {price}",
                callback_data=f"steam:{game_id}"
            )
        ])

    return keyboard


# ==========================================
# PLAY MARKET NATIJALARI
# ==========================================

async def show_play_results(update, query):

    games = await play_search(query)

    keyboard = []

    for game in games:

        name = game.get("title", "Unknown")
        app_id = game.get("appId")

        if not app_id:
            continue

        price = play_price(game)

        keyboard.append([
            InlineKeyboardButton(
                f"📱 {name} | {price}",
                callback_data=f"play:{app_id}"
            )
        ])

    return keyboard


# ==========================================
# O'YIN QIDIRISH
# ==========================================

async def search_games(update, context):

    query = update.message.text.strip()

    if len(query) < 2:

        await update.message.reply_text(
            "Kamida 2 ta harf yozing."
        )

        return

    platform = context.user_data.get("platform", "all")

    message = await update.message.reply_text(
        "🔍 <b>O'yin qidirilmoqda...</b>\n\n"
        "Iltimos, kuting.",
        parse_mode=ParseMode.HTML
    )

    keyboard = []

    errors = []

    # STEAM

    if platform in ("all", "steam"):

        try:

            steam_results = await show_steam_results(
                update,
                query
            )

            keyboard.extend(steam_results)

        except Exception as e:

            logger.exception("Steam xatosi")
            errors.append("Steam")


    # GOOGLE PLAY

    if platform in ("all", "play"):

        try:

            play_results = await show_play_results(
                update,
                query
            )

            keyboard.extend(play_results)

        except Exception as e:

            logger.exception("Google Play xatosi")
            errors.append("Google Play")


    # BOSHQA PLATFORMALAR UCHUN
    # Rasmiy qidiruv sahifalariga havolalar

    if platform in ("all", "other"):

        encoded = quote_plus(query)

        keyboard.append([
            InlineKeyboardButton(
                "🕹 itch.io da qidirish",
                url=f"https://itch.io/search?q={encoded}"
            )
        ])

        keyboard.append([
            InlineKeyboardButton(
                "🎮 Epic Games'da qidirish",
                url=f"https://store.epicgames.com/en-US/browse?q={encoded}"
            )
        ])

        keyboard.append([
            InlineKeyboardButton(
                "💻 GOG'da qidirish",
                url=f"https://www.gog.com/en/games?query={encoded}"
            )
        ])


    if not keyboard:

        await message.edit_text(
            "😕 Hech qanday o'yin topilmadi.\n"
            "Boshqa nom bilan urinib ko'ring.\n\n"
            f"Xatolik yuz bergan manbalar: {', '.join(errors) or 'yo‘q'}"
        )

        return


    keyboard.append([
        InlineKeyboardButton(
            "🔎 Yangi qidiruv",
            callback_data="new_search"
        )
    ])

    await message.edit_text(
        f"🎮 <b>{html.escape(query)}</b>\n\n"
        "Quyidagi natijalardan birini tanlang:",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ==========================================
# STEAM O'YIN MA'LUMOTLARI
# ==========================================

async def steam_game_info(query, app_id):

    data = await steam_details(app_id)

    url = f"https://store.steampowered.com/app/{app_id}"

    if not data:

        return (
            "Ma'lumot topilmadi.",
            None,
            url
        )

    name = html.escape(data.get("name", "Unknown"))

    price = (
        "Bepul"
        if data.get("is_free")
        else (data.get("price_overview") or {}).get(
            "final_formatted", "Noma'lum"
        )
    )

    description = html.escape(
        data.get("short_description", "Tavsif mavjud emas")
    )[:650]

    genres = ", ".join(
        g["description"]
        for g in data.get("genres", [])
    ) or "Noma'lum"

    rating = data.get("metacritic", {}).get("score", "Mavjud emas")

    caption = (
        f"🎮 <b>{name}</b>\n\n"
        f"💰 Narxi: {html.escape(str(price))}\n"
        f"🏷 Janr: {html.escape(genres)}\n"
        f"⭐ Metacritic: {rating}\n\n"
        f"📝 {description}"
    )

    image = data.get("header_image")

    return caption, image, url


# ==========================================
# PLAY MARKET O'YIN MA'LUMOTLARI
# ==========================================

async def play_game_info(app_id):

    data = await play_details(app_id)

    name = html.escape(
        data.get("title", "Unknown")
    )

    description = html.escape(
        data.get("description", "Tavsif mavjud emas")
    )[:650]

    price = play_price(data)

    rating = data.get("score", "Mavjud emas")

    installs = data.get("installs", "Mavjud emas")

    developer = html.escape(
        data.get("developer", "Noma'lum")
    )

    caption = (
        f"📱 <b>{name}</b>\n\n"
        f"💰 Narxi: {html.escape(str(price))}\n"
        f"⭐ Reyting: {rating}\n"
        f"📥 Yuklab olishlar: {html.escape(str(installs))}\n"
        f"👨‍💻 Developer: {developer}\n\n"
        f"📝 {description}"
    )

    image = data.get("icon")

    url = data.get(
        "url",
        f"https://play.google.com/store/apps/details?id={app_id}"
    )

    return caption, image, url


# ==========================================
# TUGMA BOSILGANDA
# ==========================================

async def game_callback(update, context):

    query = update.callback_query

    await query.answer()

    value = query.data

    if value == "new_search":

        await query.message.reply_text(
            "🔍 Yangi o'yin nomini yuboring."
        )

        return

    if value.startswith("platform:"):

        platform = value.split(":", 1)[1]

        context.user_data["platform"] = platform

        names = {
            "all": "Barcha platformalar",
            "steam": "Steam",
            "play": "Google Play",
            "other": "Boshqa do'konlar"
        }

        await query.message.reply_text(
            f"✅ Tanlandi: {names.get(platform)}\n\n"
            "Endi o'yin nomini yozing."
        )

        return


    try:

        if value.startswith("steam:"):

            app_id = value.split(":", 1)[1]

            caption, image, url = await steam_game_info(
                query,
                app_id
            )

            button_text = "🛒 Steam'da ochish"


        elif value.startswith("play:"):

            app_id = value.split(":", 1)[1]

            caption, image, url = await play_game_info(
                app_id
            )

            button_text = "📥 Play Market'da ochish"

        else:
            return


        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    button_text,
                    url=url
                )
            ]
        ])

        if image:

            try:

                await query.message.reply_photo(
                    photo=image,
                    caption=caption[:1024],
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard
                )

            except Exception:

                await query.message.reply_text(
                    caption,
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard
                )

        else:

            await query.message.reply_text(
                caption,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard
            )


    except Exception:

        logger.exception("O'yin ma'lumotlarini olishda xato")

        await query.message.reply_text(
            "❌ Ma'lumot olishda xatolik.\n"
            "Boshqa o'yinni tanlab ko'ring."
        )


# ==========================================
# HELP
# ==========================================

async def help_command(update, context):

    await update.message.reply_text(
        "🎮 GAME FINDER PRO\n\n"
        "/start - Botni boshlash\n"
        "/help - Yordam\n\n"
        "O'yin nomini yozing va platformani tanlang."
    )


# ==========================================
# MAIN
# ==========================================

def main():

    if not BOT_TOKEN:

        raise SystemExit(
            "BOT_TOKEN topilmadi! PowerShell orqali token kiriting."
        )

    bot = Application.builder().token(BOT_TOKEN).build()

    bot.add_handler(
        CommandHandler("start", start)
    )

    bot.add_handler(
        CommandHandler("help", help_command)
    )

    bot.add_handler(
        CallbackQueryHandler(
            game_callback,
            pattern=r"^(steam:|play:|platform:|new_search)"
        )
    )

    bot.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            search_games
        )
    )

    logger.info("GAME FINDER PRO ISHGA TUSHDI!")

    bot.run_polling()


if __name__ == "__main__":
    main()
