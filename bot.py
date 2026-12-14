import os
import threading
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

TOKEN = os.environ.get('TOKEN')
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route('/')
def index():
    return "Bot is running!"

# Склад аккаунтов (замените на реальные данные)
STOCK_LIST = [
    "europe_acc_1@gmail.com:pass123",
    "europe_acc_2@gmail.com:pass456",
    "europe_acc_3@gmail.com:pass789",
    "europe_acc_4@gmail.com:pass101",
    "europe_acc_5@gmail.com:pass102"
]

# Цены в звёздах (⭐)
PRICES_STARS = {1: 100, 5: 450, 10: 850}

def get_main_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(f"1 шт. — {PRICES_STARS[1]} ⭐", callback_data="buy_1"))
    markup.add(InlineKeyboardButton(f"5 шт. — {PRICES_STARS[5]} ⭐", callback_data="buy_5"))
    markup.add(InlineKeyboardButton(f"10 шт. — {PRICES_STARS[10]} ⭐", callback_data="buy_10"))
    return markup

@bot.message_handler(commands=['start'])
def start_message(message):
    bot.send_message(
        message.chat.id,
        f"🇪🇺 Магазин аккаунтов Европы\n\nВ наличии: {len(STOCK_LIST)} шт.\nВыберите набор:",
        reply_markup=get_main_menu()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def handle_buy(call):
    bot.answer_callback_query(call.id)
    amount = int(call.data.split("_")[1])
    if len(STOCK_LIST) >= amount:
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("💳 Перейти к оплате", callback_data=f"pay_{amount}"))
        markup.add(InlineKeyboardButton("❌ Отмена", callback_data="menu"))
        bot.edit_message_text(
            f"🧾 Заказ:\n{amount} шт.\nК оплате: {PRICES_STARS[amount]} ⭐",
            call.message.chat.id, call.message.message_id,
            reply_markup=markup
        )
    else:
        bot.send_message(call.message.chat.id, f"❌ В наличии только {len(STOCK_LIST)} шт.")

@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_"))
def handle_pay(call):
    bot.answer_callback_query(call.id)
    amount = int(call.data.split("_")[1])
    if len(STOCK_LIST) >= amount:
        prices = [LabeledPrice(label=f"{amount} аккаунт(ов)", amount=PRICES_STARS[amount])]
        bot.send_invoice(
            chat_id=call.message.chat.id,
            title=f"Покупка {amount} аккаунтов",
            description=f"Аккаунты Google (Европа), {amount} шт.",
            invoice_payload=f"buy_{amount}",
            provider_token="",   # Для Stars пустая строка
            currency="XTR",      # Валюта Telegram Stars
            prices=prices
        )

@bot.pre_checkout_query_handler(func=lambda query: True)
def process_pre_checkout(pre_checkout_query):
    bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@bot.message_handler(content_types=['successful_payment'])
def process_successful_payment(message):
    amount = int(message.successful_payment.invoice_payload.split('_')[1])
    if len(STOCK_LIST) >= amount:
        purchased = STOCK_LIST[:amount]
        for acc in purchased:
            STOCK_LIST.remove(acc)
        text = "".join([f"`{acc}`\n" for acc in purchased])
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🏠 В меню", callback_data="menu"))
        bot.send_message(
            message.chat.id,
            f"✅ Оплата прошла!\n\nВаши аккаунты:\n{text}\nОстаток: {len(STOCK_LIST)} шт.",
            reply_markup=markup, parse_mode='Markdown'
        )
    else:
        bot.send_message(message.chat.id, "❌ Товар закончился, напишите администратору.")

@bot.callback_query_handler(func=lambda call: call.data == "menu")
def back_to_menu(call):
    bot.answer_callback_query(call.id)
    bot.edit_message_text(
        f"🇪🇺 Магазин аккаунтов Европы\n\nВ наличии: {len(STOCK_LIST)} шт.",
        call.message.chat.id, call.message.message_id,
        reply_markup=get_main_menu()
    )

def run_bot():
    print("Бот запущен...")
    bot.infinity_polling()

if __name__ == '__main__':
    threading.Thread(target=run_bot).start()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
