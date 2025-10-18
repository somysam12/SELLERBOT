# Telegram Sales Assistant Bot

## Project Overview
A production-ready Python Telegram bot that functions as an automated sales assistant with one-on-one admin chat focus, complete user management, and silent ignore functionality for busy states.

**Status**: Active and running
**Created**: October 18, 2025
**Tech Stack**: Python 3.11, python-telegram-bot 20.7, SQLite3

## Features Implemented
- Direct messaging support (no /start required)
- Multi-media message forwarding (text, photos, videos, voice, documents)
- One-on-one chat focus (admin talks to one user at a time)
- Silent ignore (other users get NO response when admin is busy)
- Full admin panel with functional inline buttons
- User navigation system
- Complete chat deletion from database
- Auto-reply trigger system with keyword management
- Webhook support for Render.com deployment
- Polling mode for local development

## Project Structure
```
.
├── main.py              # Main bot application with integrated database
├── requirements.txt     # Python dependencies
├── render.yaml         # Render.com deployment configuration
├── README.md           # User documentation
├── replit.md           # Project memory and documentation
└── bot_database.sqlite # SQLite database (auto-created)
```

## Database Schema
- **users**: user_id, username, first_name, last_name, created_at
- **chats**: id, user_id, message_id, admin_message_id, message_type, content, is_from_user, timestamp
- **triggers**: id, keyword (unique), response, created_at
- **active_chats**: user_id (primary key), admin_id, started_at

## Environment Variables
- `BOT_TOKEN`: Telegram bot API token (required)
- `ADMIN_IDS`: Comma-separated admin user IDs (required)
- `RENDER`: Set to "true" for Render.com deployment (optional)

## Admin Commands
- `/admin` - Open admin panel
- `/addtrigger keyword | response` - Add auto-reply trigger
- `/endchat` - End current active chat
- `/start` - Initial greeting

## Recent Changes
**October 18, 2025**:
- Initial project setup with Python 3.11
- Created complete bot implementation in single main.py file
- Implemented SQLite database with 4 tables
- Added all admin panel features with working buttons
- Configured workflow for local polling mode
- Added Render.com webhook support
- Created comprehensive documentation

## User Preferences
None specified yet.

## Deployment Notes
- **Local Mode**: Bot runs in polling mode (current)
- **Render.com**: Automatically switches to webhook mode when RENDER=true
- Port 5000 is used for webhook server
- All secrets managed through Replit Secrets (secure)

## Key Bot Behaviors
1. Users can message directly without /start
2. When admin is busy: other users get ZERO response
3. Trigger keywords work regardless of admin status
4. Admin can switch between users using buttons
5. Chat histories can be permanently deleted
6. All media types are supported and forwarded

## Future Enhancement Ideas
- User blocking/unblocking
- Chat analytics dashboard
- Broadcast messaging to all users
- Scheduled auto-replies
- File storage for reusable media responses
