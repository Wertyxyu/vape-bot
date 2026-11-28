import telebot
import os

TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = 9138028220  # Вставь свой ID

bot = telebot.TeleBot(TOKEN)
CHANNEL_ID = '-1004283491337'

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "Привет! Бот работает.")

@bot.message_handler(commands=['shop'])
def send_shop(message):
    bot.reply_to(message, "Команда /shop работает.")

print("Бот запущен...")
bot.infinity_polling()
