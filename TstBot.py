import requests
import urllib.parse
import time
import telebot
from telebot import types

TOKEN = "توكنك"
bot = telebot.TeleBot(TOKEN)

user_queries = {}

def get_all_pages(query, page=1):
    all_results = []
    current_page = page

    while True:
        url = "https://quran.com/api/proxy/search/v1/search"
        encoded_query = urllib.parse.quote(query)

        params = {
            'mode': "advanced",
            'query': query,
            'size': "50",
            'page': str(current_page),
            'exact_matches_only': "0",
            'get_text': "1",
            'highlight': "1",
            'translation_ids': "131"
        }

        headers = {
            'User-Agent': "Mozilla/5.0",
            'Referer': f"https://quran.com/search?page={current_page}&query={encoded_query}",
            'accept-language': "ar"
        }

        try:
            response = requests.get(url, params=params, headers=headers, timeout=15)
            data = response.json()

            if 'result' not in data:
                break

            result = data['result']

            if 'verses' in result:
                all_results.extend(result['verses'])

            if 'pagination' in result and result['pagination'].get('next_page'):
                current_page = result['pagination']['next_page']
                time.sleep(0.4)
            else:
                break

        except:
            break

    return all_results


def build_navigation(chat_id, index):
    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton("⬅️ السابق", callback_data=f"prev_{index}"),
        types.InlineKeyboardButton("➡️ التالي", callback_data=f"next_{index}")
    )
    markup.row(
        types.InlineKeyboardButton("🔍 بحث جديد", callback_data="new_search")
    )
    return markup


def format_verse(verse, num, total):
    return (
        f"📖 <b>الآية {verse['key']}</b>\n\n"
        f"{verse['arabic']}\n\n"
        f"────────────\n"
        f"<i>{verse['name']}</i>\n\n"
        f"🔢 {num}/{total}"
    )


@bot.message_handler(commands=['start'])
def start(message):
    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton("🔎 بدء البحث", callback_data="start_search")
    )

    bot.send_message(
        message.chat.id,
        "📍 <b>محرك بحث القرآن الكريم الشامل</b>\n\n"
        "اكتب اسم سورة أو كلمة وسيتم جلب جميع الآيات المتعلقة بها.\n\n"
        "مثال:\n"
        "الفاتحة — الرحمن — موسى — الجنة — الصلاة",
        parse_mode="HTML",
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: True)
def callbacks(call):
    chat_id = call.message.chat.id

    if call.data == "start_search":
        bot.send_message(chat_id, "✍️ اكتب اسم السورة أو كلمة البحث الآن:")
        bot.register_next_step_handler(call.message, receive_query)

    elif call.data == "new_search":
        bot.send_message(chat_id, "✍️ اكتب كلمة بحث جديدة:")
        bot.register_next_step_handler(call.message, receive_query)

    elif call.data.startswith("next_") or call.data.startswith("prev_"):
        index = int(call.data.split("_")[1])
        verses = user_queries.get(chat_id, [])

        if call.data.startswith("next_"):
            index += 1
        else:
            index -= 1

        if 0 <= index < len(verses):
            verse = verses[index]
            bot.edit_message_text(
                format_verse(verse, index + 1, len(verses)),
                chat_id,
                call.message.message_id,
                parse_mode="HTML",
                reply_markup=build_navigation(chat_id, index)
            )


def receive_query(message):
    chat_id = message.chat.id
    query = message.text.strip()

    msg = bot.send_message(chat_id, "⏳ جاري جمع جميع الآيات... انتظر قليلاً")

    verses = get_all_pages(query)

    if not verses:
        bot.edit_message_text("❌ لم يتم العثور على نتائج", chat_id, msg.message_id)
        return

    user_queries[chat_id] = verses

    first_verse = verses[0]

    bot.edit_message_text(
        format_verse(first_verse, 1, len(verses)),
        chat_id,
        msg.message_id,
        parse_mode="HTML",
        reply_markup=build_navigation(chat_id, 0)
    )


print("البوت شغال...")
bot.infinity_polling()