#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Harsh Sticker Bot — Advanced Telegram Sticker Bot (Termux ready)
============================================================
Telegram pack link bhejo → Telegram clone pack ya WhatsApp pack banao.

Features (Harsh Sticker APK + purane bot.py ka upgrade):
  • Telegram clone (static + animated + video) — custom title + fancy fonts
  • WhatsApp convert (Harsh Sticker logic: 512x512 WebP, animated WebP via FFmpeg,
    auto-split packs, sticker.json + tray icon + ZIP)
  • Per-user Settings: default output (Ask / Telegram / WhatsApp),
    custom pack name, 12 font styles, default emoji, WhatsApp pack size
  • Help + Stats + Admin panel + Broadcast
  • Agar user ne default output set kiya hai to seedha wahi banega,
    warna har link par bot puchega: Telegram ya WhatsApp?

Run (Termux):
  pkg install python ffmpeg -y
  pip install -r requirements.txt
  python bot.py
"""

import asyncio
import html
import json
import logging
import os
import random
import re
import shutil
import string
import time
import zipfile

# Must happen BEFORE importing pyrogram (needed on newer Python versions).
LOOP = asyncio.new_event_loop()
asyncio.set_event_loop(LOOP)

import aiohttp
from pyrogram import Client, filters, idle
from rich.align import Align
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.text import Text

try:
    from PIL import Image  # type: ignore
    HAS_PIL = True
except Exception:
    HAS_PIL = False

# ───────────────────────────── CONFIG ─────────────────────────────
# API_ID / API_HASH: https://my.telegram.org  |  BOT_TOKEN: @BotFather
API_ID = int(os.getenv("API_ID", "0"))          # ya yahan apna api_id likho
API_HASH = os.getenv("API_HASH", "YOUR_API_HASH_HERE")
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

OWNER_ID = int(os.getenv("OWNER_ID", "1763060393"))
BOT_USERNAME = "HarshStickerBot"                   # getMe se auto-refresh hoga
DEFAULT_PACK_NAME = os.getenv("DEFAULT_PACK_NAME", "Harshu")
PACK_PREFIX = os.getenv("PACK_PREFIX", "harshu")
DEV_URL = "https://t.me/pmharsh"
STICKPICK_URL = "https://github.com/Dev-Harshupadhyay/TELEGRAM-STICKER-BOT"

MAX_STATIC = 120
MAX_MOVING = 50                                 # animated / video (Telegram limit)
WA_MAX_PER_PACK = 50                            # WhatsApp hard max
WA_DEFAULT_SIZE = 30                            # Harsh Sticker default

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "bot_data.json")
WA_TEMP = os.path.join(BASE_DIR, "wa_temp")

BLUE, GREEN, RED = "primary", "success", "danger"

LINK_RE = re.compile(
    r"(?:https?://)?(?:t|telegram)\.me/addstickers/([A-Za-z0-9_]{1,64})", re.I
)

FFMPEG = shutil.which("ffmpeg")

# ─────────────────────────── TERMINAL UI ──────────────────────────
console = Console(highlight=False)

BANNER = r"""
██╗  ██╗ █████╗ ██████╗ ███████╗██╗  ██╗    ███████╗████████╗██╗ ██████╗██╗  ██╗███████╗██████╗
██║  ██║██╔══██╗██╔══██╗██╔════╝██║  ██║    ██╔════╝╚══██╔══╝██║██╔════╝██║ ██╔╝██╔════╝██╔══██╗
███████║███████║██║  ██║███████╗███████║    ███████╗   ██║   ██║██║     █████╔╝ █████╗  ██████╔╝
██╔══██║██╔══██║██║  ██║╚════██║██╔══██║    ╚════██║   ██║   ██║██║     ██╔═██╗ ██╔══╝  ██╔══██╗
██║  ██║██║  ██║██████╔╝███████║██║  ██║    ███████║   ██║   ██║╚██████╗██║  ██╗███████╗██║  ██║
╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝    ╚══════╝   ╚═╝   ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝
"""


def log_ok(msg):
    console.print(f"[bold green]✔ {time.strftime('%H:%M:%S')}[/] [green]{escape(str(msg))}[/]")


def log_info(msg):
    console.print(f"[bold blue]➜ {time.strftime('%H:%M:%S')}[/] [blue]{escape(str(msg))}[/]")


def log_err(msg):
    text = str(msg)
    if BOT_TOKEN:
        text = text.replace(BOT_TOKEN, "<token>")
    console.print(f"[bold red]✖ {time.strftime('%H:%M:%S')}[/] [red]{escape(text)}[/]")


class RedLogHandler(logging.Handler):
    """Show library warnings/errors in red."""

    def emit(self, record):
        log_err(f"{record.name}: {record.getMessage()}")


logging.basicConfig(level=logging.WARNING, handlers=[RedLogHandler()])


def show_banner():
    console.clear()
    art = Text(BANNER.strip("\n"), style="bold green", no_wrap=True, overflow="crop")
    console.print(
        Panel(
            Align.center(art),
            title="[bold red]🚩 Jai Shree Ram 🚩[/]",
            subtitle="[bold green]Advanced Sticker Bot • Telegram + WhatsApp[/]",
            border_style="bold blue",
        )
    )


def make_progress():
    return Progress(
        TextColumn("[bold blue]{task.description}"),
        BarColumn(
            bar_width=None,
            style="blue",
            complete_style="blue",
            finished_style="green",
            pulse_style="blue",
        ),
        TextColumn("[green]{task.completed:.0f}/{task.total:.0f}"),
        console=console,
    )


# ───────────────────────────── FONTS ──────────────────────────────
# Unicode fancy fonts — Telegram pack title mein use hote hain.
# Non-ASCII (Hindi, emoji) jaise hi rehte hain.

def _range_map(start_char, start_code, count=26):
    return {chr(ord(start_char) + i): chr(start_code + i) for i in range(count)}


def _digit_map(start_code):
    return {str(i): chr(start_code + i) for i in range(10)}


def _convert(text, upper_map, lower_map, digit_map=None):
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(upper_map.get(ch, ch))
        elif "a" <= ch <= "z":
            out.append(lower_map.get(ch, ch))
        elif "0" <= ch <= "9" and digit_map:
            out.append(digit_map.get(ch, ch))
        else:
            out.append(ch)
    return "".join(out)


def _font_bold(t):
    return _convert(t, _range_map("A", 0x1D400), _range_map("a", 0x1D41A), _digit_map(0x1D7CE))


def _font_italic(t):
    up = _range_map("A", 0x1D434)
    up["H"] = "ℎ"  # Planck constant
    lo = _range_map("a", 0x1D44E)
    lo["h"] = "ℎ"
    return _convert(t, up, lo)


def _font_bold_italic(t):
    return _convert(t, _range_map("A", 0x1D468), _range_map("a", 0x1D482))


def _font_mono(t):
    return _convert(t, _range_map("A", 0x1D670), _range_map("a", 0x1D68A), _digit_map(0x1D7F6))


def _font_double(t):
    up = _range_map("A", 0x1D538)
    up.update({"C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ"})
    lo = _range_map("a", 0x1D552)
    return _convert(t, up, lo, _digit_map(0x1D7D8))


def _font_script(t):
    up = _range_map("A", 0x1D49C)
    up.update({"B": "ℬ", "E": "ℰ", "F": "ℱ", "H": "ℋ", "I": "ℐ", "L": "ℒ", "M": "ℳ", "R": "ℛ"})
    lo = _range_map("a", 0x1D4B6)
    lo.update({"e": "ℯ", "g": "ℊ", "o": "ℴ"})
    return _convert(t, up, lo)


def _font_sans(t):
    return _convert(t, _range_map("A", 0x1D5A0), _range_map("a", 0x1D5BA), _digit_map(0x1D7E2))


def _font_sans_bold(t):
    return _convert(t, _range_map("A", 0x1D5D4), _range_map("a", 0x1D5EE), _digit_map(0x1D7EC))


def _font_sans_italic(t):
    return _convert(t, _range_map("A", 0x1D608), _range_map("a", 0x1D622))


def _font_circled(t):
    up = _range_map("A", 0x24B6)
    lo = _range_map("a", 0x24D0)
    dg = {"0": "⓪"}
    for i in range(1, 10):
        dg[str(i)] = chr(0x2460 + i - 1)
    return _convert(t, up, lo, dg)


def _font_fullwidth(t):
    return _convert(t, _range_map("A", 0xFF21), _range_map("a", 0xFF41), _digit_map(0xFF10))


FONTS = {
    "normal": ("Normal", lambda s: s),
    "bold": ("Bold", _font_bold),
    "italic": ("Italic", _font_italic),
    "bold_italic": ("Bold Italic", _font_bold_italic),
    "mono": ("Monospace", _font_mono),
    "double": ("Double Struck", _font_double),
    "script": ("Script", _font_script),
    "sans": ("Sans", _font_sans),
    "sans_bold": ("Sans Bold", _font_sans_bold),
    "sans_italic": ("Sans Italic", _font_sans_italic),
    "circled": ("Circled", _font_circled),
    "fullwidth": ("Fullwidth", _font_fullwidth),
}
FONT_ORDER = list(FONTS.keys())


def apply_font(text, font_id):
    if not text:
        return text
    fn = FONTS.get(font_id or "normal", FONTS["normal"])[1]
    try:
        return fn(text)
    except Exception:
        return text


def font_preview(font_id):
    return apply_font("Aa", font_id)


# ──────────────────────────── DATABASE ────────────────────────────
DEFAULT_SETTINGS = {
    "default_output": "ask",      # ask | telegram | whatsapp
    "custom_name": "",            # "" = default name use hoga
    "font": "normal",
    "default_emoji": "😀",
    "wa_pack_size": WA_DEFAULT_SIZE,
    "title_mode": "custom",       # custom | original
}

DEFAULT_DB = {
    "users": [],
    "user_settings": {},
    "total_packs": 0,
    "total_wa_packs": 0,
    "total_stickers": 0,
    "total_wa_stickers": 0,
    "public_mode": True,
    "recent_packs": [],
    "recent_wa_packs": [],
}


def load_db():
    data = json.loads(json.dumps(DEFAULT_DB))
    if not os.path.exists(DB_FILE):
        return data
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data.update(json.load(f))
    except (OSError, ValueError) as e:
        log_err(f"Database damaged ({e}). Backup saved, starting fresh.")
        os.replace(DB_FILE, f"{DB_FILE}.bak-{int(time.time())}")
    return data


DB = load_db()


def save_db():
    try:
        tmp = DB_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(DB, f, indent=2, ensure_ascii=False)
        os.replace(tmp, DB_FILE)
    except OSError as e:
        log_err(f"Could not save database: {e}")


def add_user(user):
    if user.id not in DB["users"]:
        DB["users"].append(user.id)
        save_db()
        log_ok(f"New user: {user.first_name} ({user.id})")


def get_user_settings(user_id):
    key = str(user_id)
    cur = DB.setdefault("user_settings", {}).get(key)
    if not cur:
        cur = dict(DEFAULT_SETTINGS)
        DB["user_settings"][key] = cur
        save_db()
    else:
        for k, v in DEFAULT_SETTINGS.items():
            cur.setdefault(k, v)
    return cur


def save_user_settings(user_id, settings):
    DB.setdefault("user_settings", {})[str(user_id)] = settings
    save_db()


def resolve_pack_title(user_id, original_title):
    s = get_user_settings(user_id)
    if s.get("title_mode") == "custom":
        base = (s.get("custom_name") or "").strip() or DEFAULT_PACK_NAME or original_title
    else:
        base = original_title
    return apply_font(base, s.get("font", "normal"))[:64]


# ──────────────────────────── BOT API ─────────────────────────────
HTTP = None


class ApiError(Exception):
    def __init__(self, description, code=0):
        super().__init__(description)
        self.code = code


async def api(method, files=None, **params):
    """Call the Bot API. Waits and retries on flood limits (429)."""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    for _ in range(5):
        try:
            if files:
                form = aiohttp.FormData()
                for key, value in params.items():
                    if value is not None:
                        form.add_field(key, str(value))
                for key, (filename, blob) in files.items():
                    form.add_field(key, blob, filename=filename)
                request = HTTP.post(url, data=form)
            else:
                request = HTTP.post(url, json=params)
            async with request as resp:
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
            raise ApiError(f"Network error in {method}: {type(e).__name__}")

        if data.get("ok"):
            return data["result"]

        wait = (data.get("parameters") or {}).get("retry_after")
        if wait:
            log_err(f"Flood limit on {method}, waiting {wait}s")
            await asyncio.sleep(wait + 1)
            continue
        raise ApiError(data.get("description", "Unknown error"), data.get("error_code", 0))
    raise ApiError(f"{method}: too many flood waits", 429)


# ──────────────────────── MESSAGES / BUTTONS ──────────────────────
def btn(text, style, data=None, url=None):
    button = {"text": text, "style": style}
    if url:
        button["url"] = url
    else:
        button["callback_data"] = data
    return button


async def send(chat_id, text, keyboard=None, reply_to=None):
    params = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True},
    }
    if keyboard:
        params["reply_markup"] = {"inline_keyboard": keyboard}
    if reply_to:
        params["reply_parameters"] = {
            "message_id": reply_to,
            "allow_sending_without_reply": True,
        }
    try:
        return await api("sendMessage", **params)
    except ApiError as e:
        log_err(f"Send failed: {e}")
        return None


async def edit(chat_id, message_id, text, keyboard=None):
    params = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": text,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True},
    }
    if keyboard:
        params["reply_markup"] = {"inline_keyboard": keyboard}
    try:
        await api("editMessageText", **params)
    except ApiError as e:
        if "not modified" not in str(e).lower():
            log_err(f"Edit failed: {e}")


async def send_document(chat_id, file_path, caption=None, reply_to=None):
    try:
        with open(file_path, "rb") as f:
            blob = f.read()
    except OSError as e:
        log_err(f"Could not read file {file_path}: {e}")
        return None
    params = {"chat_id": chat_id, "parse_mode": "HTML"}
    if caption:
        params["caption"] = caption[:1024]
    if reply_to:
        params["reply_parameters"] = {
            "message_id": reply_to,
            "allow_sending_without_reply": True,
        }
    try:
        return await api(
            "sendDocument",
            files={"document": (os.path.basename(file_path), blob)},
            **params,
        )
    except ApiError as e:
        log_err(f"sendDocument failed: {e}")
        return None


def start_text(first_name):
    return (
        f"🚩 <b>Jai Shree Ram, {html.escape(first_name or 'dost')}!</b>\n\n"
        "Main Telegram sticker pack ko <b>Telegram clone</b> ya "
        "<b>WhatsApp pack</b> mein badal sakta hoon. 💪\n\n"
        "<b>Kaise use karein:</b>\n"
        "1️⃣ Sticker pack ka link copy karo\n"
        "2️⃣ Link yahan bhejo:\n"
        "<code>https://t.me/addstickers/PackName</code>\n"
        "3️⃣ Bot puchega — <b>Telegram</b> ya <b>WhatsApp</b>?\n"
        "   (Settings mein default set kiya to seedha wahi banega)\n\n"
        "⚙️ <b>Settings</b> mein custom name, font style aur default mode badlo."
    )


def start_keyboard(user_id):
    rows = [
        [btn("⚙️ Settings", BLUE, "settings"), btn("📘 Help & Guide", GREEN, "help")],
        [btn("📊 Bot Stats", BLUE, "stats"), btn("👨‍💻 Developer", GREEN, url=DEV_URL)],
    ]
    if user_id == OWNER_ID:
        rows.append([btn("🔐 Admin Panel", RED, "admin")])
    return rows


HELP_TEXT = (
    "📘 <b>Help & Guide</b>\n\n"
    "<b>🔗 Link format:</b>\n"
    "<code>https://t.me/addstickers/PackName</code>\n"
    "Sirf pack ka link bhejo, bot khud fetch karega.\n\n"
    "<b>📱 Telegram mode:</b>\n"
    "• Naya Telegram sticker pack banega (static + animated + video)\n"
    "• Custom name + font style title par lagega\n"
    f"• Limit: {MAX_STATIC} static, {MAX_MOVING} animated/video\n\n"
    "<b>💬 WhatsApp mode (StickPick style):</b>\n"
    "• Stickers 512×512 WebP mein convert honge\n"
    "• Video stickers → animated WebP (FFmpeg), fail ho to static frame\n"
    "• Pack auto-split hoga (default 30/pack, Settings mein badlo)\n"
    "• ZIP milega: <code>*.webp + sticker.json + tray.png</code>\n"
    "• ZIP ko <b>StickPick app</b> ya WhatsApp Sticker Maker se import karo\n"
    "• Note: Telegram ke <code>.tgs</code> (Lottie) stickers WhatsApp mein "
    "convert nahi hote — wo skip honge, Telegram mode mein ban jayenge.\n\n"
    "<b>⚙️ Settings:</b>\n"
    "• <b>Default output:</b> Ask / Telegram / WhatsApp — default set hai to "
    "bot har baar nahi puchega, seedha wahi banega\n"
    "• <b>Custom name:</b> apna pack title likho (khali = default name)\n"
    "• <b>Font:</b> 12 fancy styles (Bold, Script, Circled...)\n"
    "• <b>Emoji:</b> WhatsApp sticker.json ke liye default emoji\n"
    "• <b>Pack size:</b> WhatsApp pack mein kitne stickers (10/20/30/50)\n\n"
    "<b>⌨️ Commands:</b> /start /settings /help /stats /cancel\n\n"
    "• Bade pack mein kuch minute lag sakte hain\n"
    "• Kharab sticker skip ho jata hai, baaki ban jate hain\n"
    f"• Harsh Sticker app: {STICKPICK_URL}"
)


def stats_text():
    return (
        "📊 <b>Bot Stats</b>\n\n"
        f"👥 Users: <b>{len(DB['users'])}</b>\n"
        f"📦 Telegram packs: <b>{DB['total_packs']}</b>\n"
        f"💬 WhatsApp packs: <b>{DB['total_wa_packs']}</b>\n"
        f"🎨 Telegram stickers: <b>{DB['total_stickers']}</b>\n"
        f"🖼 WhatsApp stickers: <b>{DB['total_wa_stickers']}</b>\n"
        f"⚙️ Mode: <b>{'Public 🟢' if DB['public_mode'] else 'Private 🔴'}</b>"
    )


def settings_text(user_id):
    s = get_user_settings(user_id)
    out_label = {"ask": "❓ Har baar puchho", "telegram": "📱 Telegram", "whatsapp": "💬 WhatsApp"}.get(
        s["default_output"], s["default_output"]
    )
    title_label = "✏️ Custom name" if s["title_mode"] == "custom" else "📋 Original title"
    custom = html.escape(s["custom_name"]) if s["custom_name"] else f"<i>(default: {html.escape(DEFAULT_PACK_NAME)})</i>"
    font_name = FONTS.get(s["font"], FONTS["normal"])[0]
    preview = html.escape(apply_font(s["custom_name"] or DEFAULT_PACK_NAME, s["font"]))
    return (
        "⚙️ <b>Aapki Settings</b>\n\n"
        f"🎯 Default output: <b>{out_label}</b>\n"
        f"🏷 Title mode: <b>{title_label}</b>\n"
        f"✏️ Custom name: <b>{custom}</b>\n"
        f"🔤 Font: <b>{font_name}</b> — <code>{preview}</code>\n"
        f"😀 Default emoji: <b>{html.escape(s['default_emoji'])}</b>\n"
        f"📦 WhatsApp pack size: <b>{s['wa_pack_size']}</b> stickers/pack\n\n"
        "<i>Default output set hai to link bhejte hi seedha wahi banega. "
        "'Har baar puchho' par bot Telegram/WhatsApp puchega.</i>"
    )


def settings_keyboard(user_id):
    s = get_user_settings(user_id)
    out_short = {"ask": "❓ Ask", "telegram": "📱 Telegram", "whatsapp": "💬 WhatsApp"}.get(
        s["default_output"], s["default_output"]
    )
    title_short = "✏️ Custom" if s["title_mode"] == "custom" else "📋 Original"
    font_name = FONTS.get(s["font"], FONTS["normal"])[0]
    return [
        [btn(f"🎯 Default: {out_short}", BLUE, "set_output_menu")],
        [btn(f"🏷 Title: {title_short}", GREEN, "set_tmode_menu"),
         btn("✏️ Custom Name", BLUE, "set_name")],
        [btn(f"🔤 Font: {font_name}", BLUE, "set_font_menu"),
         btn(f"😀 Emoji: {s['default_emoji']}", GREEN, "set_emoji")],
        [btn(f"📦 Pack Size: {s['wa_pack_size']}", BLUE, "set_psize_menu"),
         btn("🔄 Reset All", RED, "reset_settings")],
        [btn("⬅️ Back", RED, "home")],
    ]


def output_keyboard(current):
    def mark(v):
        return "✅ " if current == v else ""
    return [
        [btn(f"{mark('ask')}❓ Har baar puchho", BLUE, "set_out_ask")],
        [btn(f"{mark('telegram')}📱 Hamesha Telegram", GREEN, "set_out_telegram")],
        [btn(f"{mark('whatsapp')}💬 Hamesha WhatsApp", GREEN, "set_out_whatsapp")],
        [btn("⬅️ Settings", RED, "settings")],
    ]


def font_keyboard(current):
    rows = []
    for i in range(0, len(FONT_ORDER), 2):
        row = []
        for fid in FONT_ORDER[i:i + 2]:
            name = FONTS[fid][0]
            mark = "✅ " if current == fid else ""
            style = GREEN if current == fid else BLUE
            row.append(btn(f"{mark}{font_preview(fid)} {name}", style, f"font_{fid}"))
        rows.append(row)
    rows.append([btn("⬅️ Settings", RED, "settings")])
    return rows


def psize_keyboard(current):
    rows = []
    for v in (10, 20, 30, 50):
        mark = "✅ " if current == v else ""
        rows.append([btn(f"{mark}{v} stickers / pack", BLUE, f"psize_{v}")])
    rows.append([btn("⬅️ Settings", RED, "settings")])
    return rows


def tmode_keyboard(current):
    def mark(v):
        return "✅ " if current == v else ""
    return [
        [btn(f"{mark}✏️ Custom name use karo", BLUE, "tmode_custom")],
        [btn(f"{mark}📋 Original pack title rakho", GREEN, "tmode_original")],
        [btn("⬅️ Settings", RED, "settings")],
    ]


def choose_keyboard():
    return [
        [btn("📱 Telegram Sticker Pack", GREEN, "choose_tg")],
        [btn("💬 WhatsApp Sticker Pack", BLUE, "choose_wa")],
        [btn("⚙️ Default set karo (Settings)", BLUE, "settings")],
        [btn("❌ Cancel", RED, "choose_cancel")],
    ]


def admin_keyboard():
    if DB["public_mode"]:
        mode = btn("🔒 Switch to Private", RED, "adm_mode")
    else:
        mode = btn("🌍 Switch to Public", GREEN, "adm_mode")
    return [
        [mode],
        [btn("🗂 Recent Packs", BLUE, "adm_recent"), btn("🔄 Refresh Stats", GREEN, "admin")],
        [btn("⬅️ Back", RED, "home")],
    ]


BACK = [[btn("⬅️ Back", RED, "home")]]
BACK_SETTINGS = [[btn("⬅️ Settings", RED, "settings")]]


# ───────────────────────────── CLONER ─────────────────────────────
CLONE_LOCK = asyncio.Lock()      # one job at a time (avoids flood limits)
BUSY_USERS = set()
TASKS = set()
PENDING = {}                     # user_id -> source pack name (waiting for mode choice)
AWAITING = {}                    # user_id -> "custom_name" | "emoji"

FATAL = ("PEER_ID_INVALID", "user not found", "bot was blocked", "USER_IS_BOT")


def fmt_of(sticker):
    if sticker.get("is_video"):
        return "video"
    if sticker.get("is_animated"):
        return "animated"
    return "static"


def select_stickers(stickers):
    """Keep original order, apply per-format limits and the 120 total limit."""
    picked, static, moving = [], 0, 0
    for s in stickers:
        if len(picked) >= MAX_STATIC:
            break
        if fmt_of(s) == "static":
            if static >= MAX_STATIC:
                continue
            static += 1
        else:
            if moving >= MAX_MOVING:
                continue
            moving += 1
        picked.append(s)
    return picked


def random_name():
    tail = f"_by_{BOT_USERNAME}"
    rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    return f"{PACK_PREFIX}_{rand}{tail}"[:64]


def input_sticker(sticker, file_id):
    item = {
        "sticker": file_id,
        "format": fmt_of(sticker),
        "emoji_list": [sticker.get("emoji") or "🙂"],
    }
    if sticker.get("mask_position"):
        item["mask_position"] = sticker["mask_position"]
    return item


async def download_bytes(file_id):
    info = await api("getFile", file_id=file_id)
    url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{info['file_path']}"
    try:
        async with HTTP.get(url) as resp:
            if resp.status != 200:
                raise ApiError(f"Download failed: HTTP {resp.status}")
            return await resp.read(), info["file_path"]
    except (aiohttp.ClientError, asyncio.TimeoutError) as e:
        raise ApiError(f"Download failed: {type(e).__name__}")


async def reupload(sticker):
    """Fallback: download the file and upload it again."""
    blob, _ = await download_bytes(sticker["file_id"])
    fmt = fmt_of(sticker)
    ext = {"static": "webp", "animated": "tgs", "video": "webm"}[fmt]
    result = await api(
        "uploadStickerFile",
        files={"sticker": (f"sticker.{ext}", blob)},
        user_id=OWNER_ID,
        sticker_format=fmt,
    )
    return result["file_id"]


async def push_sticker(name, sticker, created, sticker_type, title):
    """Create the set with this sticker, or add it to the existing set."""

    async def attempt(file_id):
        item = input_sticker(sticker, file_id)
        if created:
            await api("addStickerToSet", user_id=OWNER_ID, name=name, sticker=item)
        else:
            await api(
                "createNewStickerSet",
                user_id=OWNER_ID,
                name=name,
                title=title,
                stickers=[item],
                sticker_type=sticker_type,
            )

    try:
        await attempt(sticker["file_id"])
    except ApiError as e:
        fatal = any(x.lower() in str(e).lower() for x in FATAL)
        if fatal or e.code != 400 or "STICKERS_TOO_MUCH" in str(e):
            raise
        await attempt(await reupload(sticker))


async def clone_pack_telegram(chat_id, reply_to, user_id, source_name):
    status = await send(chat_id, "⏳ <b>Queue mein hai, thoda ruko...</b>", reply_to=reply_to)
    if not status:
        return
    mid = status["message_id"]

    async with CLONE_LOCK:
        if not DB["public_mode"] and user_id != OWNER_ID:
            await edit(chat_id, mid, "🔒 Bot abhi <b>Private Mode</b> mein hai.")
            return

        await edit(chat_id, mid, "🔍 <b>Pack fetch ho raha hai...</b>")
        try:
            source = await api("getStickerSet", name=source_name)
        except ApiError as e:
            log_err(f"Invalid pack '{source_name}': {e}")
            await edit(chat_id, mid, "❌ Pack nahi mila. Link check karke dobara bhejo.")
            return

        stickers = select_stickers(source.get("stickers", []))
        if not stickers:
            log_err(f"Empty pack: {source_name}")
            await edit(chat_id, mid, "❌ Is pack mein koi sticker nahi hai.")
            return

        total = len(stickers)
        limit_cut = len(source["stickers"]) - total
        sticker_type = source.get("sticker_type", "regular")
        title = resolve_pack_title(user_id, source.get("title", source_name))
        new_name = random_name()
        created, done, failed, abort = False, 0, 0, None
        log_info(f"TG clone '{source_name}' ({total}) -> {new_name} | title={title!r}")

        with make_progress() as progress:
            task = progress.add_task("Cloning TG", total=total)
            for index, sticker in enumerate(stickers, 1):
                try:
                    await push_sticker(new_name, sticker, created, sticker_type, title)
                    created = True
                    done += 1
                except ApiError as e:
                    failed += 1
                    log_err(f"Skipped sticker {index} [{fmt_of(sticker)}]: {e}")
                    text = str(e).lower()
                    if "stickers_too_much" in text or any(x.lower() in text for x in FATAL):
                        abort = str(e)
                    elif not created:
                        try:
                            await api("getStickerSet", name=new_name)
                            created = True
                        except ApiError:
                            pass
                except Exception as e:
                    failed += 1
                    log_err(f"Skipped sticker {index}: {type(e).__name__}: {e}")

                progress.update(task, advance=1)
                if index % 5 == 0 and index < total:
                    filled = int(index / total * 10)
                    await edit(
                        chat_id,
                        mid,
                        f"⚙️ <b>Cloning (Telegram)...</b>\n{'🟩' * filled}{'⬜' * (10 - filled)}\n"
                        f"{index}/{total}  |  ✅ {done}  ❌ {failed}",
                    )
                if abort:
                    break
                await asyncio.sleep(0.3)

        if created:
            try:
                done = len((await api("getStickerSet", name=new_name))["stickers"])
                failed = max(0, (failed + done if abort else total) - done)
            except ApiError as e:
                log_err(f"Could not verify new pack: {e}")

        if not created:
            hint = ""
            if abort and user_id != OWNER_ID:
                hint = "\nOwner ko bot mein /start karna hoga."
            elif abort:
                hint = "\nPehle bot mein /start karo, phir try karo."
            await edit(chat_id, mid, f"❌ <b>Pack nahi ban paya.</b>{hint}")
            log_err(f"Clone failed: {source_name}")
            return

        DB["total_packs"] += 1
        DB["total_stickers"] += done
        DB["recent_packs"] = (DB["recent_packs"] + [new_name])[-20:]
        save_db()

        link = f"https://t.me/addstickers/{new_name}"
        extra = f"\n⚠️ Limit ki wajah se chhode gaye: {limit_cut}" if limit_cut else ""
        if abort:
            extra += "\n⚠️ Clone beech mein ruk gaya."
        await edit(
            chat_id,
            mid,
            f"✅ <b>Telegram pack ready!</b>\n\n"
            f"🏷 Title: <b>{html.escape(title)}</b>\n"
            f"🎨 Cloned: <b>{done}</b>\n❌ Skipped: <b>{failed}</b>"
            f"{extra}\n\n🔗 {link}",
            [[btn("➕ Add Sticker Pack", GREEN, url=link)]],
        )
        log_ok(f"TG clone complete: {link} ({done} stickers, {failed} skipped)")


# ─────────────────────── WHATSAPP CONVERTER ───────────────────────
# Harsh Sticker ConversionEngine ka Python port:
#  • static: 512x512 transparent pad, quality 80
#  • video: animated WebP (fps10, 3s, q50) → shrink if >500KB → static frame fallback
#  • tray: 96x96 PNG  • split: chunked packs + sticker.json

def is_animated_webp(path):
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
        if not head.startswith(b"RIFF") or b"WEBP" not in head:
            return False
        if b"ANIM" in head:
            return True
        if b"VP8X" in head and len(head) > 21:
            return (head[20] & 0x02) != 0
        return False
    except OSError:
        return False


async def run_cmd(args):
    try:
        proc = await asyncio.create_subprocess_exec(
            *args, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL
        )
        await proc.wait()
        return proc.returncode == 0
    except OSError:
        return False


def _pillow_static(inp, out):
    im = Image.open(inp).convert("RGBA")
    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    if im.width > 512 or im.height > 512:
        im.thumbnail((512, 512), Image.LANCZOS)
    canvas.paste(im, ((512 - im.width) // 2, (512 - im.height) // 2), im)
    canvas.save(out, "WEBP", quality=80, method=6)
    return os.path.exists(out) and os.path.getsize(out) > 100


def _pillow_tray(inp, out):
    im = Image.open(inp).convert("RGBA")
    im = im.resize((96, 96), Image.LANCZOS)
    im.save(out, "PNG")
    return os.path.exists(out)


async def convert_static(inp, out):
    if HAS_PIL:
        try:
            if await asyncio.to_thread(_pillow_static, inp, out):
                return True
        except Exception as e:
            log_err(f"Pillow static failed: {e}")
    if FFMPEG:
        vf = "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000"
        return await run_cmd([FFMPEG, "-y", "-i", inp, "-vf", vf, "-quality", "80", out])
    return False


async def convert_video(inp, out):
    if not FFMPEG:
        return False
    vf10 = "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000,fps=10"
    attempts = [
        [FFMPEG, "-y", "-i", inp, "-vf", vf10, "-t", "3", "-an", "-loop", "0",
         "-quality", "50", "-compression_level", "4", "-vcodec", "libwebp_anim", out],
        [FFMPEG, "-y", "-i", inp, "-vf", vf10, "-t", "3", "-an", "-loop", "0",
         "-quality", "50", out],
        [FFMPEG, "-y", "-i", inp, "-vf",
         "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000,fps=5",
         "-t", "2", "-an", "-loop", "0", "-quality", "30", out],
    ]
    for cmd in attempts:
        try:
            os.remove(out)
        except OSError:
            pass
        if await run_cmd(cmd) and os.path.exists(out) and os.path.getsize(out) > 200:
            if os.path.getsize(out) > 500_000:
                shrink = [FFMPEG, "-y", "-i", inp, "-vf",
                          "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000,fps=8",
                          "-t", "2", "-an", "-loop", "0", "-quality", "25", "-compression_level", "6", out]
                await run_cmd(shrink)
            return True
    # Fallback: static frame
    try:
        os.remove(out)
    except OSError:
        pass
    vf = "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000"
    return await run_cmd([FFMPEG, "-y", "-i", inp, "-vframes", "1", "-vf", vf, "-quality", "80", out])


async def make_tray(src_webp, tray_path):
    if HAS_PIL:
        try:
            if await asyncio.to_thread(_pillow_tray, src_webp, tray_path):
                return True
        except Exception:
            pass
    if FFMPEG:
        return await run_cmd([FFMPEG, "-y", "-i", src_webp, "-vf", "scale=96:96", tray_path])
    return False


def sanitize_filename(name, limit=50):
    name = re.sub(r"[^\w\- ]+", "", name or "pack").strip().replace(" ", "_")
    return (name or "pack")[:limit]


async def build_whatsapp_packs(chat_id, reply_to, user_id, source_name):
    status = await send(chat_id, "⏳ <b>Queue mein hai, thoda ruko...</b>", reply_to=reply_to)
    if not status:
        return
    mid = status["message_id"]
    settings = get_user_settings(user_id)
    pack_size = max(3, min(int(settings.get("wa_pack_size", WA_DEFAULT_SIZE)), WA_MAX_PER_PACK))

    async with CLONE_LOCK:
        if not DB["public_mode"] and user_id != OWNER_ID:
            await edit(chat_id, mid, "🔒 Bot abhi <b>Private Mode</b> mein hai.")
            return
        if not FFMPEG and not HAS_PIL:
            await edit(chat_id, mid, "❌ Server par <b>ffmpeg/Pillow</b> nahi hai. Termux mein <code>pkg install ffmpeg</code> karo.")
            return

        await edit(chat_id, mid, "🔍 <b>Pack fetch ho raha hai...</b>")
        try:
            source = await api("getStickerSet", name=source_name)
        except ApiError as e:
            log_err(f"Invalid pack '{source_name}': {e}")
            await edit(chat_id, mid, "❌ Pack nahi mila. Link check karke dobara bhejo.")
            return

        all_stickers = select_stickers(source.get("stickers", []))
        # .tgs (Lottie) WhatsApp mein convert nahi hote — skip karo
        todo = [s for s in all_stickers if fmt_of(s) != "animated"]
        skipped_tgs = len(all_stickers) - len(todo)
        if not todo:
            await edit(chat_id, mid, "❌ Is pack ke saare stickers <b>.tgs (animated)</b> hain — "
                                     "WhatsApp mein convert nahi hote. Telegram mode try karo.")
            return

        total = len(todo)
        title = resolve_pack_title(user_id, source.get("title", source_name))
        pack_base = sanitize_filename(title)
        work_id = f"{user_id}_{int(time.time())}"
        work_dir = os.path.join(WA_TEMP, work_id)
        raw_dir = os.path.join(work_dir, "raw")
        conv_dir = os.path.join(work_dir, "converted")
        os.makedirs(raw_dir, exist_ok=True)
        os.makedirs(conv_dir, exist_ok=True)
        log_info(f"WA convert '{source_name}' ({total} + {skipped_tgs} tgs skipped) size={pack_size}")

        converted = []  # [{file, emoji, animated}]
        done = failed = 0
        with make_progress() as progress:
            task = progress.add_task("WA convert", total=total)
            for index, sticker in enumerate(todo, 1):
                fmt = fmt_of(sticker)
                ext = {"static": "webp", "video": "webm"}[fmt]
                raw_path = os.path.join(raw_dir, f"sticker_{index}.{ext}")
                out_path = os.path.join(conv_dir, f"{index:03d}.webp")
                try:
                    blob, _ = await download_bytes(sticker["file_id"])
                    with open(raw_path, "wb") as f:
                        f.write(blob)
                    ok = await (convert_video(raw_path, out_path) if fmt == "video"
                                else convert_static(raw_path, out_path))
                    if ok and os.path.exists(out_path) and os.path.getsize(out_path) > 100:
                        converted.append({
                            "file": out_path,
                            "emoji": sticker.get("emoji") or settings.get("default_emoji", "😀"),
                            "animated": is_animated_webp(out_path),
                        })
                        done += 1
                    else:
                        failed += 1
                        log_err(f"WA convert failed sticker {index} [{fmt}]")
                except Exception as e:
                    failed += 1
                    log_err(f"WA sticker {index} error: {type(e).__name__}: {e}")

                progress.update(task, advance=1)
                if index % 5 == 0 and index < total:
                    filled = int(index / total * 10)
                    await edit(
                        chat_id, mid,
                        f"💬 <b>WhatsApp convert...</b>\n{'🟩' * filled}{'⬜' * (10 - filled)}\n"
                        f"{index}/{total}  |  ✅ {done}  ❌ {failed}",
                    )
                await asyncio.sleep(0.1)

        if not converted:
            shutil.rmtree(work_dir, ignore_errors=True)
            await edit(chat_id, mid, "❌ <b>Koi sticker convert nahi hua.</b>\n"
                                     "ffmpeg install hai? Termux: <code>pkg install ffmpeg</code>")
            return

        # Auto-split (StickPick splitIntoPacks)
        chunks = [converted[i:i + pack_size] for i in range(0, len(converted), pack_size)]
        sent_zips = []
        try:
            for ci, chunk in enumerate(chunks, 1):
                suffix = f"_{ci}" if len(chunks) > 1 else ""
                pack_dir = os.path.join(work_dir, f"pack{suffix}")
                os.makedirs(pack_dir, exist_ok=True)
                entries = []
                for j, item in enumerate(chunk, 1):
                    fname = f"{j:02d}.webp"
                    shutil.copy2(item["file"], os.path.join(pack_dir, fname))
                    entries.append({"image_file": fname, "emojis": [item["emoji"]]})
                tray_path = os.path.join(pack_dir, "tray.png")
                await make_tray(chunk[0]["file"], tray_path)
                with open(os.path.join(pack_dir, "sticker.json"), "w", encoding="utf-8") as f:
                    json.dump({"stickers": entries}, f, indent=2, ensure_ascii=False)
                with open(os.path.join(pack_dir, "README.txt"), "w", encoding="utf-8") as f:
                    f.write(
                        f"StickPick WhatsApp Pack: {title}{suffix}\n"
                        f"Stickers: {len(chunk)} | Animated: {any(c['animated'] for c in chunk)}\n\n"
                        "Import kaise karein:\n"
                        "1) Harsh Sticker app kholo (github.com/Dev-Harshupadhyay/TELEGRAM-STICKER-BOT)\n"
                        "2) Is ZIP ko app mein import karo, phir WhatsApp mein Add karo\n"
                        "   (ya WhatsApp Sticker Maker / sticker.json format use karo)\n"
                    )
                zip_path = os.path.join(work_dir, f"{pack_base}{suffix}.zip")
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
                    for fn in sorted(os.listdir(pack_dir)):
                        z.write(os.path.join(pack_dir, fn), arcname=fn)
                caption = (
                    f"💬 <b>WhatsApp Pack {ci}/{len(chunks)}</b>\n"
                    f"🏷 {html.escape(title)}{suffix}\n"
                    f"🎨 Stickers: <b>{len(chunk)}</b>\n"
                    f"📦 ZIP: <code>{os.path.basename(zip_path)}</code>"
                )
                await send_document(chat_id, zip_path, caption=caption, reply_to=reply_to)
                sent_zips.append(os.path.basename(zip_path))
                await asyncio.sleep(0.5)
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

        DB["total_wa_packs"] += len(chunks)
        DB["total_wa_stickers"] += done
        DB["recent_wa_packs"] = (DB["recent_wa_packs"] + sent_zips)[-20:]
        save_db()

        note = f"\nℹ️ .tgs skipped: {skipped_tgs}" if skipped_tgs else ""
        await edit(
            chat_id, mid,
            f"✅ <b>WhatsApp pack ready!</b>\n\n"
            f"🏷 Title: <b>{html.escape(title)}</b>\n"
            f"🎨 Converted: <b>{done}</b>  ❌ Failed: <b>{failed}</b>\n"
            f"📦 Packs: <b>{len(chunks)}</b> ({pack_size}/pack){note}\n\n"
            "📥 Upar ZIP file(s) bheji hain. Harsh Sticker app se import karke "
            "WhatsApp mein add karo. 💬",
            [[btn("📲 StickPick App (GitHub)", BLUE, url=STICKPICK_URL)]],
        )
        log_ok(f"WA complete: {len(chunks)} pack(s), {done} stickers, {failed} failed")


async def run_job(chat_id, reply_to, user_id, source_name, mode):
    try:
        if mode == "whatsapp":
            await build_whatsapp_packs(chat_id, reply_to, user_id, source_name)
        else:
            await clone_pack_telegram(chat_id, reply_to, user_id, source_name)
    except Exception as e:
        log_err(f"Job crashed: {type(e).__name__}: {e}")
        await send(chat_id, "❌ Kuch gadbad ho gayi, dobara try karo.")
    finally:
        BUSY_USERS.discard(user_id)


def queue_job(chat_id, reply_to, user_id, source_name, mode):
    BUSY_USERS.add(user_id)
    task = asyncio.create_task(run_job(chat_id, reply_to, user_id, source_name, mode))
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)


# ──────────────────────────── HANDLERS ────────────────────────────
app = Client(
    "harsh_sticker_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    workdir=BASE_DIR,
)


@app.on_message(filters.command("start") & filters.private)
async def start_handler(_, message):
    user = message.from_user
    if not user:
        return
    add_user(user)
    await send(message.chat.id, start_text(user.first_name), start_keyboard(user.id))


@app.on_message(filters.command("help") & filters.private)
async def help_handler(_, message):
    if not message.from_user:
        return
    add_user(message.from_user)
    await send(message.chat.id, HELP_TEXT, BACK)


@app.on_message(filters.command("settings") & filters.private)
async def settings_handler(_, message):
    user = message.from_user
    if not user:
        return
    add_user(user)
    await send(message.chat.id, settings_text(user.id), settings_keyboard(user.id))


@app.on_message(filters.command("stats") & filters.private)
async def stats_handler(_, message):
    if not message.from_user:
        return
    add_user(message.from_user)
    await send(message.chat.id, stats_text(), BACK)


@app.on_message(filters.command("cancel") & filters.private)
async def cancel_handler(_, message):
    user = message.from_user
    if not user:
        return
    PENDING.pop(user.id, None)
    AWAITING.pop(user.id, None)
    await send(message.chat.id, "❌ Cancel ho gaya. Naya link bhejo jab ready ho. ✅", start_keyboard(user.id))


@app.on_message(filters.command("admin") & filters.private)
async def admin_handler(_, message):
    if not message.from_user or message.from_user.id != OWNER_ID:
        await send(message.chat.id, "⛔ Sirf owner ke liye.")
        return
    await send(message.chat.id, "🔐 <b>Admin Panel</b>\n\n" + stats_text(), admin_keyboard())


@app.on_message(filters.command("broadcast") & filters.private)
async def broadcast_handler(_, message):
    if not message.from_user or message.from_user.id != OWNER_ID:
        await send(message.chat.id, "⛔ Sirf owner ke liye.")
        return
    parts = (message.text or "").split(None, 1)
    if len(parts) < 2:
        await send(message.chat.id, "Usage: <code>/broadcast message</code>")
        return

    text = "📢 <b>Announcement</b>\n\n" + html.escape(parts[1])
    sent = failed = 0
    log_info(f"Broadcast started to {len(DB['users'])} users")
    for user_id in list(DB["users"]):
        if await send(user_id, text):
            sent += 1
        else:
            failed += 1
        await asyncio.sleep(0.05)
    await send(message.chat.id, f"📢 Broadcast done\n✅ Sent: {sent}\n❌ Failed: {failed}")
    log_ok(f"Broadcast: {sent} sent, {failed} failed")


@app.on_message(filters.private & filters.incoming & (filters.text | filters.caption))
async def link_handler(_, message):
    user = message.from_user
    text = (message.text or message.caption or "").strip()
    if not user or not text:
        return
    add_user(user)

    # Settings input (custom name / emoji) — command nahi hai to input samjho
    if user.id in AWAITING:
        if text.startswith("/"):
            return  # /cancel etc. alag handler sambhalega
        kind = AWAITING.pop(user.id)
        s = get_user_settings(user.id)
        if kind == "custom_name":
            s["custom_name"] = text[:64].strip()
            save_user_settings(user.id, s)
            await send(message.chat.id,
                       f"✅ Custom name save: <b>{html.escape(s['custom_name'])}</b>\n\n" + settings_text(user.id),
                       settings_keyboard(user.id))
        elif kind == "emoji":
            s["default_emoji"] = text[:10].strip() or "😀"
            save_user_settings(user.id, s)
            await send(message.chat.id,
                       f"✅ Emoji save: <b>{html.escape(s['default_emoji'])}</b>\n\n" + settings_text(user.id),
                       settings_keyboard(user.id))
        return

    if text.startswith("/"):
        return

    match = LINK_RE.search(text)
    if not match:
        log_err(f"Invalid link from {user.id}")
        await send(
            message.chat.id,
            "❌ Sahi link bhejo:\n<code>https://t.me/addstickers/PackName</code>\n\n"
            "Ya menu use karo 👇",
            start_keyboard(user.id),
            reply_to=message.id,
        )
        return
    if not DB["public_mode"] and user.id != OWNER_ID:
        log_err(f"Private mode: blocked {user.id}")
        await send(message.chat.id, "🔒 Bot abhi <b>Private Mode</b> mein hai.")
        return
    if user.id in BUSY_USERS:
        await send(message.chat.id, "⏳ Aapka ek job already chal raha hai.")
        return

    source_name = match.group(1)
    log_info(f"Sticker request from {user.first_name} ({user.id}): {source_name}")
    default_output = get_user_settings(user.id).get("default_output", "ask")

    if default_output in ("telegram", "whatsapp"):
        mode_label = "📱 Telegram" if default_output == "telegram" else "💬 WhatsApp"
        await send(
            message.chat.id,
            f"🎯 Aapke default ({mode_label}) se bana raha hoon...\n"
            "<i>Badalna hai to Settings → Default output</i>",
            reply_to=message.id,
        )
        queue_job(message.chat.id, message.id, user.id, source_name, default_output)
    else:
        PENDING[user.id] = source_name
        await send(
            message.chat.id,
            f"🔗 Pack: <code>{html.escape(source_name)}</code>\n\n"
            "Kya banana hai? 👇\n"
            "<i>Tip: Settings mein default set karo, phir bot har baar nahi puchega.</i>",
            choose_keyboard(),
            reply_to=message.id,
        )


@app.on_callback_query()
async def callback_handler(_, query):
    user, data, msg = query.from_user, query.data, query.message
    try:
        if data.startswith("adm") and user.id != OWNER_ID:
            await query.answer("⛔ Sirf owner ke liye.", show_alert=True)
            return
        await query.answer()
        if not msg:
            return
        chat_id, mid = msg.chat.id, msg.id
        s = get_user_settings(user.id)

        if data == "home":
            await edit(chat_id, mid, start_text(user.first_name), start_keyboard(user.id))
        elif data == "help":
            await edit(chat_id, mid, HELP_TEXT, BACK)
        elif data == "stats":
            await edit(chat_id, mid, stats_text(), BACK)
        elif data == "settings":
            await edit(chat_id, mid, settings_text(user.id), settings_keyboard(user.id))

        # ── Mode choice (link ke baad) ──
        elif data in ("choose_tg", "choose_wa"):
            source_name = PENDING.pop(user.id, None)
            if not source_name:
                await edit(chat_id, mid, "⏰ Ye request expire ho gayi. Naya link bhejo.")
                return
            if user.id in BUSY_USERS:
                await edit(chat_id, mid, "⏳ Aapka ek job already chal raha hai.")
                return
            mode = "telegram" if data == "choose_tg" else "whatsapp"
            await edit(chat_id, mid, "✅ <b>Mode select ho gaya!</b> Kaam shuru...")
            queue_job(chat_id, msg.id, user.id, source_name, mode)
        elif data == "choose_cancel":
            PENDING.pop(user.id, None)
            await edit(chat_id, mid, "❌ Cancel ho gaya. Naya link bhejo jab ready ho. ✅", start_keyboard(user.id))

        # ── Settings: default output ──
        elif data == "set_output_menu":
            await edit(chat_id, mid, "🎯 <b>Default output</b> chuno:\n\n"
                                     "• <b>Har baar puchho</b> — link par Telegram/WhatsApp puchega\n"
                                     "• <b>Hamesha Telegram/WhatsApp</b> — seedha wahi banega",
                       output_keyboard(s["default_output"]))
        elif data.startswith("set_out_"):
            s["default_output"] = data.replace("set_out_", "")
            save_user_settings(user.id, s)
            await edit(chat_id, mid, settings_text(user.id), settings_keyboard(user.id))

        # ── Settings: title mode / custom name ──
        elif data == "set_tmode_menu":
            await edit(chat_id, mid, "🏷 <b>Pack title</b> kaise rakhein?", tmode_keyboard(s["title_mode"]))
        elif data.startswith("tmode_"):
            s["title_mode"] = data.replace("tmode_", "")
            save_user_settings(user.id, s)
            await edit(chat_id, mid, settings_text(user.id), settings_keyboard(user.id))
        elif data == "set_name":
            AWAITING[user.id] = "custom_name"
            await edit(chat_id, mid,
                       "✏️ <b>Apna custom pack name bhejo</b> (max 64 chars)\n\n"
                       "Example: <code>Harshu Wala Pack</code>\n"
                       "Khali chhodna hai to <code>/cancel</code> dabao.\n"
                       "Font Settings mein alag se lagega. 🔤",
                       BACK_SETTINGS)
        elif data == "set_emoji":
            AWAITING[user.id] = "emoji"
            await edit(chat_id, mid,
                       "😀 <b>Default emoji bhejo</b>\n\n"
                       "Example: <code>🔥</code> ya <code>😂</code>\n"
                       "Ye WhatsApp sticker.json mein use hoga jab sticker ka emoji na ho.\n"
                       "Cancel: <code>/cancel</code>",
                       BACK_SETTINGS)

        # ── Settings: font ──
        elif data == "set_font_menu":
            await edit(chat_id, mid, "🔤 <b>Font style</b> chuno — preview ke saath 👇\n\n"
                                     f"Abhi: <b>{FONTS.get(s['font'], FONTS['normal'])[0]}</b>",
                       font_keyboard(s["font"]))
        elif data.startswith("font_"):
            fid = data.replace("font_", "")
            if fid in FONTS:
                s["font"] = fid
                save_user_settings(user.id, s)
            await edit(chat_id, mid, settings_text(user.id), settings_keyboard(user.id))

        # ── Settings: pack size ──
        elif data == "set_psize_menu":
            await edit(chat_id, mid, "📦 <b>WhatsApp pack size</b> chuno "
                                     f"(abhi: {s['wa_pack_size']}/pack, max {WA_MAX_PER_PACK})",
                       psize_keyboard(s["wa_pack_size"]))
        elif data.startswith("psize_"):
            try:
                s["wa_pack_size"] = max(3, min(int(data.replace("psize_", "")), WA_MAX_PER_PACK))
                save_user_settings(user.id, s)
            except ValueError:
                pass
            await edit(chat_id, mid, settings_text(user.id), settings_keyboard(user.id))

        elif data == "reset_settings":
            DB["user_settings"][str(user.id)] = dict(DEFAULT_SETTINGS)
            save_db()
            await edit(chat_id, mid, "🔄 Settings reset ho gayi!\n\n" + settings_text(user.id),
                       settings_keyboard(user.id))

        # ── Admin ──
        elif data in ("admin", "adm_mode"):
            if data == "adm_mode":
                DB["public_mode"] = not DB["public_mode"]
                save_db()
                log_info(f"Public mode: {DB['public_mode']}")
            stamp = f"\n\n🕒 Updated: {time.strftime('%H:%M:%S')}"
            await edit(chat_id, mid, "🔐 <b>Admin Panel</b>\n\n" + stats_text() + stamp,
                       admin_keyboard())
        elif data == "adm_recent":
            packs = DB["recent_packs"][-5:][::-1]
            lines = "\n".join(
                f'• <a href="https://t.me/addstickers/{p}">{p}</a>' for p in packs
            ) or "Abhi koi pack nahi."
            wa = DB.get("recent_wa_packs", [])[-5:][::-1]
            wa_lines = "\n".join(f"• <code>{html.escape(p)}</code>" for p in wa) or "Abhi koi WA pack nahi."
            await edit(chat_id, mid,
                       "🗂 <b>Recent Packs</b>\n\n📱 Telegram:\n" + lines + "\n\n💬 WhatsApp ZIPs:\n" + wa_lines,
                       [[btn("⬅️ Back", RED, "admin")]])
    except Exception as e:
        log_err(f"Callback error: {type(e).__name__}: {e}")


# ────────────────────────────── MAIN ──────────────────────────────
async def main():
    global HTTP, BOT_USERNAME
    HTTP = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120))
    try:
        BOT_USERNAME = (await api("getMe"))["username"]
        await app.start()
        log_ok(f"Bot online: @{BOT_USERNAME}  |  Press Ctrl+C to stop")
        log_info(f"ffmpeg: {FFMPEG or 'NOT FOUND (WhatsApp video convert band rahega)'} | Pillow: {HAS_PIL}")
        log_info(f"Default pack name: {DEFAULT_PACK_NAME!r} | Owner: {OWNER_ID}")
        try:
            await idle()
        finally:
            for task in list(TASKS):
                task.cancel()
            await asyncio.gather(*TASKS, return_exceptions=True)
            await app.stop()
    finally:
        await HTTP.close()


def goodbye():
    console.print()
    console.print("Jai Shree Ram, HARSH bhai! 🚩", style="bold red", justify="center")


if __name__ == "__main__":
    show_banner()
    if not API_ID or "YOUR_" in API_HASH or "YOUR_" in BOT_TOKEN:
        log_err("bot.py mein API_ID, API_HASH aur BOT_TOKEN bharo (ya env set karo).")
        raise SystemExit(1)
    try:
        log_info("Starting bot...")
        LOOP.run_until_complete(main())
        goodbye()
    except KeyboardInterrupt:
        goodbye()
    except Exception as e:
        log_err(f"Fatal: {type(e).__name__}: {e}")
        raise SystemExit(1)
