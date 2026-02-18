import os
import requests
from flask import Flask, request, jsonify
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Токен бота от @BotFather
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

# URL твоей Supabase Edge Function
EDGE_FUNCTION_URL = os.getenv("EDGE_FUNCTION_URL", "")

app = Flask(__name__)

# Хранилище сессий (в памяти для простоты)
chat_history = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я ИИ-бот. Задай мне любой вопрос!")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    message_text = update.message.text

    # Отправляем запрос на Edge Function
    try:
        response = requests.post(
            EDGE_FUNCTION_URL,
            json={
                "message": message_text,
                "chat_id": str(user_id),
                "history": chat_history.get(str(user_id), [])
            },
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        response.raise_for_status()
        data = response.json()

        ai_response = data.get("response", "Ошибка: нет ответа от ИИ")
        
        # Сохраняем историю переписки
        if str(user_id) not in chat_history:
            chat_history[str(user_id)] = []
        chat_history[str(user_id)].append({"role": "user", "content": message_text})
        chat_history[str(user_id)].append({"role": "assistant", "content": ai_response})

        await update.message.reply_text(ai_response)

    except requests.exceptions.RequestException as e:
        await update.message.reply_text(f"Ошибка соединения с сервером: {str(e)}")
    except Exception as e:
        await update.message.reply_text(f"Произошла ошибка: {str(e)}")

def main():
    if not TELEGRAM_BOT_TOKEN:
        print("Ошибка: не указан TELEGRAM_BOT_TOKEN")
        return
    if not EDGE_FUNCTION_URL:
        print("Ошибка: не указан EDGE_FUNCTION_URL")
        return

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
