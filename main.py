import telebot
from telebot import types
import sqlite3

# =========================
# BOT TOKEN
# =========================
TOKEN = "8757679860:AAFCkQ3tZ92YQWit-o2pX9EPz1u4kOJjzi0"

# =========================
# ADMIN ID
# =========================
ADMIN_ID = 123456789

bot = telebot.TeleBot(TOKEN)

# =========================
# DATABASE
# =========================
conn = sqlite3.connect("clinic.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    doctor TEXT,
    date TEXT,
    time TEXT,
    phone TEXT
)
""")

conn.commit()

# =========================
# TEMP DATA
# =========================
user_data = {}

# =========================
# START
# =========================
@bot.message_handler(commands=['start'])
def start(message):

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    btn1 = types.KeyboardButton("👨‍⚕️ Terapevt")
    btn2 = types.KeyboardButton("🦷 Stomatolog")
    btn3 = types.KeyboardButton("❤️ Kardiolog")

    markup.add(btn1, btn2)
    markup.add(btn3)

    bot.send_message(
        message.chat.id,
        "👨‍⚕️ Doktorni tanlang:",
        reply_markup=markup
    )

# =========================
# USER ID
# =========================
@bot.message_handler(commands=['id'])
def get_id(message):

    bot.send_message(
        message.chat.id,
        f"Sizning ID: {message.chat.id}"
    )

# =========================
# DOCTOR
# =========================
@bot.message_handler(func=lambda m: m.text in [
    "👨‍⚕️ Terapevt",
    "🦷 Stomatolog",
    "❤️ Kardiolog"
])
def choose_doctor(message):

    user_data[message.chat.id] = {}

    user_data[message.chat.id]["doctor"] = message.text

    bot.send_message(
        message.chat.id,
        "📅 Sana kiriting:\n\nMasalan: 25-05-2026"
    )

    bot.register_next_step_handler(message, get_date)

# =========================
# DATE
# =========================
def get_date(message):

    user_data[message.chat.id]["date"] = message.text

    bot.send_message(
        message.chat.id,
        "⏰ Soat kiriting:\n\nMasalan: 14:30"
    )

    bot.register_next_step_handler(message, get_time)

# =========================
# TIME
# =========================
def get_time(message):

    doctor = user_data[message.chat.id]["doctor"]
    date = user_data[message.chat.id]["date"]
    time = message.text

    # BANDLIGINI TEKSHIRISH
    cursor.execute("""
    SELECT * FROM appointments
    WHERE doctor=? AND date=? AND time=?
    """, (doctor, date, time))

    existing = cursor.fetchone()

    if existing:

        bot.send_message(
            message.chat.id,
            "❌ Bu vaqt band qilingan!\nBoshqa vaqt tanlang."
        )

        return

    user_data[message.chat.id]["time"] = time

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    contact_btn = types.KeyboardButton(
        "📱 Telefon nomerni yuborish",
        request_contact=True
    )

    markup.add(contact_btn)

    bot.send_message(
        message.chat.id,
        "📞 Telefon nomeringizni yuboring:",
        reply_markup=markup
    )

# =========================
# CONTACT
# =========================
@bot.message_handler(content_types=['contact'])
def get_contact(message):

    chat_id = message.chat.id

    phone = message.contact.phone_number

    doctor = user_data[chat_id]["doctor"]
    date = user_data[chat_id]["date"]
    time = user_data[chat_id]["time"]

    # DATABASEGA SAQLASH
    cursor.execute("""
    INSERT INTO appointments
    (user_id, doctor, date, time, phone)
    VALUES (?, ?, ?, ?, ?)
    """, (
        chat_id,
        doctor,
        date,
        time,
        phone
    ))

    conn.commit()

    # USERGA XABAR
    text = f"""
✅ Navbat muvaffaqiyatli band qilindi!

👨‍⚕️ Doktor: {doctor}
📅 Sana: {date}
⏰ Soat: {time}
📞 Telefon: {phone}

Siz navbatga yozildingiz.
"""

    bot.send_message(chat_id, text)

    # ADMINGA XABAR
    admin_text = f"""
🆕 Yangi navbat!

👤 User ID: {chat_id}
👨‍⚕️ Doktor: {doctor}
📅 Sana: {date}
⏰ Soat: {time}
📞 Telefon: {phone}
"""

    bot.send_message(ADMIN_ID, admin_text)

# =========================
# MY BOOKINGS
# =========================
@bot.message_handler(commands=['mybookings'])
def my_bookings(message):

    cursor.execute("""
    SELECT doctor, date, time
    FROM appointments
    WHERE user_id=?
    """, (message.chat.id,))

    rows = cursor.fetchall()

    if not rows:

        bot.send_message(
            message.chat.id,
            "❌ Sizda navbatlar yo‘q."
        )

        return

    text = "📋 Sizning navbatlaringiz:\n\n"

    for row in rows:

        text += f"""
👨‍⚕️ {row[0]}
📅 {row[1]}
⏰ {row[2]}

"""

    bot.send_message(message.chat.id, text)

# =========================
# ADMIN PANEL
# =========================
@bot.message_handler(commands=['admin'])
def admin_panel(message):

    if message.chat.id != ADMIN_ID:

        bot.send_message(
            message.chat.id,
            "❌ Siz admin emassiz."
        )

        return

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    btn1 = types.KeyboardButton("📋 Barcha navbatlar")
    btn2 = types.KeyboardButton("🗑 Navbatni o‘chirish")

    markup.add(btn1)
    markup.add(btn2)

    bot.send_message(
        message.chat.id,
        "⚙ ADMIN PANEL",
        reply_markup=markup
    )

# =========================
# ALL BOOKINGS
# =========================
@bot.message_handler(func=lambda m: m.text == "📋 Barcha navbatlar")
def all_bookings(message):

    if message.chat.id != ADMIN_ID:
        return

    cursor.execute("""
    SELECT id, doctor, date, time, phone
    FROM appointments
    """)

    rows = cursor.fetchall()

    if not rows:

        bot.send_message(
            message.chat.id,
            "❌ Navbatlar yo‘q."
        )

        return

    text = "📋 Barcha navbatlar:\n\n"

    for row in rows:

        text += f"""
🆔 ID: {row[0]}
👨‍⚕️ Doktor: {row[1]}
📅 Sana: {row[2]}
⏰ Soat: {row[3]}
📞 Telefon: {row[4]}

"""

    bot.send_message(message.chat.id, text)

# =========================
# DELETE BOOKING
# =========================
@bot.message_handler(func=lambda m: m.text == "🗑 Navbatni o‘chirish")
def delete_booking(message):

    if message.chat.id != ADMIN_ID:
        return

    bot.send_message(
        message.chat.id,
        "🆔 O‘chirish uchun ID yuboring:"
    )

    bot.register_next_step_handler(message, process_delete)

def process_delete(message):

    if message.chat.id != ADMIN_ID:
        return

    try:

        booking_id = int(message.text)

        cursor.execute("""
        DELETE FROM appointments
        WHERE id=?
        """, (booking_id,))

        conn.commit()

        bot.send_message(
            message.chat.id,
            "✅ Navbat o‘chirildi."
        )

    except:

        bot.send_message(
            message.chat.id,
            "❌ Xato ID."
        )

# =========================
# RUN
# =========================
print("Bot ishlayapti...")

bot.infinity_polling()
