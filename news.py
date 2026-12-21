import os
import requests
import asyncio
import html
from telethon import TelegramClient
from telethon.sessions import StringSession

NAVER_ID = os.environ["NAVER_CLIENT_ID"]
NAVER_SECRET = os.environ["NAVER_CLIENT_SECRET"]

API_ID = int(os.environ["TELEGRAM_API_ID"])
API_HASH = os.environ["TELEGRAM_API_HASH"]
SESSION = os.environ["TELEGRAM_SESSION"]

async def main():
    url = "https://openapi.naver.com/v1/search/news.json"

    headers = {
        "X-Naver-Client-Id": NAVER_ID,
        "X-Naver-Client-Secret": NAVER_SECRET
    }

    params = {
        "query": "속보",
        "display": 10,
        "sort": "date"
    }

    response = requests.get(
        url, headers=headers, params=params, timeout=20
    )
    response.raise_for_status()

    news = response.json().get("items", [])

    client = TelegramClient(
        StringSession(SESSION), API_ID, API_HASH
    )

    await client.start()

    try:
        dialogs = await client.get_dialogs()
        target_name = "안 건"

        target = next(
            (
                d.entity for d in dialogs
                if d.is_user and d.name == target_name
            ),
            None
        )

        if target is None:
            raise Exception("친구와의 1:1 대화방을 찾지 못했습니다.")

        sent_messages = await client.get_messages(
            target, limit=100
        )

        sent_text = "\n".join(
            msg.message or ""
            for msg in sent_messages
            if msg.out
        )

        for item in reversed(news):
            link = item["link"]

            if link in sent_text:
                continue

            title = html.unescape(
                item["title"].replace("<b>", "").replace("</b>", "")
            )

            description = html.unescape(
                item["description"].replace("<b>", "").replace("</b>", "")
            )

            message = (
                f"🚨 네이버 속보\n\n"
                f"{title}\n\n"
                f"{description}\n\n"
                f"{link}"
            )

            await client.send_message(target, message)

    finally:
        await client.disconnect()


asyncio.run(main())
