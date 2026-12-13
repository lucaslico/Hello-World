"""Leitura de feeds RSS de promoções (somente como sinal para revisão humana)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree

import httpx

MAX_FEED_BYTES = 5 * 1024 * 1024


@dataclass(frozen=True)
class FeedItem:
    title: str
    link: str
    guid: str
    published_at: datetime | None


def _date(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        parsed = parsedate_to_datetime(text.strip())
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_rss(content: bytes) -> list[FeedItem]:
    root = ElementTree.fromstring(content)
    items = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        guid = (node.findtext("guid") or link).strip()
        if title and guid:
            items.append(FeedItem(title, link, guid, _date(node.findtext("pubDate"))))
    return items


def fetch_feed(url: str, client: httpx.Client | None = None) -> list[FeedItem]:
    own = client is None
    client = client or httpx.Client(timeout=20, headers={"User-Agent": "EasyGoingFlightMonitor/0.1 (+rss)"})
    try:
        response = client.get(url, follow_redirects=True)
        response.raise_for_status()
        if len(response.content) > MAX_FEED_BYTES:
            raise ValueError("Feed maior que o limite permitido")
        return parse_rss(response.content)
    finally:
        if own:
            client.close()
