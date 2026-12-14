import os
import threading
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

TOKEN = os.environ.get('TOKEN')
PAY_TOKEN = os.environ.get('PAY_TOKEN', '')

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route('/')
def index():
    return "Bot is running!"

# 🛒 Склад аккаунтов (замените на реальные)
STOCK_LIST = [
    "europe_acc_1@gmail.com:pass123",
    "europe_acc_2@gmail.com:pass456",
    "europe_acc_3@gmail.com:pass789",
    "europe_acc_4@gmail.com:pass101",
    "europe_acc_5@gmail.com:pass102"
]

# 💰 НОВЫЕ ДЕШЁВЫЕ ЦЕНЫ
PRICES_STARS = {1: 50, 5: 200, 10: 350}
PRICES_RUB   = {1: 100, 5: 400, 10: 700}

MANUAL_PAY_DETAILS = "💳 Перевод по СБП/карте: +7 900 000-00-00 (Иван И.)\nПосле оплаты нажмите «Я оплатил»."

def get_main_menu():
    markup = InlineKeyboardMarkup()
    for amount in (1, 5, 10):
        markup.add(InlineKeyboardButton(
            f"{amount} шт. — {PRICES_STARS[amount]} ⭐ / {PRICES_RUB[amount]} ₽",
            callback_data=f"buy_{amount}"
        ))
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
        markup.add(InlineKeyboardButton(f"⭐ Оплатить {PRICES_STARS[amount]} звёзд", callback_data=f"pay_stars_{amount}"))
        markup.add(InlineKeyboardButton(f"₽ Оплатить {PRICES_RUB[amount]} руб.", callback_data=f"pay_rub_{amount}"))
        markup.add(InlineKeyboardButton("❌ Отмена", callback_data="menu"))
        bot.edit_message_text(
            f"🧾 Заказ:\n{amount} шт.\n\n⭐ {PRICES_STARS[amount]} звёзд\nили\n₽ {PRICES_RUB[amount]} рублей",
            call.message.chat.id, call.message.message_id,
            reply_markup=markup
        )
    else:
        bot.send_message(call.message.chat.id, f"❌ В наличии только {len(STOCK_LIST)} шт.")

# --- ОПЛАТА ЗВЁЗДАМИ ---
@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_stars_"))
def handle_pay_stars(call):
    bot.answer_callback_query(call.id)
    amount = int(call.data.split("_")[2])
    if len(STOCK_LIST) >= amount:
        prices = [LabeledPrice(label=f"{amount} аккаунт(ов)", amount=PRICES_STARS[amount])]
        bot.send_invoice(
            chat_id=call.message.chat.id,
            title=f"Покупка {amount} аккаунтов",
            description=f"Аккаунты Google (Европа), {amount} шт.",
            invoice_payload=f"stars_{amount}",
            provider_token="",
            currency="XTR",
            prices=prices
        )

# --- ОПЛАТА РУБЛЯМИ ---
@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_rub_"))
def handle_pay_rub(call):
    bot.answer_callback_query(call.id)
    amount = int(call.data.split("_")[2])
    if len(STOCK_LIST) < amount:
        bot.send_message(call.message.chat.id, "❌ Товар закончился.")
        return

    if PAY_TOKEN:
        prices = [LabeledPrice(label=f"{amount} аккаунт(ов)", amount=PRICES_RUB[amount] * 100)]
        bot.send_invoice(
            chat_id=call.message.chat.id,
            title=f"Покупка {amount} аккаунтов",
            description=f"Аккаунты Google (Европа), {amount} шт.",
            invoice_payload=f"rub_{amount}",
            provider_token=PAY_TOKEN,
            currency="RUB",
            prices=prices
        )
    else:
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("✅ Я оплатил", callback_data=f"manual_paid_{amount}"))
        markup.add(InlineKeyboardButton("❌ Отмена", callback_data="menu"))
        bot.send_message(
            call.message.chat.id,
            f"🧾 К оплате: {PRICES_RUB[amount]} ₽\n\n{MANUAL_PAY_DETAILS}",
            reply_markup=markup
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith("manual_paid_"))
def handle_manual_paid(call):
    bot.answer_callback_query(call.id)
    amount = int(call.data.split("_")[2])
    bot.send_message(call.message.chat.id, "⏳ Проверяем оплату...")
    issue_accounts(call.message.chat.id, amount)

@bot.pre_checkout_query_handler(func=lambda query: True)
def process_pre_checkout(pre_checkout_query):
    bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@bot.message_handler(content_types=['successful_payment'])
def process_successful_payment(message):
    payload = message.successful_payment.invoice_payload
    amount = int(payload.split('_')[1])
    issue_accounts(message.chat.id, amount)

def issue_accounts(chat_id, amount):
    if len(STOCK_LIST) >= amount:
        purchased = STOCK_LIST[:amount]
        for acc in purchased:
            STOCK_LIST.remove(acc)
        text = "".join([f"`{acc}`\n" for acc in purchased])
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🏠 В меню", callback_data="menu"))
        bot.send_message(
            chat_id,
            f"✅ Оплата прошла!\n\nВаши аккаунты:\n{text}\nОстаток: {len(STOCK_LIST)} шт.",
            reply_markup=markup, parse_mode='Markdown'
        )
    else:
        bot.send_message(chat_id, "❌ Товар закончился, напишите администратору.")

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
