import os
import threading
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.environ.get('TOKEN')
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route('/')
def index():
    return "Bot is running!"

STOCK = 20
PRICES = {1: 150, 5: 700, 10: 1300}

def get_main_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(f"1 шт. — {PRICES[1]} руб.", callback_data="buy_1"))
    markup.add(InlineKeyboardButton(f"5 шт. — {PRICES[5]} руб.", callback_data="buy_5"))
    markup.add(InlineKeyboardButton(f"10 шт. — {PRICES[10]} руб.", callback_data="buy_10"))
    return markup

@bot.message_handler(commands=['start'])
def start_message(message):
    bot.send_message(message.chat.id, f"🇪🇺 **Магазин аккаунтов Европы**\n\nВ наличии: {STOCK} шт.\nВыберите набор:", reply_markup=get_main_menu(), parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    global STOCK
    bot.answer_callback_query(call.id)
    
    if call.data.startswith("buy_"):
        amount = int(call.data.split("_")[1])
        if STOCK >= amount:
            price = PRICES[amount]
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("💳 Оплатить", callback_data=f"pay_{amount}"))
            markup.add(InlineKeyboardButton("❌ Отмена", callback_data="menu"))
            bot.edit_message_text(f"🧾 **Заказ:**\n{amount} шт.\nК оплате: **{price} руб.**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
        else:
            bot.send_message(call.message.chat.id, f"❌ В наличии только {STOCK} шт.")

    elif call.data.startswith("pay_"):
        amount = int(call.data.split("_")[1])
        if STOCK >= amount:
            STOCK -= amount
            accounts_text = "".join([f"`europe_acc_{i+1}@gmail.com : pass{100+i}`\n" for i in range(amount)])
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("🏠 В меню", callback_data="menu"))
            bot.edit_message_text(f"✅ **Успешная покупка!**\n\n{accounts_text}\nОстаток: {STOCK} шт.", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

    elif call.data == "menu":
        bot.edit_message_text(f"🇪🇺 **Магазин аккаунтов Европы**\n\nВ наличии: {STOCK} шт.", call.message.chat.id, call.message.message_id, reply_markup=get_main_menu(), parse_mode='Markdown')

def run_bot():
    print("Бот запущен...")
    bot.infinity_polling()

if __name__ == '__main__':
    threading.Thread(target=run_bot).start()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
