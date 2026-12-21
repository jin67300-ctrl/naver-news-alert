
import os
import requests
import asyncio
import unicodedata

from telethon import TelegramClient
from telethon.sessions import StringSession


# =====================================
# 1. 환경변수
# =====================================

NAVER_ID = os.environ["NAVER_CLIENT_ID"]
NAVER_SECRET = os.environ["NAVER_CLIENT_SECRET"]

API_ID = int(os.environ["TELEGRAM_API_ID"])
API_HASH = os.environ["TELEGRAM_API_HASH"]
SESSION = os.environ["TELEGRAM_SESSION"]


# =====================================
# 2. 이름 정리
# =====================================

def normalize_name(name):
    if not name:
        return ""

    name = unicodedata.normalize("NFKC", name)

    return "".join(name.split()).casefold()


# =====================================
# 3. 메인 실행
# =====================================

async def main():

    # 네이버 뉴스 검색
    print("네이버 뉴스 검색 시작")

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

    print(f"뉴스 {len(news)}개 검색 완료")

    # =================================
    # 4. 텔레그램 연결
    # =================================

    client = TelegramClient(
        StringSession(SESSION),
        API_ID,
        API_HASH
    )

    await client.start()

    try:

        # =================================
        # 5. 텔레그램 대화방 찾기
        # =================================

        print("텔레그램 대화방 검색 시작")

        dialogs = await client.get_dialogs(limit=None)

        target_name = "안 건"
        target = None

        for d in dialogs:

            entity = d.entity

            if not d.is_user:
                continue

            first_name = getattr(entity, "first_name", "") or ""
            last_name = getattr(entity, "last_name", "") or ""
            username = getattr(entity, "username", "") or ""

            full_name = f"{first_name} {last_name}".strip()

            names = [
                d.name or "",
                full_name,
                first_name,
                username
            ]

            if any(
                normalize_name(name) == normalize_name(target_name)
                for name in names
                if name
            ):
                target = d
                break

        if target is None:

            print("대화방을 찾지 못했습니다.")

            print("확인 가능한 대화방 이름:")

            count = 0

            for d in dialogs:

                if d.is_user and d.name:

                    print(
                        f"이름: {d.name!r}, "
                        f"ID: {d.id}"
                    )

                    count += 1

                    if count >= 30:
                        break

            raise Exception(
                "안 건 대화방을 찾지 못했습니다. "
                "대화방 이름을 확인하세요."
            )

        print(f"대화방 연결 성공: {target.name}")

        # =================================
        # 6. 기존 뉴스 링크 확인
        # =================================

        sent_messages = await client.get_messages(
            target,
            limit=100
        )

        sent_links = set()

        for msg in sent_messages:

            if not msg.message:
                continue

            for word in msg.message.split():

                if word.startswith("https://") or word.startswith("http://"):

                    link = word.rstrip(".,)")

                    if "naver.com" in link:
                        sent_links.add(link)

        print(f"기존 뉴스 링크 {len(sent_links)}개 확인")

        # =================================
        # 7. 새로운 뉴스 전송
        # =================================

        sent_count = 0

        for item in reversed(news):

            link = item.get("link", "")

            if not link:
                continue

            if link in sent_links:
                continue

            title = item.get("title", "")
            description = item.get("description", "")

            title = (
                title.replace("<b>", "")
                .replace("</b>", "")
            )

            description = (
                description.replace("<b>", "")
                .replace("</b>", "")
            )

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
            sent_count += 1

            print(f"뉴스 전송 완료: {title}")

            await asyncio.sleep(1)

        print(f"전체 전송 완료: {sent_count}개")

    finally:

        await client.disconnect()

        print("텔레그램 연결 종료")


# =====================================
# 8. 실행
# =====================================

asyncio.run(main())
