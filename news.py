import os
import re
import html
import asyncio
import requests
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
# 4. 텔레그램 실행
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

        target_name = "안 건"

        target = None

        for d in dialogs:

            if not d.is_user:
                continue

            entity = d.entity

            first_name = getattr(
                entity, "first_name", ""
            ) or ""

            last_name = getattr(
                entity, "last_name", ""
            ) or ""

            full_name = f"{first_name} {last_name}".strip()

            names = [
                d.name or "",
                full_name,
                first_name
            ]

            if any(
                normalize_name(name) == normalize_name(target_name)
                for name in names
                if name
            ):

                target = d
                break

        if target is None:

            raise Exception(
                "텔레그램 대화방을 찾지 못했습니다."
            )

        print(f"대화방 연결 성공: {target.name}")


        # =================================
        # 5. 이미 전송한 뉴스 확인
        # =================================

        sent_links = set()

        sent_messages = await client.get_messages(
            target,
            limit=500
        )

        for msg in sent_messages:

            # 일반 URL 확인
            if msg.message:

                for word in msg.message.split():

                    if word.startswith("https://"):

                        sent_links.add(
                            word.rstrip(".,)")
                        )

            # 제목에 숨겨진 하이퍼링크 확인
            for entity in (msg.entities or []):

                link = getattr(entity, "url", None)

                if link:
                    sent_links.add(link)

        print(
            f"기존 뉴스 {len(sent_links)}개 확인 완료"
        )


        # =================================
        # 6. 새로운 뉴스만 발송
        # =================================

        sent_count = 0

        for item in reversed(news):

            link = item.get("link", "")

            if not link:
                continue

            if link in sent_links:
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

            # 텔레그램 HTML 안전 처리
            safe_title = html.escape(title)

            safe_link = html.escape(
                link,
                quote=True
            )

            # 제목 자체에 하이퍼링크 적용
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

            print(f"전송 완료: {title}")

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

