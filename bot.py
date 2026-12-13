"""248 private-chat utility bot. Python standard library only."""
import json
import os
import time
from collections import OrderedDict
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

USERNAME = "X248_Utility_Bot"
NAME = "248"
ABOUT = "Count words and characters, clean up spacing and remove duplicate lines right in Telegram."
DESCRIPTION = (
    "248 helps you edit text in Telegram. Count words, characters and lines, "
    "tidy up extra spaces or remove duplicate lines from a list. "
    "Tap Start, choose a tool and paste your text. No sign-up required."
)
TOOLS = {
    "count": ("Count text", "Paste text to count words, characters and lines."),
    "spaces": ("Clean spacing", "Paste text to trim each line and replace repeated spaces or tabs with one space."),
    "unique": ("Remove duplicates", "Paste a list, one item per line. I'll keep the first copy, ignoring case and surrounding spaces."),
}
KEYBOARD = {"keyboard": [[{"text": label}] for label, _ in TOOLS.values()],
            "resize_keyboard": True, "is_persistent": True}
COMMANDS = [{"command": key, "description": label} for key, label in {
    "start": "Show the three tools", **{k: v[0] for k, v in TOOLS.items()},
    "help": "See examples", "cancel": "Clear your selection",
    "privacy": "How text is handled"}.items()]
WELCOME = ("Welcome to 248! Choose a tool below, then paste your text.\n\n"
           "Count text · Get word, character and line totals.\n"
           "Clean spacing · Fix extra spaces and tabs.\n"
           "Remove duplicates · Keep each list item once.\n\n"
           "You can also send text now for an instant count.")
HELP = ("/count Hello world → 2 words, 11 characters\n"
        "/spaces Red   blue → Red blue\n"
        "/unique Apple\nPear\napple\n→ Apple and Pear on separate lines\n\n"
        "Choose a tool for each edit. Selections last 10 minutes. "
        "Use /cancel to reset or /start to see the menu.")
pending = OrderedDict()


def transform(tool, value):
    lines = value.split("\n")
    if tool == "count":
        return (f"Words: {len(value.split())}\nCharacters including spaces: {len(value)}"
                f"\nCharacters without whitespace: {sum(not c.isspace() for c in value)}"
                f"\nLines: {len(lines)}")
    if tool == "spaces":
        return "\n".join(" ".join(line.split()) for line in lines).strip()
    items = {}
    for line in lines:
        item = line.strip()
        if item:
            items.setdefault(item.casefold(), item)
    return "\n".join(items.values())


def reply(chat, text):
    now = time.monotonic()
    while pending and next(iter(pending.values()))[1] <= now:
        pending.popitem(last=False)
    if not text or not text.strip():
        return "Please send a text message or use /help for examples."
    label = text.strip()
    tool = next((k for k, (name, _) in TOOLS.items() if name == label), None)
    if label.startswith("/"):
        parts = label.split(maxsplit=1)
        cmd = parts[0][1:].split("@")[0].lower()
        if cmd in ("start", "cancel", "help", "privacy"):
            pending.pop(chat, None)
            return {"start": WELCOME, "cancel": "Selection cleared.\n\n" + WELCOME,
                    "help": HELP, "privacy": "I process text in memory without saving messages. "
                    "Telegram handles chat history. Avoid sending sensitive text."}[cmd]
        if cmd not in TOOLS:
            return "Unknown command. Use /help for examples or /start for the menu."
        tool = cmd
        text = parts[1] if len(parts) > 1 else ""
    elif tool:
        text = ""
    selected = pending.pop(chat, ("count", 0))[0]
    if not text:
        if len(pending) >= 10000:
            pending.popitem(last=False)
        pending[chat] = (tool, now + 600)
        return TOOLS[tool][1]
    return transform(tool or selected, text)


class ApiError(Exception):
    def __init__(self, code, delay=0):
        self.code, self.delay = code, delay
        super().__init__(f"Telegram API error {code}")


def api(method, **data):
    url = f"https://api.telegram.org/bot{os.environ['BOT_TOKEN'].strip()}/{method}"
    mime = "application/json"
    body = json.dumps(data).encode()
    if method == "setMyProfilePhoto":
        boundary = "Boundary248Profile"
        mime = "multipart/form-data; boundary=" + boundary
        body = (b'--Boundary248Profile\r\nContent-Disposition: form-data; name="photo"\r\n\r\n'
                b'{"type":"static","photo":"attach://avatar"}\r\n'
                b'--Boundary248Profile\r\nContent-Disposition: form-data; name="avatar"; filename="248.jpg"\r\n'
                b'Content-Type: image/jpeg\r\n\r\n' +
                Path(__file__).with_name("avatar.jpg").read_bytes() + b"\r\n--Boundary248Profile--\r\n")
    try:
        with urlopen(Request(url, body, {"Content-Type": mime}), timeout=45) as response:
            payload = json.load(response)
    except HTTPError as exc:
        try:
            payload = json.load(exc)
        except ValueError:
            raise ApiError(exc.code) from None
    if not payload["ok"]:
        raise ApiError(payload["error_code"], payload.get("parameters", {}).get("retry_after", 0))
    return payload["result"]


def configure():
    me = api("getMe")
    if me["username"].lower() != USERNAME.lower():
        raise SystemExit("BOT_TOKEN belongs to another bot.")
    if api("getWebhookInfo")["url"]:
        raise SystemExit("An active webhook prevents polling.")
    for field, key, value in [("Name", "name", NAME), ("ShortDescription", "short_description", ABOUT),
                              ("Description", "description", DESCRIPTION), ("Commands", "commands", COMMANDS),
                              ("ProfilePhoto", None, None)]:
        try:
            if key is None:
                if not api("getUserProfilePhotos", user_id=me["id"], limit=1)["total_count"]:
                    api("setMyProfilePhoto")
            else:
                current = api("getMy" + field)
                if (current if field == "Commands" else current[key]) != value:
                    api("setMy" + field, **{key: value})
        except (ApiError, OSError, ValueError) as exc:
            print("Profile warning", field, getattr(exc, "code", type(exc).__name__), flush=True)


def run():
    if not os.getenv("BOT_TOKEN", "").strip():
        raise SystemExit("Set BOT_TOKEN in the host's secret settings.")
    offset = 0
    ready = False
    while True:
        try:
            if not ready:
                configure()
                ready = True
                print("248 is polling", flush=True)
            for update in api("getUpdates", offset=offset, timeout=30, allowed_updates=["message"]):
                msg = update.get("message", {})
                if msg.get("chat", {}).get("type") == "private":
                    chat = msg["chat"]["id"]
                    result = reply(chat, msg.get("text"))
                    while True:
                        try:
                            api("sendMessage", chat_id=chat, text=result, reply_markup=KEYBOARD,
                                link_preview_options={"is_disabled": True})
                            break
                        except ApiError as exc:
                            if exc.code in (400, 403):
                                print("Delivery skipped", exc.code, flush=True)
                                break
                            if exc.code != 429 and exc.code < 500:
                                raise
                            time.sleep(exc.delay or 3)
                        except (OSError, ValueError):
                            time.sleep(3)
                offset = update["update_id"] + 1
        except ApiError as exc:
            if exc.code in (401, 404, 409):
                raise SystemExit(f"Telegram error {exc.code}. Check token and duplicate pollers.") from None
            time.sleep(exc.delay or 5)
        except (OSError, ValueError):
            time.sleep(5)


if __name__ == "__main__":
    run()
