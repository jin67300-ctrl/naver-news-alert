import os
import requests
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession

NAVER_ID = os.environ["NAVER_CLIENT_ID"]
NAVER_SECRET = os.environ["NAVER_CLIENT_SECRET"]

API_ID = int(os.environ["TELEGRAM_API_ID"])
API_HASH = os.environ["TELEGRAM_API_HASH"]
SESSION = os.environ["TELEGRAM_SESSION"]

async def main():
    url = "https://naverapihub.apigw.ntruss.com/search/v1/news"

    headers = {
        "X-NCP-APIGW-API-KEY-ID": NAVER_ID,
        "X-NCP-APIGW-API-KEY": NAVER_SECRET
    }

    params = {
        "query": "속보",
        "display": 10,
        "sort": "date",
        "format": "json"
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

    dialogs = await client.get_dialogs()
    target_name = "안 건"

    target = next(
        (d.entity for d in dialogs
         if d.is_user and d.name == target_name),
        None
    )

    if target is None:
        raise Exception("친구와의 1:1 대화방을 찾지 못했습니다.")

    sent_messages = await client.get_messages(target, limit=100)

    sent_links = {
        msg.message.split("https://")[-1].split()[0]
        for msg in sent_messages
        if msg.out and "https://" in msg.message
        and "naver.com" in msg.message
    }

    for item in reversed(news):
        link = item["link"]
        if link.split("https://")[-1] in sent_links:
            continue

        title = item["title"].replace("<b>", "").replace("</b>", "")
        description = item["description"].replace("<b>", "").replace("</b>", "")

        message = (
            f"🚨 네이버 속보\n\n{title}\n\n"
            f"{description}\n\n{link}"
        )

        await client.send_message(target, message)
        sent_links.add(link.split("https://")[-1])

    await client.disconnect()

asyncio.run(main())
