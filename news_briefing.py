"""
내 포트폴리오 뉴스 AI 브리핑 - Streamlit 대시보드
네이버 뉴스 API + OpenAI GPT를 활용한 종목별 뉴스 분석

[실행 방법]
    터미널에서 아래 명령어를 입력하면 브라우저에서 대시보드가 열립니다:
    streamlit run "100 dsai study/news_briefing.py"

[전체 흐름]
    1) 사용자가 포트폴리오 종목을 입력 (예: 삼성전자, SK하이닉스, 현대차)
    2) 각 종목에 대해 네이버 뉴스 API로 최신 뉴스 수집
    3) 수집된 뉴스를 GPT에게 보내서 요약 + 감성 분석
    4) 결과를 Streamlit 대시보드로 시각화
"""

# ============================================================
# 0. 라이브러리 임포트 (import)
# ============================================================
# import란?
#   다른 사람이 만들어둔 코드(라이브러리)를 가져다 쓰는 것.
#   예: import json → JSON 데이터를 다루는 기능을 가져옴
#   마치 엑셀에서 "추가 기능"을 설치하는 것과 비슷합니다.

import sys                  # 시스템 관련 설정 (파일 경로 등)
import json                 # JSON 데이터 처리 (API 응답이 JSON 형식으로 옴)
from pathlib import Path    # 파일/폴더 경로를 다루는 도구

# week1.py에서 만든 뉴스 수집 함수를 가져오기 위한 경로 설정
# __file__은 "현재 이 파일의 위치"를 뜻합니다.
# 같은 폴더에 있는 week1.py를 Python이 찾을 수 있도록 경로를 알려주는 코드입니다.
sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st      # Streamlit: Python 코드만으로 웹 대시보드를 만드는 라이브러리
from openai import OpenAI   # OpenAI: GPT API를 호출하기 위한 라이브러리

# week1.py에서 우리가 만든 뉴스 수집 함수를 가져옵니다.
# collect_news("삼성전자", total_count=30) 형태로 호출하면
# 네이버 뉴스 API에서 삼성전자 관련 뉴스 30건을 가져와줍니다.
from week1 import collect_news

# .env 파일에서 API 키를 읽어오기
# .env 파일이란?
#   비밀번호(API Key)를 코드에 직접 적지 않고 별도 파일에 저장해두는 관행입니다.
#   코드를 공유할 때 비밀번호가 노출되지 않도록 하는 보안 조치입니다.
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")


# ============================================================
# 1. OpenAI 클라이언트 생성
# ============================================================
# OpenAI()를 호출하면 GPT와 대화할 수 있는 "클라이언트"가 만들어집니다.
# 마치 카카오톡을 켜면 메시지를 보낼 준비가 되는 것처럼,
# 이 한 줄이 GPT에게 메시지를 보낼 준비를 합니다.
# 환경변수 OPENAI_API_KEY를 자동으로 읽어서 인증합니다.
client = OpenAI()


# ============================================================
# 2. GPT 뉴스 분석 함수
# ============================================================
# 이 함수가 프로젝트의 핵심입니다.
# "종목명"과 "뉴스 리스트"를 넣으면, GPT가 분석 결과를 돌려줍니다.
#
# [입력]
#   - stock_name: 종목명 (예: "삼성전자")
#   - news_list:  뉴스 리스트 (week1.py에서 수집한 뉴스 데이터)
#                 각 뉴스는 {"title": "제목", "description": "요약", ...} 형태의 딕셔너리
#
# [출력] GPT가 분석한 결과 (딕셔너리)
#   {
#     "summary":   "최근 뉴스 흐름 종합 요약 (3~5줄)",
#     "sentiment": "긍정" 또는 "부정" 또는 "중립",
#     "score":     1~10 사이 정수 (1=매우 부정, 10=매우 긍정),
#     "reason":    "왜 이렇게 판단했는지 근거",
#     "top_news":  [투자자가 주목할 뉴스 3건]
#   }
def analyze_stock_news(stock_name: str, news_list: list[dict]) -> dict:

    # --- Step 1: 뉴스 데이터를 GPT가 읽을 수 있는 텍스트로 변환 ---
    # news_list는 딕셔너리들의 리스트입니다. 예:
    #   [{"title": "삼성전자 실적 발표", "description": "영업이익 10조...", ...}, ...]
    #
    # 이것을 아래처럼 하나의 긴 문자열로 합칩니다:
    #   "- [날짜] 삼성전자 실적 발표: 영업이익 10조..."
    #   "- [날짜] 삼성전자 반도체 투자 확대: ..."
    #
    # "\n".join(...)은 리스트의 각 항목을 줄바꿈(\n)으로 연결하는 문법입니다.
    # f"..." 는 f-string이라고 하며, 변수 값을 문자열 안에 {중괄호}로 삽입하는 문법입니다.
    news_text = "\n".join(
        f"- [{item['pubDate']}] {item['title']}: {item['description']}"
        for item in news_list
    )

    # --- Step 2: GPT API 호출 ---
    # client.chat.completions.create()가 GPT에게 메시지를 보내는 함수입니다.
    #
    # 주요 파라미터 설명:
    #   model: 어떤 GPT 모델을 쓸지 선택 (gpt-4.1-nano는 빠르고 저렴한 모델)
    #   response_format: GPT의 응답을 JSON 형식으로 강제하는 옵션
    #                    이렇게 하면 GPT가 구조화된 데이터를 돌려줍니다.
    #   messages: GPT에게 보내는 대화 내용 (리스트 형태)
    #     - "system": GPT의 역할/성격을 정의 (예: "너는 금융 뉴스 분석 전문가야")
    #     - "user": 실제 분석할 데이터를 전달 (우리가 수집한 뉴스)
    response = client.chat.completions.create(
        model="gpt-4.1-nano",
        response_format={"type": "json_object"},
        messages=[
            # 시스템 메시지: GPT에게 "너는 ~한 전문가야. ~형식으로 대답해" 라고 지시
            {
                "role": "system",
                "content": (
                    "너는 금융 뉴스 분석 전문가야. "
                    "주어진 뉴스 목록을 분석하여 JSON 형식으로 응답해. "
                    "응답 형식:\n"
                    "{\n"
                    '  "summary": "해당 종목 관련 최근 뉴스 흐름 3~5줄 종합 요약",\n'
                    '  "sentiment": "긍정" 또는 "부정" 또는 "중립",\n'
                    '  "score": 1부터 10 사이 정수 (1=매우 부정, 10=매우 긍정),\n'
                    '  "reason": "감성 판단의 근거 1~2줄",\n'
                    '  "top_news": [\n'
                    '    {"title": "뉴스 제목", "summary": "한줄 요약"},\n'
                    '    {"title": "뉴스 제목", "summary": "한줄 요약"},\n'
                    '    {"title": "뉴스 제목", "summary": "한줄 요약"}\n'
                    "  ]\n"
                    "}\n"
                    "top_news는 투자자가 가장 주목해야 할 뉴스 3건을 선정해."
                ),
            },
            # 사용자 메시지: 실제 분석할 뉴스 데이터를 전달
            {
                "role": "user",
                "content": f"## {stock_name} 관련 최신 뉴스 ({len(news_list)}건)\n\n{news_text}",
            },
        ],
    )

    # --- Step 3: GPT 응답을 딕셔너리로 변환 ---
    # GPT의 응답은 문자열(str)로 옵니다. 예: '{"summary": "...", "score": 7}'
    # json.loads()는 이 JSON 문자열을 Python 딕셔너리로 변환합니다.
    # 딕셔너리로 바꿔야 result["score"], result["summary"] 처럼 값을 꺼내 쓸 수 있습니다.
    return json.loads(response.choices[0].message.content)


# ============================================================
# 3. 감성 점수 시각화 헬퍼 함수
# ============================================================
# "헬퍼 함수"란? 메인 로직을 돕는 작은 보조 함수입니다.
# 여기서는 감성 점수에 따라 색상과 이모지를 결정합니다.

def sentiment_color(score: int) -> str:
    """감성 점수(1~10)에 따라 색상을 반환합니다."""
    if score >= 7:      # 7 이상이면 긍정 → 초록색
        return "green"
    elif score >= 4:    # 4~6이면 중립 → 주황색
        return "orange"
    else:               # 3 이하면 부정 → 빨간색
        return "red"


def sentiment_emoji(sentiment: str) -> str:
    """감성 판단(긍정/부정/중립)에 따라 이모지를 반환합니다."""
    # 딕셔너리의 .get() 메서드:
    #   키가 있으면 해당 값을 반환, 없으면 기본값("⚪")을 반환합니다.
    #   if-elif-else를 한 줄로 쓸 수 있는 편리한 방법입니다.
    return {"긍정": "🟢", "부정": "🔴", "중립": "🟡"}.get(sentiment, "⚪")


# ============================================================
# 4. Streamlit 대시보드 UI
# ============================================================
# 여기서부터가 Streamlit 코드입니다.
# Streamlit은 Python 코드만으로 웹페이지를 만들어주는 라이브러리입니다.
# 아래 코드를 위에서 아래로 읽으면 웹페이지가 위에서 아래로 만들어집니다.

# --- 페이지 기본 설정 ---
# page_title: 브라우저 탭에 표시되는 제목
# page_icon: 탭 아이콘
# layout="wide": 화면 전체 너비를 사용
st.set_page_config(page_title="포트폴리오 뉴스 AI 브리핑", page_icon="📊", layout="wide")

# st.title(): 페이지 최상단에 큰 제목을 표시
st.title("📊 내 포트폴리오 뉴스 AI 브리핑")
# st.caption(): 제목 아래 작은 설명 텍스트
st.caption("네이버 뉴스 API + GPT 기반 종목별 뉴스 감성 분석")


# --- 사이드바: 포트폴리오 설정 ---
# st.sidebar는 웹페이지 왼쪽에 나타나는 사이드 메뉴입니다.
# with st.sidebar: 블록 안에 작성한 코드는 모두 사이드바에 표시됩니다.
with st.sidebar:
    st.header("⚙️ 포트폴리오 설정")

    # 기본 종목 리스트 (처음 실행 시 이 종목들이 세팅되어 있음)
    default_stocks = ["삼성전자", "SK하이닉스", "현대차"]

    # --- session_state란? ---
    # Streamlit은 버튼을 누르거나 값을 바꿀 때마다 코드 전체가 다시 실행됩니다.
    # 그러면 변수가 매번 초기화되어 사용자가 입력한 데이터가 사라집니다.
    # session_state는 "페이지가 다시 실행되어도 유지되는 저장소"입니다.
    # 마치 엑셀에서 시트를 닫았다 열어도 데이터가 남아있는 것처럼요.
    if "portfolio" not in st.session_state:
        st.session_state.portfolio = default_stocks.copy()

    # 종목 추가 입력칸
    # st.text_input(): 텍스트를 입력받는 칸을 만듭니다.
    # 사용자가 Enter를 누르면 new_stock에 입력값이 들어옵니다.
    new_stock = st.text_input("종목 추가", placeholder="종목명 입력 후 Enter")
    if new_stock and new_stock not in st.session_state.portfolio:
        st.session_state.portfolio.append(new_stock)  # 리스트에 추가
        st.rerun()  # 화면을 새로고침하여 추가된 종목을 바로 표시

    # 현재 포트폴리오에 등록된 종목 목록을 보여주기
    # 각 종목 옆에 삭제(❌) 버튼도 함께 표시합니다.
    st.subheader("현재 포트폴리오")
    stocks_to_remove = []
    for stock in st.session_state.portfolio:
        # st.columns(): 한 줄을 여러 칸으로 나눕니다. [3, 1]은 3:1 비율입니다.
        col1, col2 = st.columns([3, 1])
        col1.write(stock)                                   # 왼쪽 칸: 종목명
        if col2.button("❌", key=f"del_{stock}"):           # 오른쪽 칸: 삭제 버튼
            stocks_to_remove.append(stock)

    # 삭제 버튼이 눌린 종목을 제거
    for stock in stocks_to_remove:
        st.session_state.portfolio.remove(stock)
        st.rerun()

    st.divider()  # 구분선

    # 종목당 수집할 뉴스 건수를 슬라이더로 설정
    # st.slider(라벨, 최솟값, 최댓값, 기본값, 스텝)
    news_count = st.slider("종목당 뉴스 수집 건수", 10, 100, 30, step=10)

    # 분석 시작 버튼
    # type="primary": 파란색 강조 버튼
    # use_container_width=True: 사이드바 너비에 맞춤
    analyze_btn = st.button("🚀 분석 시작", type="primary", use_container_width=True)


# ============================================================
# 5. 분석 실행 로직
# ============================================================
# "분석 시작" 버튼이 눌렸을 때 실행되는 코드입니다.
# 각 종목에 대해:
#   1) 네이버 뉴스 API로 뉴스를 수집하고
#   2) GPT에게 분석을 맡기고
#   3) 결과를 session_state에 저장합니다.

if analyze_btn:
    if not st.session_state.portfolio:
        st.warning("포트폴리오에 종목을 추가해주세요.")
    else:
        results = {}  # 종목별 분석 결과를 담을 딕셔너리

        # 진행 상황 표시 바 (0% → 100%)
        progress = st.progress(0, text="분석 준비 중...")
        total = len(st.session_state.portfolio)

        # enumerate()는 리스트를 순회하면서 인덱스(i)도 함께 받는 함수입니다.
        # 예: enumerate(["삼성전자", "SK하이닉스"]) → (0, "삼성전자"), (1, "SK하이닉스")
        for i, stock in enumerate(st.session_state.portfolio):

            # --- 단계 1: 뉴스 수집 ---
            progress.progress(
                (i * 2) / (total * 2),
                text=f"📰 {stock} 뉴스 수집 중...",
            )
            # collect_news()는 week1.py에서 가져온 함수입니다.
            # 네이버 뉴스 API를 호출하여 해당 종목의 최신 뉴스를 수집합니다.
            news = collect_news(stock, total_count=news_count, sort="date")

            if not news:
                results[stock] = {"error": "뉴스를 찾을 수 없습니다."}
                continue  # 이 종목은 건너뛰고 다음 종목으로

            # --- 단계 2: GPT 분석 ---
            progress.progress(
                (i * 2 + 1) / (total * 2),
                text=f"🤖 {stock} GPT 분석 중...",
            )
            # 위에서 정의한 analyze_stock_news() 함수를 호출합니다.
            analysis = analyze_stock_news(stock, news)

            # 결과를 딕셔너리에 저장
            # results["삼성전자"] = {"analysis": {GPT 분석 결과}, "news": [수집된 뉴스]}
            results[stock] = {"analysis": analysis, "news": news}

        progress.progress(1.0, text="✅ 분석 완료!")

        # 분석 결과를 session_state에 저장 (페이지가 새로고침되어도 유지)
        st.session_state.results = results


# ============================================================
# 6. 분석 결과 대시보드 표시
# ============================================================
# session_state에 분석 결과가 있을 때만 표시합니다.
# (분석 버튼을 한 번이라도 눌러야 결과가 생김)

if "results" in st.session_state and st.session_state.results:
    results = st.session_state.results

    # --- 6-1. 포트폴리오 전체 요약 ---
    # 모든 종목의 감성 점수를 한눈에 보여주는 섹션
    st.header("📋 포트폴리오 전체 요약")
    scores = []

    # st.columns(N): 화면을 N개의 칸으로 나눕니다.
    # 종목이 3개면 3칸으로 나눠서 각각의 점수를 표시합니다.
    summary_cols = st.columns(len(results))

    for i, (stock, data) in enumerate(results.items()):
        if "error" in data:
            summary_cols[i].metric(stock, "N/A")
            continue

        analysis = data["analysis"]
        score = analysis.get("score", 5)
        sentiment = analysis.get("sentiment", "중립")
        scores.append(score)

        # st.metric(): 숫자를 크게 표시하는 위젯 (주로 KPI 대시보드에서 사용)
        summary_cols[i].metric(
            label=stock,
            value=f"{sentiment_emoji(sentiment)} {score}/10",
            help=analysis.get("reason", ""),  # 마우스를 올리면 근거가 표시됨
        )

    # 전체 포트폴리오의 평균 감성 점수 계산
    if scores:
        avg_score = sum(scores) / len(scores)
        avg_sentiment = "긍정" if avg_score >= 7 else ("부정" if avg_score < 4 else "중립")
        st.info(
            f"**포트폴리오 평균 감성 점수: {avg_score:.1f}/10 ({avg_sentiment})**"
        )

    st.divider()

    # --- 6-2. 종목별 상세 분석 (탭) ---
    # st.tabs(): 탭 형태로 종목별 상세 분석을 보여줍니다.
    # 브라우저에서 "삼성전자" | "SK하이닉스" | "현대차" 탭을 클릭하면
    # 해당 종목의 상세 분석이 표시됩니다.
    st.header("🔍 종목별 상세 분석")
    tabs = st.tabs(list(results.keys()))

    # zip()은 두 리스트를 동시에 순회하는 함수입니다.
    # zip([탭1, 탭2], [데이터1, 데이터2]) → (탭1, 데이터1), (탭2, 데이터2)
    for tab, (stock, data) in zip(tabs, results.items()):
        with tab:
            if "error" in data:
                st.error(data["error"])
                continue

            analysis = data["analysis"]
            news = data["news"]

            # 감성 점수 + 종합 요약을 좌우로 나눠서 표시
            col1, col2 = st.columns([1, 2])  # 1:2 비율
            with col1:
                score = analysis.get("score", 5)
                sentiment = analysis.get("sentiment", "중립")
                st.metric("감성 점수", f"{score}/10")
                color = sentiment_color(score)
                st.markdown(
                    f"**판단:** :{color}[{sentiment_emoji(sentiment)} {sentiment}]"
                )
                st.caption(analysis.get("reason", ""))

            with col2:
                st.subheader("종합 요약")
                st.write(analysis.get("summary", ""))

            # GPT가 선정한 주요 뉴스 TOP 3
            st.subheader("⭐ 주요 뉴스 TOP 3")
            for j, top in enumerate(analysis.get("top_news", []), 1):
                st.markdown(f"**{j}. {top.get('title', '')}**")
                st.caption(top.get("summary", ""))

            # 수집된 전체 뉴스 목록 (접었다 펼 수 있는 expander)
            # st.expander(): 클릭하면 펼쳐지는 섹션. 기본은 접혀 있습니다.
            with st.expander(f"📰 전체 수집 뉴스 ({len(news)}건)"):
                for item in news:
                    st.markdown(
                        f"- [{item['title']}]({item['originallink']})  \n"
                        f"  <sub>{item['pubDate']}</sub>",
                        unsafe_allow_html=True,
                    )
