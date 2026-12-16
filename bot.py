import os
import threading
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

TOKEN = os.environ.get('TOKEN')
PAY_TOKEN = os.environ.get('PAY_TOKEN', '')
# ID администратора (ваш Telegram ID). Пока 0 — бот подскажет командой /myid
ADMIN_ID = int(os.environ.get('ADMIN_ID', '0'))

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route('/')
def index():
    return "Bot is running!"

STOCK_LIST = [
    "europe_acc_1@gmail.com:pass123",
    "europe_acc_2@gmail.com:pass456",
    "europe_acc_3@gmail.com:pass789",
    "europe_acc_4@gmail.com:pass101",
    "europe_acc_5@gmail.com:pass102"
]

PRICES_STARS = {1: 50, 5: 200, 10: 350}
PRICES_RUB   = {1: 100, 5: 400, 10: 700}

MANUAL_PAY_DETAILS = "💳 Перевод по ОАО АСБ БЕЛАРУСБАНК ПО карте:9112380052172816 (MATSVEI SHABLOUSKI.)"

def get_main_menu():
    markup = InlineKeyboardMarkup()
    for amount in (1, 5, 10):
        markup.add(InlineKeyboardButton(
            f"{amount} шт. — {PRICES_STARS[amount]} ⭐ / {PRICES_RUB[amount]} ₽",
            callback_data=f"buy_{amount}"
        ))
    return markup

@bot.message_handler(commands=['myid'])
def my_id(message):
    bot.send_message(message.chat.id, f"Ваш Telegram ID: `{message.chat.id}`", parse_mode='Markdown')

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

# --- ЗВЁЗДЫ ---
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

# --- РУБЛИ (С ПРОВЕРКОЙ АДМИНОМ) ---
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
        markup.add(InlineKeyboardButton("📸 Я оплатил, отправить чек", callback_data=f"send_receipt_{amount}"))
        markup.add(InlineKeyboardButton("❌ Отмена", callback_data="menu"))
        bot.send_message(
            call.message.chat.id,
            f"🧾 К оплате: {PRICES_RUB[amount]} ₽\n\n{MANUAL_PAY_DETAILS}\n\nПосле перевода нажмите кнопку ниже и пришлите скриншот чека.",
            reply_markup=markup
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith("send_receipt_"))
def ask_receipt(call):
    bot.answer_callback_query(call.id)
    amount = int(call.data.split("_")[2])
    bot.send_message(call.message.chat.id, "📸 Пришлите скриншот или фото чека одним сообщением.")
    # Сохраняем, сколько штук ждём (в памяти процесса)
    bot.receipt_pending = getattr(bot, 'receipt_pending', {})
    bot.receipt_pending[call.message.chat.id] = amount
    bot.register_next_step_handler_by_chat_id(call.message.chat.id, receive_receipt)

def receive_receipt(message):
    amount = getattr(bot, 'receipt_pending', {}).get(message.chat.id)
    if not amount:
        return
    if not (message.photo or message.document):
        bot.send_message(message.chat.id, "❌ Нужно прислать именно фото или скриншот чека. Попробуйте снова.")
        bot.register_next_step_handler_by_chat_id(message.chat.id, receive_receipt)
        return

    # Убираем из ожидания
    bot.receipt_pending.pop(message.chat.id, None)

    if ADMIN_ID == 0:
        bot.send_message(message.chat.id, "⚠️ Админ ещё не настроил подтверждение (ADMIN_ID). Напишите ему вручную.")
        return

    # Пересылаем чек админу
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✅ Выдать товар", callback_data=f"approve_{message.chat.id}_{amount}"))
    markup.add(InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_{message.chat.id}"))

    caption = (
        f"🧾 Новый заказ (рубли)\n"
        f"Покупатель: {message.from_user.first_name} (@{message.from_user.username})\n"
        f"ID: {message.chat.id}\n"
        f"Количество: {amount} шт.\n"
        f"Сумма: {PRICES_RUB[amount]} ₽"
    )
    bot.send_message(ADMIN_ID, caption, reply_markup=markup)
    bot.send_message(message.chat.id, "✅ Чек отправлен администратору. Ожидайте подтверждения.")

@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_") or call.data.startswith("reject_"))
def admin_decision(call):
    if call.message.chat.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "⛔ Только администратор может подтверждать.", show_alert=True)
        return

    if call.data.startswith("approve_"):
        _, buyer_id, amount = call.data.split("_")
        buyer_id = int(buyer_id)
        amount = int(amount)
        bot.answer_callback_query(call.id, "Выдаём...")
        issue_accounts(buyer_id, amount)
        bot.edit_message_text(call.message.text + "\n\n✅ Подтверждено", call.message.chat.id, call.message.message_id)
    else:
        _, buyer_id = call.data.split("_")
        buyer_id = int(buyer_id)
        bot.answer_callback_query(call.id, "Отклонено")
        bot.send_message(buyer_id, "❌ Оплата не подтверждена. Свяжитесь с администратором.")
        bot.edit_message_text(call.message.text + "\n\n❌ Отклонено", call.message.chat.id, call.message.message_id)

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
