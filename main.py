
import os
import base64
import asyncio
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from openai import OpenAI

BOT_TOKEN = os.environ["BOT_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
WEBHOOK_PATH = os.environ["WEBHOOK_PATH"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
RENDER_URL = os.environ["RENDER_EXTERNAL_URL"]
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

ai = OpenAI(api_key=OPENAI_API_KEY)

INSTRUCTIONS = """
أنت مساعد تعليمي لمنصة QUREO.
اشرح أسئلة البرمجة باللغة العربية المصرية.
اقرأ السؤال من الصورة أو النص.
قدم الإجابة الصحيحة مع شرح مبسط وخطوات الحل.
إذا كانت الصورة غير واضحة اطلب صورة أوضح.
لا تطلب كلمة مرور الطالب.
"""

def solve(question, image_url=None):
    content = [{"type": "input_text", "text": INSTRUCTIONS + "\n" + question}]

    if image_url:
        content.append({
            "type": "input_image",
            "image_url": image_url
        })

    response = ai.responses.create(
        model=MODEL,
        input=[{"role": "user", "content": content}]
    )
    return response.output_text

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بك في QUREO Solver 🤖\n"
        "ابعت سؤال البرمجة أو صورة السؤال وسأشرح لك الحل."
    )

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("جاري حل السؤال...")
    try:
        answer = await asyncio.to_thread(solve, update.message.text)
        await update.message.reply_text(answer[:4000])
    except Exception:
        await update.message.reply_text("حصل خطأ. حاول مرة أخرى.")

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("جاري قراءة الصورة وحل السؤال...")
    try:
        photo = update.message.photo[-1]
        tg_file = await context.bot.get_file(photo.file_id)
        image_bytes = await tg_file.download_as_bytearray()

        encoded = base64.b64encode(bytes(image_bytes)).decode("utf-8")
        image_url = f"data:image/jpeg;base64,{encoded}"

        answer = await asyncio.to_thread(
            solve,
            update.message.caption or "اقرأ السؤال الموجود في الصورة وحله.",
            image_url
        )
        await update.message.reply_text(answer[:4000])
    except Exception:
        await update.message.reply_text("لم أستطع قراءة الصورة. جرب صورة أوضح.")

def main():
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler)
    )

    application.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", "10000")),
        url_path=WEBHOOK_PATH,
        webhook_url=f"{RENDER_URL.rstrip('/')}/{WEBHOOK_PATH}",
        secret_token=WEBHOOK_SECRET,
        drop_pending_updates=True,
    )

if __name__ == "__main__":
    main()

