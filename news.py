
import os
import requests
import asyncio
import unicodedata

from telethon import TelegramClient
from telethon.sessions import StringSession


# 1. 환경변수 설정
NAVER_ID = os.environ["NAVER_CLIENT_ID"]
NAVER_SECRET = os.environ["NAVER_CLIENT_SECRET"]

API_ID = int(os.environ["TELEGRAM_API_ID"])
API_HASH = os.environ["TELEGRAM_API_HASH"]
SESSION = os.environ["TELEGRAM_SESSION"]


# 2. 대화방 이름 정리
def normalize_name(name):
    if not name:
        return ""

    return "".join(
        unicodedata.normalize("NFKC", name).split()
    ).casefold()


async def main():

    # 3. 네이버 뉴스 검색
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
        url,
        headers=headers,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    news = response.json().get("items", [])

    # 4. 텔레그램 개인 계정 연결
    client = TelegramClient(
        StringSession(SESSION),
        API_ID,
        API_HASH
    )

    await client.start()

    try:

        # 5. 개인 대화방 찾기
        dialogs = await client.get_dialogs()

        target_name = "안 건"
        target = None

        print("텔레그램 대화방 확인 시작")

        for d in dialogs:

            if d.is_user:

                print(f"대화방 이름: {d.name!r}")

                if normalize_name(d.name) == normalize_name(target_name):
                    target = d
                    break

        if target is None:
            raise Exception(
                "안 건 대화방을 찾지 못했습니다. "
                "텔레그램 대화방 이름을 확인하세요."
            )

        print(f"대화방 찾기 성공: {target.name}")

        # 6. 기존에 보낸 뉴스 링크 확인
        sent_messages = await client.get_messages(
            target,
            limit=100
        )

        sent_links = set()

        for msg in sent_messages:

            if not msg.message:
                continue

            for word in msg.message.split():

                if "https://" in word or "http://" in word:

                    link = word.strip(".,)")

                    if "naver.com" in link:
                        sent_links.add(link)

        # 7. 새로운 뉴스 전송
        for item in reversed(news):

            link = item.get("link", "")

            if not link:
                continue

            if link in sent_links:
                continue

            title = item.get("title", "")
            description = item.get("description", "")

            title = title.replace("<b>", "").replace("</b>", "")
            description = description.replace("<b>", "").replace("</b>", "")

            message = (
                f"📰 네이버 속보\n\n"
                f"{title}\n\n"
                f"{description}\n\n"
                f"{link}"
            )

            await client.send_message(
                target,
                message
            )

            sent_links.add(link)

            await asyncio.sleep(1)

    finally:
        await client.disconnect()


asyncio.run(main())
