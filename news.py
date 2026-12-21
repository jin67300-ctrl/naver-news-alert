import os
import re
import html
import asyncio
import requests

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
# 2. 텔레그램 대화방 정보
# =====================================

TARGET_NAME = "건 안"
TARGET_ID = 1145876325


# =====================================
# 3. 네이버 뉴스 검색
# =====================================

def get_news():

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

    return response.json().get("items", [])


# =====================================
# 4. 메인 실행
# =====================================

async def main():

    print("네이버 속보 검색 시작")

    news = get_news()

    print(f"뉴스 {len(news)}개 검색 완료")

    client = TelegramClient(
        StringSession(SESSION),
        API_ID,
        API_HASH
    )

    await client.start()

    try:

        # 대화방 찾기
        dialogs = await client.get_dialogs(limit=None)

        target = next(
            (
                d for d in dialogs
                if d.is_user and d.id == TARGET_ID
            ),
            None
        )

        if target is None:
            raise Exception(
                f"대화방을 찾지 못했습니다: {TARGET_NAME} / {TARGET_ID}"
            )

        print(f"대화방 연결 성공: {target.name}")


        # =================================
        # 5. 기존 뉴스 중복 확인
        # =================================

        sent_links = set()

        sent_messages = await client.get_messages(
            target,
            limit=500
        )

        for msg in sent_messages:

            if msg.message:

                for word in msg.message.split():

                    if word.startswith(("https://", "http://")):
                        sent_links.add(word.rstrip(".,)"))

            for entity in (msg.entities or []):

                link = getattr(entity, "url", None)

                if link:
                    sent_links.add(link)

        print(
            f"기존 뉴스 링크 {len(sent_links)}개 확인 완료"
        )


        # =================================
        # 6. 새로운 뉴스 발송
        # =================================

        sent_count = 0

        for item in reversed(news):

            link = item.get("link", "")

            if not link or link in sent_links:
                continue

            raw_title = item.get("title", "")

            # HTML 특수문자 복원
            title = html.unescape(raw_title)

            # 네이버 강조 태그 제거
            title = re.sub(
                r"</?b>",
                "",
                title,
                flags=re.IGNORECASE
            )

            safe_title = html.escape(title)

            safe_link = html.escape(
                link,
                quote=True
            )

            # 제목 클릭 시 원문 이동
            message = (
                f'<a href="{safe_link}">'
                f'{safe_title}</a>'
            )

            await client.send_message(
                target,
                message,
                parse_mode="html",
                link_preview=False
            )

            sent_links.add(link)
            sent_count += 1

            print(f"뉴스 전송 완료: {title}")

            await asyncio.sleep(1)

        print(
            f"작업 완료: 새로운 뉴스 {sent_count}개 발송"
        )

    finally:

        await client.disconnect()

        print("텔레그램 연결 종료")


# =====================================
# 7. 실행
# =====================================

asyncio.run(main())
