import os
import logging
import aiosqlite
from datetime import datetime
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
log = logging.getLogger(__name__)

DB_PATH = "notes.db"
TOKEN = os.getenv("TG_TOKEN")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.commit()

async def add_note(user_id: int, text: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO notes (user_id, text) VALUES (?, ?)", (user_id, text)
        )
        await db.commit()
        return cur.lastrowid

async def list_notes(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT id, text, ts FROM notes WHERE user_id = ? ORDER BY ts DESC",
            (user_id,)
        )
        rows = await cur.fetchall()
        return rows

async def delete_note(user_id: int, note_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "DELETE FROM notes WHERE user_id = ? AND id = ?",
            (user_id, note_id)
        )
        await db.commit()
        return cur.rowcount

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Selamat datang! Saya bot Notebook pribadi.\n"
        "Gunakan:\n"
        "/add <catatan> – simpan catatan\n"
        "/list – lihat semua catatan\n"
        "/del <id> – hapus catatan"
    )

async def add(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    args = ctx.args
    if not args:
        await update.message.reply_text("❌ Gunakan `/add <teks catatan>`")
        return
    text = " ".join(args)
    note_id = await add_note(user_id, text)
    await update.message.reply_text(f"✅ Catatan disimpan (id={note_id})")

async def list_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    rows = await list_notes(user_id)
    if not rows:
        await update.message.reply_text("🗒️ Belum ada catatan.")
        return
    lines = ["🗒️ *Catatan Anda*:"
    ]
    for nid, txt, ts in rows:
        dt = datetime.fromisoformat(ts).strftime("%d-%b %H:%M")
        lines.append(f"`{nid}` – {dt}\n{txt}")
    await update.message.reply_markdown("\n\n".join(lines))

async def delete(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("❌ Gunakan `/del <id>`")
        return
    note_id = int(ctx.args[0])
    removed = await delete_note(user_id, note_id)
    if removed:
        await update.message.reply_text(f"🗑️ Catatan {note_id} dihapus.")
    else:
        await update.message.reply_text(f"⚠️ Tidak menemukan catatan dengan id {note_id}.")

async def main():
    await init_db()
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("list", list_cmd))
    app.add_handler(CommandHandler("del", delete))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, add))

    await app.run_polling()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
