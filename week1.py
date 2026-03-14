"""
네이버 뉴스 검색 API를 활용한 뉴스 데이터 수집
"""

import os
import re
import json
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# ============================================================
# 1. API 인증 설정
# ============================================================
# 같은 폴더의 .env 파일에서 API 키를 불러옵니다.
load_dotenv(Path(__file__).parent / ".env")

CLIENT_ID = os.getenv("NAVER_CLIENT_ID")
CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET")


# ============================================================
# 2. 핵심 함수: 네이버 뉴스 검색 API 호출
# ============================================================
def search_news(query: str, display: int = 10, start: int = 1, sort: str = "date") -> dict:
    """
    네이버 뉴스 검색 API를 호출하여 결과를 반환합니다.

    Args:
        query: 검색어
        display: 한 번에 가져올 결과 수 (1~100)
        start: 검색 시작 위치 (1~1000)
        sort: 정렬 방식 ("sim": 정확도순, "date": 날짜순)

    Returns:
        API 응답 JSON (dict)
    """
    base_url = "https://openapi.naver.com/v1/search/news.json"
    params = urllib.parse.urlencode({
        "query": query,
        "display": display,
        "start": start,
        "sort": sort,
    })
    url = f"{base_url}?{params}"

    request = urllib.request.Request(url)
    request.add_header("X-Naver-Client-Id", CLIENT_ID)
    request.add_header("X-Naver-Client-Secret", CLIENT_SECRET)

    try:
        with urllib.request.urlopen(request) as response:
            body = response.read().decode("utf-8")
            return json.loads(body)
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        print(f"[API 오류] HTTP {e.code}: {e.reason}")
        print(f"  상세: {error_body}")
        if e.code == 401:
            print("  → 클라이언트 ID/Secret이 유효한지 확인하세요.")
            print("  → https://developers.naver.com/apps/#/list 에서 확인 가능합니다.")
        elif e.code == 403:
            print("  → 애플리케이션의 API 설정에서 '검색'이 활성화되어 있는지 확인하세요.")
        raise


# ============================================================
# 3. HTML 태그 제거 유틸리티
# ============================================================
def clean_html(text: str) -> str:
    """<b>, &quot; 등 HTML 태그/엔티티를 제거합니다."""
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return text.strip()


# ============================================================
# 4. 수집된 뉴스 항목 정리
# ============================================================
def parse_news_items(items: list[dict]) -> list[dict]:
    """API 응답의 items를 정리된 형태로 변환합니다."""
    parsed = []
    for item in items:
        parsed.append({
            "title": clean_html(item.get("title", "")),
            "description": clean_html(item.get("description", "")),
            "originallink": item.get("originallink", ""),
            "link": item.get("link", ""),
            "pubDate": item.get("pubDate", ""),
        })
    return parsed


# ============================================================
# 5. 페이지네이션을 활용한 대량 수집
# ============================================================
def collect_news(query: str, total_count: int = 100, sort: str = "date") -> list[dict]:
    """
    페이지네이션을 활용하여 여러 페이지의 뉴스를 수집합니다.

    Args:
        query: 검색어
        total_count: 수집할 총 뉴스 수 (최대 1000)
        sort: 정렬 방식

    Returns:
        수집된 뉴스 리스트
    """
    total_count = min(total_count, 1000)  # API 한계: 최대 1000건
    all_news = []
    display = 100  # 한 번에 최대 100건

    for start in range(1, total_count + 1, display):
        current_display = min(display, total_count - start + 1)
        print(f"  수집 중... start={start}, display={current_display}")

        result = search_news(query, display=current_display, start=start, sort=sort)
        items = result.get("items", [])

        if not items:
            print(f"  더 이상 결과 없음 (start={start}에서 중단)")
            break

        all_news.extend(parse_news_items(items))

    return all_news


# ============================================================
# 6. 결과 저장 (JSON / CSV)
# ============================================================
def save_to_json(news_list: list[dict], filepath: str):
    """수집 결과를 JSON 파일로 저장합니다."""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(news_list, f, ensure_ascii=False, indent=2)
    print(f"JSON 저장 완료: {filepath} ({len(news_list)}건)")


def save_to_csv(news_list: list[dict], filepath: str):
    """수집 결과를 CSV 파일로 저장합니다."""
    import csv

    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "description", "originallink", "link", "pubDate"])
        writer.writeheader()
        writer.writerows(news_list)
    print(f"CSV 저장 완료: {filepath} ({len(news_list)}건)")


# ============================================================
# 7. 실행
# ============================================================
if __name__ == "__main__":
    # --- 설정 ---
    QUERY = "삼성전자"
    TOTAL_COUNT = 300  # 수집할 뉴스 수 (최대 1000)
    SORT = "date"      # "date": 최신순, "sim": 정확도순

    print(f'[네이버 뉴스 수집] 검색어: "{QUERY}", 목표: {TOTAL_COUNT}건, 정렬: {SORT}')
    print("=" * 60)

    # --- 수집 ---
    news = collect_news(QUERY, total_count=TOTAL_COUNT, sort=SORT)
    print("=" * 60)
    print(f"총 {len(news)}건 수집 완료\n")

    # --- 결과 미리보기 (상위 5건) ---
    print("[상위 5건 미리보기]")
    for i, item in enumerate(news[:5], 1):
        print(f"  {i}. {item['title']}")
        print(f"     날짜: {item['pubDate']}")
        print(f"     요약: {item['description'][:80]}...")
        print(f"     원문: {item['originallink']}")
        print()

    # --- 저장 ---
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_to_json(news, f"100 dsai study/news_{QUERY}_{timestamp}.json")
    save_to_csv(news, f"100 dsai study/news_{QUERY}_{timestamp}.csv")
