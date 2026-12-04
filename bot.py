import os
import json
import html
import threading
import time

import telebot
from telebot.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from flask import Flask

# ==========================================
# НАСТРОЙКИ
# ==========================================
TOKEN = os.getenv("BOT_TOKEN")          # токен берётся из Render -> Environment
ADMIN_ID = 9138028220                   # твой Telegram ID (куда приходят заказы)
CHANNEL_ID = -1004283491337             # ID канала (число, без кавычек)
CHANNEL_LINK = "https://t.me/Gustoy_Batua"
SHOP_URL = "https://wertyxyu.github.io/my-app/"
# ==========================================

if not TOKEN:
    raise RuntimeError("Не задана переменная BOT_TOKEN в Render (Environment)")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)


# ---------- Веб-сервер (нужен, чтобы Render видел открытый порт) ----------
@app.route("/")
def home():
    return "Bot is running", 200


@app.route("/health")
def health():
    return "ok", 200


# ---------- Проверка подписки ----------
def check_subscription(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ("creator", "administrator", "member", "restricted")
    except Exception as e:
        print(f"ОШИБКА ПРОВЕРКИ ПОДПИСКИ: {e}")
        return False


def subscribe_markup():
    """Кнопки: подписаться + проверить подписку."""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📢 Подписаться на канал", url=CHANNEL_LINK))
    markup.add(InlineKeyboardButton("✅ Я подписался", callback_data="check_sub"))
    return markup


def send_need_subscription(chat_id):
    bot.send_message(
        chat_id,
        "👋 Привет! Чтобы получить доступ к магазину, подпишись на наш канал, "
        "а потом нажми «Я подписался».",
        reply_markup=subscribe_markup(),
    )


def send_shop_button(chat_id):
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton(text="🛒 Открыть магазин", web_app=WebAppInfo(url=SHOP_URL)))
    bot.send_message(chat_id, "Нажмите кнопку ниже! Если у вас нет юзернейма напишите нашему менеджеру :", reply_markup=markup)


# ---------- Команды ----------
@bot.message_handler(commands=["start"])
def cmd_start(message):
    if not check_subscription(message.from_user.id):
        send_need_subscription(message.chat.id)
        return
    bot.send_message(message.chat.id, "👋 Добро пожаловать в Gustoy_Batya!")
    send_shop_button(message.chat.id)


@bot.message_handler(commands=["shop"])
def cmd_shop(message):
    if not check_subscription(message.from_user.id):
        send_need_subscription(message.chat.id)
        return
    send_shop_button(message.chat.id)


# ---------- Кнопка «Я подписался» ----------
@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def cb_check_sub(call):
    if check_subscription(call.from_user.id):
        bot.answer_callback_query(call.id, "Подписка подтверждена ✅")
        send_shop_button(call.message.chat.id)
    else:
        bot.answer_callback_query(call.id, "Ты ещё не подписан ❌", show_alert=True)


# ---------- Заказ из мини-приложения ----------
@bot.message_handler(content_types=["web_app_data"])
def handle_order(message):
    try:
        data = json.loads(message.web_app_data.data)

        user = message.from_user
        username = f"@{user.username}" if user.username else "нет username"
        items = "\n".join(f"• {html.escape(str(i))}" for i in data.get("items", []))

        # Получаем данные о доставке
        delivery = data.get("delivery", "Не указана")

        text = (
            "🚨 <b>НОВЫЙ ЗАКАЗ!</b>\n\n"
            f"👤 От: {html.escape(user.first_name or '')} ({html.escape(username)})\n"
            f"🆔 ID: <code>{user.id}</code>\n\n"
            f"🛒 <b>Товары:</b>\n{items}\n\n"
            f"🚚 <b>Доставка:</b> {html.escape(str(delivery))}\n"
            f"💰 <b>Сумма:</b> {html.escape(str(data.get('total', '?')))} ₽\n"
            f"🏷 Промокод: {html.escape(str(data.get('promo', 'нет')))}"
        )
        bot.send_message(ADMIN_ID, text, parse_mode="HTML")
        bot.send_message(message.chat.id, "✅ Ваш заказ принят!")
    except Exception as e:
        print(f"ОШИБКА ЗАКАЗА: {e}")
        bot.send_message(message.chat.id, "⚠️ Не удалось обработать заказ, попробуйте ещё раз.")


# ---------- Запуск ----------
def run_bot():
    while True:
        try:
            bot.remove_webhook()
            print("Бот запущен")
            bot.infinity_polling(timeout=30, long_polling_timeout=30)
        except Exception as e:
            print("Ошибка бота, перезапуск через 15 сек: " + str(e))
            time.sleep(15)


if __name__ == "__main__":
    # Бот работает в фоне, веб-сервер — в основном потоке
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
