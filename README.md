# Telegram Sales Assistant Bot

A production-ready Python Telegram bot that functions as an automated sales assistant with one-on-one chat focus and comprehensive admin controls.

## Features

### Core Functionality
- **Direct Messaging**: Users can message the bot directly without needing to click /start
- **All Media Support**: Forwards text, photos, videos, voice messages, and documents
- **One-on-One Focus**: Admin chats with one user at a time; other users get NO response when admin is busy
- **Auto-Reply Triggers**: Keyword-based automatic responses work regardless of admin status

### Admin Features
Access the admin panel with `/admin` command:

- **👥 View All Users**: See complete user list with action buttons
- **⚡ Add Triggers**: Create auto-reply messages for keywords
- **📋 View/Delete Triggers**: Manage all trigger keywords
- **💬 Active Chats**: See and manage current conversations
- **📊 View User Chats**: Browse complete chat history
- **🗑️ Delete Chats**: Permanently remove user chat history from database

### Admin Commands
- `/admin` - Open admin panel
- `/addtrigger keyword | response` - Add auto-reply trigger
- `/endchat` - End current active chat

## How It Works

### For Users
1. Send a message directly to the bot (no /start needed)
2. If admin is available, your messages are forwarded to them
3. When admin replies, you receive their response
4. If admin is busy with another user, you get complete silence (no auto-reply)
5. Trigger keywords always work for instant responses

### For Admins
1. Receive notifications when users message
2. Click "Reply" button to start chatting with a user
3. All your messages go directly to that user
4. Other users are completely ignored during your chat
5. Use buttons to switch between users or end chats
6. View and delete chat histories permanently
7. Manage auto-reply triggers for common questions

## Database Structure

SQLite database with 4 tables:
- **users**: User information and registration
- **chats**: Complete message history
- **triggers**: Auto-reply keywords and responses
- **active_chats**: Current admin-user conversations

## Deployment

### Local Development
1. Set environment variables: `BOT_TOKEN` and `ADMIN_IDS`
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python main.py`

### Render.com Deployment
1. Connect your repository
2. Set environment variables in Render dashboard:
   - `BOT_TOKEN`: Your Telegram bot token
   - `ADMIN_IDS`: Comma-separated admin user IDs
   - `RENDER`: Set to `true`
3. Deploy using the included `render.yaml` configuration

## Getting Started

### Get Your Bot Token
1. Open Telegram and search for @BotFather
2. Send `/newbot` command
3. Follow instructions to create your bot
4. Copy the token provided

### Get Your Admin ID
1. Search for @userinfobot on Telegram
2. Send any message
3. Bot replies with your user ID
4. Use this ID in `ADMIN_IDS` environment variable

## Technical Details

- **Framework**: python-telegram-bot v20.7
- **Database**: SQLite3
- **Deployment**: Webhook (Render.com) or Polling (local)
- **Python Version**: 3.11+

## Important Notes

- Admin can only chat with ONE user at a time (focused customer service)
- Other users get ZERO response when admin is busy
- Chat histories can be permanently deleted from database
- All inline buttons are fully functional
- Supports all Telegram media types
- Production-ready with proper error handling
