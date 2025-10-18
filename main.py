import os
import logging
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_IDS = [int(x.strip()) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip()]
IS_RENDER = os.getenv('RENDER', 'false').lower() == 'true'

DB_NAME = 'bot_database.sqlite'


class Database:
    def __init__(self, db_name: str):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                message_id INTEGER,
                admin_message_id INTEGER,
                message_type TEXT,
                content TEXT,
                is_from_user BOOLEAN,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS triggers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT UNIQUE,
                response TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS active_chats (
                user_id INTEGER PRIMARY KEY,
                admin_id INTEGER,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        conn.commit()
        conn.close()

    def add_user(self, user_id: int, username: str, first_name: str, last_name: str):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name))
        conn.commit()
        conn.close()

    def save_message(self, user_id: int, message_id: int, admin_message_id: Optional[int],
                    message_type: str, content: str, is_from_user: bool):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO chats (user_id, message_id, admin_message_id, message_type, content, is_from_user)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, message_id, admin_message_id, message_type, content, is_from_user))
        conn.commit()
        conn.close()

    def get_user_chats(self, user_id: int) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT message_type, content, is_from_user, timestamp
            FROM chats
            WHERE user_id = ?
            ORDER BY timestamp ASC
        ''', (user_id,))
        chats = []
        for row in cursor.fetchall():
            chats.append({
                'message_type': row[0],
                'content': row[1],
                'is_from_user': row[2],
                'timestamp': row[3]
            })
        conn.close()
        return chats

    def delete_user_chats(self, user_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM chats WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()

    def get_all_users(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT user_id, username, first_name, last_name, created_at FROM users ORDER BY created_at DESC')
        users = []
        for row in cursor.fetchall():
            users.append({
                'user_id': row[0],
                'username': row[1],
                'first_name': row[2],
                'last_name': row[3],
                'created_at': row[4]
            })
        conn.close()
        return users

    def add_trigger(self, keyword: str, response: str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('INSERT INTO triggers (keyword, response) VALUES (?, ?)', (keyword, response))
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_all_triggers(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, keyword, response FROM triggers ORDER BY created_at DESC')
        triggers = []
        for row in cursor.fetchall():
            triggers.append({
                'id': row[0],
                'keyword': row[1],
                'response': row[2]
            })
        conn.close()
        return triggers

    def delete_trigger(self, trigger_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM triggers WHERE id = ?', (trigger_id,))
        conn.commit()
        conn.close()

    def check_trigger(self, message: str) -> Optional[str]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT response FROM triggers WHERE keyword = ?', (message.lower().strip(),))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    def start_active_chat(self, user_id: int, admin_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT OR REPLACE INTO active_chats (user_id, admin_id) VALUES (?, ?)', (user_id, admin_id))
        conn.commit()
        conn.close()

    def end_active_chat(self, user_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM active_chats WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()

    def get_active_chat_user(self, admin_id: int) -> Optional[int]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT user_id FROM active_chats WHERE admin_id = ?', (admin_id,))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    def is_chat_active(self, user_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1 FROM active_chats WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        conn.close()
        return result is not None


db = Database(DB_NAME)


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    if is_admin(user.id):
        await update.message.reply_text(
            "Welcome Admin! Use /admin to access the admin panel."
        )
    else:
        db.add_user(user.id, user.username, user.first_name, user.last_name)
        await update.message.reply_text(
            "Hello! Send me a message and our team will assist you shortly."
        )


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        return
    
    keyboard = [
        [InlineKeyboardButton("👥 View All Users", callback_data="admin_users")],
        [InlineKeyboardButton("⚡ Add Trigger Message", callback_data="admin_add_trigger")],
        [InlineKeyboardButton("📋 View/Delete Triggers", callback_data="admin_view_triggers")],
        [InlineKeyboardButton("💬 Active Chats", callback_data="admin_active_chats")],
        [InlineKeyboardButton("📊 View User Chats", callback_data="admin_user_chats")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🔧 Admin Panel\n\nSelect an option:",
        reply_markup=reply_markup
    )


async def handle_user_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message = update.message
    
    if is_admin(user.id):
        active_user_id = db.get_active_chat_user(user.id)
        if active_user_id:
            await send_admin_reply_to_user(update, context, active_user_id)
        return
    
    db.add_user(user.id, user.username, user.first_name, user.last_name)
    
    if message.text:
        trigger_response = db.check_trigger(message.text)
        if trigger_response:
            await message.reply_text(trigger_response)
            db.save_message(user.id, message.message_id, None, 'text', message.text, True)
            return
    
    if not db.is_chat_active(user.id):
        await forward_to_admin(update, context)
    else:
        await forward_to_admin(update, context)


async def forward_to_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message = update.message
    
    user_info = f"👤 From: {user.first_name or ''} {user.last_name or ''}"
    if user.username:
        user_info += f" (@{user.username})"
    user_info += f"\n🆔 ID: {user.id}"
    
    keyboard = [
        [InlineKeyboardButton("💬 Reply", callback_data=f"reply_{user.id}")],
        [InlineKeyboardButton("📊 View Chats", callback_data=f"view_chats_{user.id}")],
        [InlineKeyboardButton("🗑️ Delete Chats", callback_data=f"delete_chats_{user.id}")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=user_info,
                reply_markup=reply_markup
            )
            
            if message.text:
                admin_msg = await context.bot.send_message(chat_id=admin_id, text=message.text)
                db.save_message(user.id, message.message_id, admin_msg.message_id, 'text', message.text, True)
            elif message.photo:
                admin_msg = await context.bot.send_photo(
                    chat_id=admin_id,
                    photo=message.photo[-1].file_id,
                    caption=message.caption
                )
                db.save_message(user.id, message.message_id, admin_msg.message_id, 'photo', message.caption or '', True)
            elif message.video:
                admin_msg = await context.bot.send_video(
                    chat_id=admin_id,
                    video=message.video.file_id,
                    caption=message.caption
                )
                db.save_message(user.id, message.message_id, admin_msg.message_id, 'video', message.caption or '', True)
            elif message.voice:
                admin_msg = await context.bot.send_voice(chat_id=admin_id, voice=message.voice.file_id)
                db.save_message(user.id, message.message_id, admin_msg.message_id, 'voice', '', True)
            elif message.document:
                admin_msg = await context.bot.send_document(
                    chat_id=admin_id,
                    document=message.document.file_id,
                    caption=message.caption
                )
                db.save_message(user.id, message.message_id, admin_msg.message_id, 'document', message.caption or '', True)
        except Exception as e:
            logger.error(f"Error forwarding to admin {admin_id}: {e}")


async def send_admin_reply_to_user(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int):
    message = update.message
    
    try:
        if message.text:
            await context.bot.send_message(chat_id=user_id, text=message.text)
            db.save_message(user_id, message.message_id, None, 'text', message.text, False)
        elif message.photo:
            await context.bot.send_photo(
                chat_id=user_id,
                photo=message.photo[-1].file_id,
                caption=message.caption
            )
            db.save_message(user_id, message.message_id, None, 'photo', message.caption or '', False)
        elif message.video:
            await context.bot.send_video(
                chat_id=user_id,
                video=message.video.file_id,
                caption=message.caption
            )
            db.save_message(user_id, message.message_id, None, 'video', message.caption or '', False)
        elif message.voice:
            await context.bot.send_voice(chat_id=user_id, voice=message.voice.file_id)
            db.save_message(user_id, message.message_id, None, 'voice', '', False)
        elif message.document:
            await context.bot.send_document(
                chat_id=user_id,
                document=message.document.file_id,
                caption=message.caption
            )
            db.save_message(user_id, message.message_id, None, 'document', message.caption or '', False)
        
        await message.reply_text("✅ Message sent to user!")
    except Exception as e:
        await message.reply_text(f"❌ Error sending message: {str(e)}")


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        return
    
    data = query.data
    
    if data == "admin_users":
        await show_all_users(query, context)
    elif data == "admin_add_trigger":
        await query.message.reply_text(
            "To add a trigger, send a message in this format:\n\n"
            "/addtrigger keyword | response\n\n"
            "Example: /addtrigger hello | Hello! How can I help you today?"
        )
    elif data == "admin_view_triggers":
        await show_triggers(query, context)
    elif data == "admin_active_chats":
        await show_active_chats(query, context)
    elif data == "admin_user_chats":
        await show_users_for_chat_view(query, context)
    elif data.startswith("reply_"):
        user_id = int(data.split("_")[1])
        db.start_active_chat(user_id, query.from_user.id)
        await query.message.reply_text(
            f"✅ Now chatting with user {user_id}\n\n"
            "All your messages will be sent to this user.\n"
            "Use /endchat to stop chatting."
        )
    elif data.startswith("end_chat_"):
        user_id = int(data.split("_")[2])
        db.end_active_chat(user_id)
        await query.message.reply_text(f"✅ Chat with user {user_id} ended.")
    elif data.startswith("view_chats_"):
        user_id = int(data.split("_")[2])
        await show_user_chat_history(query, context, user_id)
    elif data.startswith("delete_chats_"):
        user_id = int(data.split("_")[2])
        keyboard = [
            [InlineKeyboardButton("✅ Yes, Delete", callback_data=f"confirm_delete_{user_id}")],
            [InlineKeyboardButton("❌ Cancel", callback_data="admin_users")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text(
            f"⚠️ Are you sure you want to delete ALL chat history for user {user_id}?\n\n"
            "This action cannot be undone!",
            reply_markup=reply_markup
        )
    elif data.startswith("confirm_delete_"):
        user_id = int(data.split("_")[2])
        db.delete_user_chats(user_id)
        await query.message.reply_text(f"✅ All chats for user {user_id} have been permanently deleted.")
    elif data.startswith("delete_trigger_"):
        trigger_id = int(data.split("_")[2])
        db.delete_trigger(trigger_id)
        await query.message.reply_text("✅ Trigger deleted successfully!")
        await show_triggers(query, context)
    elif data == "back_admin":
        keyboard = [
            [InlineKeyboardButton("👥 View All Users", callback_data="admin_users")],
            [InlineKeyboardButton("⚡ Add Trigger Message", callback_data="admin_add_trigger")],
            [InlineKeyboardButton("📋 View/Delete Triggers", callback_data="admin_view_triggers")],
            [InlineKeyboardButton("💬 Active Chats", callback_data="admin_active_chats")],
            [InlineKeyboardButton("📊 View User Chats", callback_data="admin_user_chats")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text("🔧 Admin Panel\n\nSelect an option:", reply_markup=reply_markup)


async def show_all_users(query, context):
    users = db.get_all_users()
    
    if not users:
        await query.message.edit_text("No users found.")
        return
    
    text = "👥 All Users:\n\n"
    keyboard = []
    
    for user in users[:10]:
        name = f"{user['first_name'] or ''} {user['last_name'] or ''}".strip()
        username = f"@{user['username']}" if user['username'] else ''
        text += f"• {name} {username} (ID: {user['user_id']})\n"
        
        keyboard.append([
            InlineKeyboardButton(f"Chat with {user['user_id']}", callback_data=f"reply_{user['user_id']}"),
            InlineKeyboardButton("📊", callback_data=f"view_chats_{user['user_id']}"),
            InlineKeyboardButton("🗑️", callback_data=f"delete_chats_{user['user_id']}"),
        ])
    
    keyboard.append([InlineKeyboardButton("« Back", callback_data="back_admin")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(text, reply_markup=reply_markup)


async def show_triggers(query, context):
    triggers = db.get_all_triggers()
    
    if not triggers:
        keyboard = [[InlineKeyboardButton("« Back", callback_data="back_admin")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text("No triggers found.", reply_markup=reply_markup)
        return
    
    text = "⚡ Auto-Reply Triggers:\n\n"
    keyboard = []
    
    for trigger in triggers:
        text += f"• {trigger['keyword']} → {trigger['response'][:30]}...\n"
        keyboard.append([
            InlineKeyboardButton(f"❌ Delete '{trigger['keyword']}'", callback_data=f"delete_trigger_{trigger['id']}")
        ])
    
    keyboard.append([InlineKeyboardButton("« Back", callback_data="back_admin")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(text, reply_markup=reply_markup)


async def show_active_chats(query, context):
    active_user = db.get_active_chat_user(query.from_user.id)
    
    if active_user:
        keyboard = [
            [InlineKeyboardButton("End Chat", callback_data=f"end_chat_{active_user}")],
            [InlineKeyboardButton("« Back", callback_data="back_admin")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(
            f"💬 Active Chat:\n\nYou are currently chatting with user {active_user}",
            reply_markup=reply_markup
        )
    else:
        keyboard = [[InlineKeyboardButton("« Back", callback_data="back_admin")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text("No active chats.", reply_markup=reply_markup)


async def show_users_for_chat_view(query, context):
    users = db.get_all_users()
    
    if not users:
        await query.message.edit_text("No users found.")
        return
    
    text = "Select a user to view chat history:\n\n"
    keyboard = []
    
    for user in users[:10]:
        name = f"{user['first_name'] or ''} {user['last_name'] or ''}".strip()
        keyboard.append([
            InlineKeyboardButton(f"{name} ({user['user_id']})", callback_data=f"view_chats_{user['user_id']}")
        ])
    
    keyboard.append([InlineKeyboardButton("« Back", callback_data="back_admin")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(text, reply_markup=reply_markup)


async def show_user_chat_history(query, context, user_id: int):
    chats = db.get_user_chats(user_id)
    
    if not chats:
        keyboard = [[InlineKeyboardButton("« Back", callback_data="admin_user_chats")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(
            f"No chat history for user {user_id}",
            reply_markup=reply_markup
        )
        return
    
    text = f"📊 Chat History for User {user_id}:\n\n"
    
    for chat in chats[-20:]:
        sender = "User" if chat['is_from_user'] else "Admin"
        content = chat['content'][:50] if chat['content'] else f"[{chat['message_type']}]"
        text += f"{sender}: {content}\n"
    
    keyboard = [
        [InlineKeyboardButton("🗑️ Delete All", callback_data=f"delete_chats_{user_id}")],
        [InlineKeyboardButton("« Back", callback_data="admin_user_chats")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(text, reply_markup=reply_markup)


async def add_trigger_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    if not context.args:
        await update.message.reply_text(
            "Usage: /addtrigger keyword | response\n\n"
            "Example: /addtrigger hello | Hello! How can I help you?"
        )
        return
    
    text = ' '.join(context.args)
    if '|' not in text:
        await update.message.reply_text("Please use the format: /addtrigger keyword | response")
        return
    
    keyword, response = text.split('|', 1)
    keyword = keyword.strip().lower()
    response = response.strip()
    
    if db.add_trigger(keyword, response):
        await update.message.reply_text(f"✅ Trigger added!\n\nKeyword: {keyword}\nResponse: {response}")
    else:
        await update.message.reply_text(f"❌ Trigger '{keyword}' already exists!")


async def end_chat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    active_user = db.get_active_chat_user(update.effective_user.id)
    
    if active_user:
        db.end_active_chat(active_user)
        await update.message.reply_text(f"✅ Chat with user {active_user} ended.")
    else:
        await update.message.reply_text("❌ You have no active chat.")


def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN not found! Please set it in environment variables.")
        return
    
    if not ADMIN_IDS:
        logger.error("ADMIN_IDS not found! Please set it in environment variables.")
        return
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("addtrigger", add_trigger_command))
    application.add_handler(CommandHandler("endchat", end_chat_command))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_user_message))
    
    logger.info("Bot is starting...")
    
    if IS_RENDER:
        PORT = int(os.getenv('PORT', 5000))
        WEBHOOK_URL = os.getenv('RENDER_EXTERNAL_URL', '')
        
        if WEBHOOK_URL:
            webhook_url = f"{WEBHOOK_URL}/{BOT_TOKEN}"
            application.run_webhook(
                listen="0.0.0.0",
                port=PORT,
                url_path=BOT_TOKEN,
                webhook_url=webhook_url
            )
            logger.info(f"Bot started with webhook on port {PORT}")
        else:
            logger.error("RENDER_EXTERNAL_URL not set!")
    else:
        application.run_polling(allowed_updates=Update.ALL_TYPES)
        logger.info("Bot started with polling")


if __name__ == '__main__':
    main()
