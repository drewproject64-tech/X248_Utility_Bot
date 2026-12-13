# 248 · @X248_Utility_Bot

Three English text tools in private Telegram chats. Count words, characters and lines, normalize spacing or remove duplicate lines while retaining the first spelling. Send text directly for a count or choose a tool first. After each result the default is counting again. /help lists examples and /cancel clears a selection.

## Run one instance

1. Register or select @X248_Utility_Bot in [BotFather](https://t.me/BotFather). Keep its token secret.
2. On an always-on Python 3.11+ host, set BOT_TOKEN as a secret environment variable. On Render use a Background Worker linked to this repository on main. Use build command `python -m unittest -v` and start command `python bot.py`. Review hosting costs before deploying. No pip dependencies.
3. Stop any previous polling instance. If a webhook is active the bot refuses to replace it. It also refuses tokens for other usernames.
4. Check the startup logs for profile warnings. On startup the bot syncs the default name, About, description and command menu and uploads avatar.jpg only if the profile has no photo. Check localized overrides separately in BotFather.

## Verify before advertising

Open [248](https://t.me/X248_Utility_Bot) on mobile and desktop. Check the photo and profile, send /start, test each button with the examples in /help, then try /cancel and a fresh chat. Keep the worker running. Match ad language and content to this English service and follow [Telegram Ads guidelines](https://ads.telegram.org/guidelines). Review is up to Telegram.

Example ad copy

Count words and characters, clean up extra spaces and remove duplicate lines with 248. Choose a tool and paste your text in Telegram.

## Privacy

The bot processes text in memory without a database or message logging. Telegram handles chat history. Selections expire after 10 minutes or a restart. Avoid sending sensitive text.
