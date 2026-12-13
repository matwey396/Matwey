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

# 🛒 ЗДЕСЬ ВАШ РЕАЛЬНЫЙ СКЛАД. 
# Замените эти данные на свои. Бот будет удалять их по мере продажи.
STOCK_LIST = [
    "real_login_1@gmail.com:password_111",
    "real_login_2@gmail.com:password_222",
    "real_login_3@gmail.com:password_333",
    "real_login_4@gmail.com:password_444",
    "real_login_5@gmail.com:password_555",
    "real_login_6@gmail.com:password_666",
    "real_login_7@gmail.com:password_777",
    "real_login_8@gmail.com:password_888",
    "real_login_9@gmail.com:password_999",
    "real_login_10@gmail.com:password_000"
]

PRICES = {1: 150, 5: 700, 10: 1300}

def get_main_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(f"1 шт. — {PRICES[1]} руб.", callback_data="buy_1"))
    markup.add(InlineKeyboardButton(f"5 шт. — {PRICES[5]} руб.", callback_data="buy_5"))
    markup.add(InlineKeyboardButton(f"10 шт. — {PRICES[10]} руб.", callback_data="buy_10"))
    return markup

@bot.message_handler(commands=['start'])
def start_message(message):
    # Показываем, сколько реально аккаунтов осталось в списке
    stock_count = len(STOCK_LIST)
    bot.send_message(
        message.chat.id, 
        f"🇪🇺 **Магазин аккаунтов Европы**\n\nВ наличии: {stock_count} шт.\nВыберите набор:", 
        reply_markup=get_main_menu(), 
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    bot.answer_callback_query(call.id)
    
    if call.data.startswith("buy_"):
        amount = int(call.data.split("_")[1])
        stock_count = len(STOCK_LIST)
        
        if stock_count >= amount:
            price = PRICES[amount]
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("💳 Оплатить", callback_data=f"pay_{amount}"))
            markup.add(InlineKeyboardButton("❌ Отмена", callback_data="menu"))
            bot.edit_message_text(f"🧾 **Заказ:**\n{amount} шт.\nК оплате: **{price} руб.**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
        else:
            bot.send_message(call.message.chat.id, f"❌ В наличии только {stock_count} шт.")

    elif call.data.startswith("pay_"):
        amount = int(call.data.split("_")[1])
        stock_count = len(STOCK_LIST)
        
        if stock_count >= amount:
            # Берем нужное количество аккаунтов из списка
            purchased_accounts = STOCK_LIST[:amount]
            
            # Удаляем их из склада
            for acc in purchased_accounts:
                STOCK_LIST.remove(acc)
            
            # Формируем красивый список для отправки
            accounts_text = ""
            for acc in purchased_accounts:
                accounts_text += f"`{acc}`\n"
                
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("🏠 В меню", callback_data="menu"))
            bot.edit_message_text(
                f"✅ **Успешная покупка!**\n\nВаши аккаунты:\n{accounts_text}\n⚠️ Сохраните данные!\nОстаток: {len(STOCK_LIST)} шт.", 
                call.message.chat.id, 
                call.message.message_id, 
                reply_markup=markup, 
                parse_mode='Markdown'
            )
        else:
            bot.send_message(call.message.chat.id, f"❌ Товар закончился. Осталось: {len(STOCK_LIST)} шт.")

    elif call.data == "menu":
        stock_count = len(STOCK_LIST)
        bot.edit_message_text(
            f"🇪🇺 **Магазин аккаунтов Европы**\n\nВ наличии: {stock_count} шт.", 
            call.message.chat.id, 
            call.message.message_id, 
            reply_markup=get_main_menu(), 
            parse_mode='Markdown'
        )

def run_bot():
    print("Бот запущен...")
    bot.infinity_polling()

if __name__ == '__main__':
    threading.Thread(target=run_bot).start()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
