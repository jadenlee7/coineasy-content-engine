"""Korean text next to links: put a space between a link and a Korean letter glued to it.

Telegram and X auto-link https urls, bare domains (squid.inc, madang.fun, app.squidrouter.com/kaia) and #hashtags. A Korean particle
glued to one ('squid.inc에서', 'https://madang.fun에서', '#BinanceBlockchainWeek에서') becomes part of the link and breaks it.
2026-12-04 owner (Jaden): always 'squid.inc 에서'. Same rule as coineasy-kr-approval-bot kr_pipeline/linkify.space_after_urls.

Safe on Telegram HTML and Markdown source: a url inside href="..." or [label](url) is followed by '"' or ')', never by Korean, and is left alone.
Emails, version numbers (v1.2), file names (Node.js) and already spaced text are unchanged. Idempotent.
"""
import re

_KO = "가-힣㄰-㆏"
_NOT_URL = "ᄀ-ᇿ　-〿㄰-㆏가-힣＀-￯"

BARE_TLDS = ("com", "io", "xyz", "inc", "fun", "org", "net", "app", "gg", "ai", "co", "kr", "me", "so", "id", "dev", "fi", "finance",
             "network", "exchange", "money", "trade", "tech", "info", "link", "to", "sh", "page", "site", "world", "global", "foundation",
             "capital", "cc", "tv", "build", "cash", "markets", "zone", "systems", "pro", "art", "club")

URL_THEN_KO = re.compile(r"(https?://[^\s)<>\]\"'" + _NOT_URL + r"]+?)([.,!?]*)(?=[" + _KO + r"])", re.I)
BARE_DOMAIN_THEN_KO = re.compile(
    r"(?<![\w@./:\-])((?:[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?\.)+(?:" + "|".join(sorted(BARE_TLDS, key=len, reverse=True)) + r")"
    r"(?:/[^\s)<>\]\"'" + _NOT_URL + r"]*)?)(?![A-Za-z0-9\-])([.,!?]*)(?=[" + _KO + r"])", re.I)
HASHTAG_THEN_KO = re.compile(r"(?<![&\w/])(#[A-Za-z][A-Za-z0-9_]{0,60})(?=[" + _KO + r"])")


def space_after_links(text):
    """'squid.inc에서' -> 'squid.inc 에서', 'https://madang.fun에서' -> 'https://madang.fun 에서', '#Tag에서' -> '#Tag 에서'.
    Non-strings are returned unchanged."""
    if not isinstance(text, str) or not text or not re.search("[" + _KO + "]", text):
        return text
    s = URL_THEN_KO.sub(lambda m: m.group(1) + m.group(2) + " ", text)
    s = BARE_DOMAIN_THEN_KO.sub(lambda m: m.group(1) + m.group(2) + " ", s)
    return HASHTAG_THEN_KO.sub(lambda m: m.group(1) + " ", s)


def install_telethon(client):
    """Telethon: every send_message / edit_message / send_file caption of `client` goes through space_after_links before parsing
    (one chokepoint, TelegramClient._parse_message_text, Telethon 1.x). Explicit formatting_entities bypass it untouched."""
    orig = client._parse_message_text
    if getattr(orig, "_link_spacing", False):
        return client

    async def _parse_message_text(message, parse_mode):
        return await orig(space_after_links(message), parse_mode)

    _parse_message_text._link_spacing = True
    client._parse_message_text = _parse_message_text
    return client


def install_ptb():
    """python-telegram-bot (v20+): every Bot API call goes through Bot._post. Space 'text' / 'caption' before sending.
    A payload that carries explicit entities / caption_entities is left untouched (their offsets must stay valid).
    Patches the class once; safe to call from several entry modules."""
    try:
        from telegram import Bot
    except Exception:
        return False
    orig = Bot._post
    if getattr(orig, "_link_spacing", False):
        return True

    async def _post(self, endpoint, data=None, *args, **kwargs):
        if isinstance(data, dict):
            if isinstance(data.get("text"), str) and not data.get("entities"):
                data["text"] = space_after_links(data["text"])
            if isinstance(data.get("caption"), str) and not data.get("caption_entities"):
                data["caption"] = space_after_links(data["caption"])
        return await orig(self, endpoint, data, *args, **kwargs)

    _post._link_spacing = True
    Bot._post = _post
    return True


def space_payload(payload):
    """Raw Bot API JSON (httpx/requests callers): space 'text' / 'caption' in place and return it."""
    if isinstance(payload, dict):
        if isinstance(payload.get("text"), str) and not payload.get("entities"):
            payload["text"] = space_after_links(payload["text"])
        if isinstance(payload.get("caption"), str) and not payload.get("caption_entities"):
            payload["caption"] = space_after_links(payload["caption"])
    return payload


def space_typefully_payload(payload):
    """Typefully v2 draft body: space every platforms.<p>.posts[].text in place and return it."""
    try:
        for plat in ((payload or {}).get("platforms") or {}).values():
            for post in (plat or {}).get("posts") or []:
                if isinstance(post, dict) and isinstance(post.get("text"), str):
                    post["text"] = space_after_links(post["text"])
    except Exception:
        pass
    return payload
