import os
import glob
import time
import socket
import logging
import webbrowser
import subprocess
import sys
import numpy as np
import pandas as pd
import streamlit as st

for logger_name in [
    "streamlit",
    "streamlit.runtime.caching.cache_data_api",
    "streamlit.runtime.scriptrunner_utils.script_run_context",
    "streamlit.runtime.state.session_state_proxy"
]:
    logging.getLogger(logger_name).setLevel(logging.ERROR)

ACTIVITY_GENERAL = {
    "1. 비활동적": {
        "남성": 1.0,
        "여성": 1.0,
        "desc": "일상생활에 필요한 최소한의 움직임만 있는 수준입니다. 주로 앉아서 일하는 사무직·학생이며 별도의 운동을 전혀 하지 않는 경우, 하루 걸음 수가 매우 적고 출퇴근 외 신체 활동이 거의 없음"
    },
    "2. 저활동적": {
        "남성": 1.11,
        "여성": 1.12,
        "desc": "가벼운 일상 활동과 주 1∼2회 가벼운 운동을 하는 수준입니다. 사무직이나 학생이지만 일상적인 걷기(출퇴근, 통학 등)를 꾸준히 하는 경우, 주 1∼2회 가벼운 산책, 스트레칭, 조깅 등을 병행함"
    },
    "3. 활동적": {
        "남성": 1.25,
        "여성": 1.27,
        "desc": "규칙적인 중강도 운동을 하거나 활동량이 많은 직업을 가진 수준입니다. 주 3∼5회 이상 헬스(웨이트 트레이닝), 러닝, 수영 등 땀이 나는 운동을 규칙적으로 수행, 서서 일하거나 이동이 많은 직업(서비스직, 배달, 현장직 등)"
    },
    "4. 매우 활동적": {
        "남성": 1.45,
        "여성": 1.48,
        "desc": "매일 고강도 운동을 하거나 육체노동 강도가 매우 높은 수준입니다. 주 6∼7회 고강도 웨이트 트레이닝, 마라톤, 크로스핏 등 격렬한 훈련을 소화하는 운동선수·트레이너 수준, 건설 현장 등 하루 종일 강도 높은 육체노동을 하는 경우"
    }
}

MODE_SPECS = {
    "일반인": {
        "cal_mult": 1.0,
        "carb_ratio": 0.60,
        "prot_ratio": 0.15,
        "fat_ratio": 0.25,
        "sodium_max": 2000.0,
        "sugar_ratio": 0.10,
        "sat_fat_ratio": 0.07,
        "trans_fat_ratio": 0.01,
        "chol_max": 300.0,
        "micro_mult": {
            "식이섬유": 1.0, "칼슘": 1.0, "철분": 1.0, "칼륨": 1.0, "인": 1.0,
            "비타민A": 1.0, "티아민": 1.0, "리보플라빈": 1.0, "니아신": 1.0, "비타민C": 1.0, "비타민D": 1.0
        }
    },
    "다이어트": {
        "cal_mult": 0.8,
        "carb_ratio": 0.45,
        "prot_ratio": 0.30,
        "fat_ratio": 0.25,
        "sodium_max": 1800.0,
        "sugar_ratio": 0.05,
        "sat_fat_ratio": 0.06,
        "trans_fat_ratio": 0.005,
        "chol_max": 250.0,
        "micro_mult": {
            "식이섬유": 1.2, "칼슘": 1.1, "철분": 1.0, "칼륨": 1.1, "인": 1.0,
            "비타민A": 1.0, "티아민": 1.0, "리보플라빈": 1.1, "니아신": 1.1, "비타민C": 1.2, "비타민D": 1.5
        }
    },
    "린매스업": {
        "cal_mult": 1.1,
        "carb_ratio": 0.50,
        "prot_ratio": 0.25,
        "fat_ratio": 0.25,
        "sodium_max": 2000.0,
        "sugar_ratio": 0.07,
        "sat_fat_ratio": 0.07,
        "trans_fat_ratio": 0.01,
        "chol_max": 300.0,
        "micro_mult": {
            "식이섬유": 1.0, "칼슘": 1.1, "철분": 1.1, "칼륨": 1.1, "인": 1.0,
            "비타민A": 1.0, "티아민": 1.15, "리보플라빈": 1.15, "니아신": 1.15, "비타민C": 1.3, "비타민D": 1.5
        }
    },
    "벌크업": {
        "cal_mult": 1.2,
        "carb_ratio": 0.55,
        "prot_ratio": 0.20,
        "fat_ratio": 0.25,
        "sodium_max": 2300.0,
        "sugar_ratio": 0.10,
        "sat_fat_ratio": 0.08,
        "trans_fat_ratio": 0.01,
        "chol_max": 350.0,
        "micro_mult": {
            "식이섬유": 1.0, "칼슘": 1.1, "철분": 1.1, "칼륨": 1.1, "인": 1.0,
            "비타민A": 1.0, "티아민": 1.2, "리보플라빈": 1.2, "니아신": 1.2, "비타민C": 1.5, "비타민D": 1.5
        }
    }
}

NUTRIENT_META = [
    ("열량", "핵심(채움)", "kcal"),
    ("탄수화물", "핵심(채움)", "g"),
    ("단백질", "핵심(채움)", "g"),
    ("지방", "핵심(채움)", "g"),
    ("나트륨", "과잉주의(상한)", "mg"),
    ("당류", "과잉주의(상한)", "g"),
    ("포화지방산", "과잉주의(상한)", "g"),
    ("트랜스지방산", "과잉주의(상한)", "g"),
    ("콜레스테롤", "과잉주의(상한)", "mg"),
    ("식이섬유", "미량(식이섬유)", "g"),
    ("칼슘", "미량(무기질)", "mg"),
    ("철분", "미량(무기질)", "mg"),
    ("칼륨", "미량(무기질)", "mg"),
    ("인", "미량(무기질)", "mg"),
    ("비타민A", "미량(비타민)", "μg RAE"),
    ("티아민", "미량(비타민B1)", "mg"),
    ("리보플라빈", "미량(비타민B2)", "mg"),
    ("니아신", "미량(비타민B3)", "mg"),
    ("비타민C", "미량(비타민)", "mg"),
    ("비타민D", "미량(비타민)", "μg")
]

NUTRIENT_COLS = [item[0] for item in NUTRIENT_META]
EMPTY_COLUMNS = ["표시명", "식품명", "분류", "기본중량"] + NUTRIENT_COLS

CSV_COL_MAP = {
    "에너지(kcal)": "열량",
    "탄수화물(g)": "탄수화물",
    "단백질(g)": "단백질",
    "지방(g)": "지방",
    "나트륨(mg)": "나트륨",
    "당류(g)": "당류",
    "포화지방산(g)": "포화지방산",
    "트랜스지방산(g)": "트랜스지방산",
    "콜레스테롤(mg)": "콜레스테롤",
    "식이섬유(g)": "식이섬유",
    "칼슘(mg)": "칼슘",
    "철(mg)": "철분",
    "칼륨(mg)": "칼륨",
    "인(mg)": "인",
    "비타민 A(μg RAE)": "비타민A",
    "티아민(mg)": "티아민",
    "리보플라빈(mg)": "리보플라빈",
    "니아신(mg)": "니아신",
    "비타민 C(mg)": "비타민C",
    "비타민 D(μg)": "비타민D"
}

FOOD_GUIDE = {
    "열량": "현미밥, 고구마, 닭가슴살, 견과류",
    "탄수화물": "현미밥, 고구마, 오트밀, 식빵",
    "단백질": "닭가슴살, 계란, 두부, 연어, 소고기",
    "지방": "아몬드, 연어, 우유, 계란",
    "식이섬유": "현미밥, 오트밀, 브로콜리, 사과",
    "칼슘": "우유, 요거트, 멸치볶음, 두부",
    "철분": "소고기, 계란, 시금치나물, 두부",
    "칼륨": "바나나, 감자, 시금치나물, 고구마",
    "인": "닭가슴살, 우유, 아몬드, 연어",
    "비타민A": "당근, 고구마, 계란, 시금치나물",
    "티아민": "돼지고기, 현미밥, 연어, 오트밀",
    "리보플라빈": "우유, 계란, 아몬드, 버섯볶음",
    "니아신": "닭가슴살, 참치, 연어",
    "비타민C": "브로콜리, 사과, 토마토",
    "비타민D": "연어, 계란, 우유",
    "나트륨": "김치, 국·찌개류, 라면 과잉 섭취 주의",
    "당류": "탄산음료, 케이크, 디저트류 섭취 주의",
    "포화지방산": "삼겹살, 치킨, 피자 과다 섭취 주의",
    "트랜스지방산": "튀김류, 패스트푸드 섭취 제한",
    "콜레스테롤": "계란노른자, 내장류 과다 섭취 주의"
}

NON_MEAL_PATTERN = (
    "소금|천일염|식용유|설탕|간장|고추장|된장|참기름|들기름|후추|고춧가루|식초|마요네즈|케첩|"
    "물엿|올리고당|향신료|조미료|춘장|소스|분말|가루|원액|농축액|엑기스|시럽|육수|다시마|액젓|쌈장|"
    "드레싱|양념장|기름장|주류|맥주|소주|막걸리|와인|위스키|빙수|케이크|과자|초콜릿|사탕|젤리|아이스크림|"
    "마카롱|도넛|쿠키|타르트|와플|크로플|스낵|껌|캔디|탄산|콜라|사이다|에이드|라떼|프라페|스무디|커피|차|음료|주스"
)

SNACK_EXCLUDE_PATTERN = (
    "소금|천일염|식용유|설탕|간장|고추장|된장|참기름|들기름|후추|고춧가루|식초|마요네즈|케첩|"
    "물엿|올리고당|향신료|조미료|춘장|소스|분말|가루|원액|농축액|엑기스|시럽|육수|다시마|액젓|쌈장|"
    "드레싱|양념장|기름장|주류|맥주|소주|막걸리|와인|위스키"
)

def inject_custom_styles():
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] {
            border-right: 2px solid rgba(71, 85, 105, 0.45);
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            border: 1.5px solid rgba(100, 116, 139, 0.55) !important;
            border-radius: 12px !important;
            padding: 16px !important;
            background-color: rgba(148, 163, 184, 0.05);
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
            margin-bottom: 12px;
        }
        [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
            border: 1.5px solid rgba(71, 85, 105, 0.6) !important;
            border-radius: 10px !important;
            padding: 14px !important;
            background-color: rgba(148, 163, 184, 0.08);
            margin-bottom: 14px;
        }
        [data-testid="stMetric"] {
            border: 1.5px solid rgba(100, 116, 139, 0.45);
            border-radius: 10px;
            padding: 12px 14px;
            background-color: rgba(148, 163, 184, 0.08);
        }
        .stSelectbox div[data-baseweb="select"] > div,
        .stNumberInput div[data-baseweb="input"],
        .stTextInput div[data-baseweb="input"] {
            border: 1.5px solid rgba(71, 85, 105, 0.65) !important;
            border-radius: 8px !important;
        }
        .stSelectbox div[data-baseweb="select"] > div:focus-within,
        .stNumberInput div[data-baseweb="input"]:focus-within,
        .stTextInput div[data-baseweb="input"]:focus-within {
            border: 2px solid rgb(37, 99, 235) !important;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.2) !important;
        }
        .stRadio > div[role="radiogroup"] {
            border: 1.5px solid rgba(100, 116, 139, 0.45);
            border-radius: 8px;
            padding: 8px 12px;
            background-color: rgba(148, 163, 184, 0.06);
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            padding: 6px;
            border: 1.5px solid rgba(100, 116, 139, 0.45);
            border-radius: 10px;
            background-color: rgba(148, 163, 184, 0.08);
        }
        .stTabs [data-baseweb="tab"] {
            border: 1px solid rgba(100, 116, 139, 0.35);
            border-radius: 8px;
            padding: 8px 16px;
            font-weight: 600;
        }
        .stTabs [aria-selected="true"] {
            background-color: rgba(37, 99, 235, 0.15) !important;
            border: 1.5px solid rgb(37, 99, 235) !important;
        }
        [data-testid="stExpander"] {
            border: 1.5px solid rgba(100, 116, 139, 0.5) !important;
            border-radius: 10px !important;
        }
        .stButton > button {
            border: 1.5px solid rgba(71, 85, 105, 0.6) !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }
        .sec-header {
            font-size: 1.12rem;
            font-weight: 700;
            padding: 6px 12px;
            margin-bottom: 12px;
            border-left: 5px solid rgb(37, 99, 235);
            background-color: rgba(37, 99, 235, 0.08);
            border-radius: 0 8px 8px 0;
        }
        .side-header {
            font-size: 1.02rem;
            font-weight: 700;
            padding: 5px 10px;
            margin-bottom: 10px;
            border-left: 4px solid rgb(16, 185, 129);
            background-color: rgba(16, 185, 129, 0.1);
            border-radius: 0 6px 6px 0;
        }
        .sub-divider {
            border-top: 1.5px dashed rgba(100, 116, 139, 0.4);
            margin: 12px 0;
        }
        .target-box {
            border: 1.5px solid rgba(37, 99, 235, 0.5);
            background-color: rgba(37, 99, 235, 0.08);
            border-radius: 8px;
            padding: 10px 12px;
            margin-top: 8px;
            font-weight: 600;
            line-height: 1.5;
        }
        .desc-box {
            border: 1px solid rgba(100, 116, 139, 0.45);
            background-color: rgba(148, 163, 184, 0.1);
            border-radius: 8px;
            padding: 8px 10px;
            font-size: 0.83rem;
            line-height: 1.45;
            margin-top: 6px;
            margin-bottom: 8px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

def render_main_header(title_text):
    st.markdown(f"<div class='sec-header'>{title_text}</div>", unsafe_allow_html=True)

def render_side_header(title_text):
    st.markdown(f"<div class='side-header'>{title_text}</div>", unsafe_allow_html=True)

def render_dashed_line():
    st.markdown("<div class='sub-divider'></div>", unsafe_allow_html=True)

def find_default_csv_path():
    search_dirs = [os.getcwd()]
    if "__file__" in globals():
        search_dirs.append(os.path.dirname(os.path.abspath(__file__)))
    for sub in ["Downloads", "Desktop", "Documents", ".spyder-py3"]:
        p = os.path.expanduser(f"~/{sub}")
        if os.path.isdir(p):
            search_dirs.append(p)

    target_names = [
        "전국통합식품영양성분정보표준데이터 (1).csv",
        "전국통합식품영양성분정보표준데이터.csv"
    ]
    for d in search_dirs:
        for fname in target_names:
            candidate = os.path.join(d, fname)
            if os.path.isfile(candidate):
                return candidate
        matched = sorted(glob.glob(os.path.join(d, "*전국통합식품영양성분정보표준데이터*.csv")))
        if matched:
            return matched[0]
    return None

def parse_csv_source(file_source):
    raw = None
    for enc in ["cp949", "utf-8-sig", "euc-kr", "utf-8"]:
        try:
            if hasattr(file_source, "seek"):
                file_source.seek(0)
            raw = pd.read_csv(file_source, encoding=enc, low_memory=False)
            break
        except Exception:
            raw = None

    if raw is None or "식품명" not in raw.columns:
        return pd.DataFrame(columns=EMPTY_COLUMNS)

    req_cols = [c for c in ["에너지(kcal)", "탄수화물(g)", "단백질(g)", "지방(g)"] if c in raw.columns]
    if req_cols:
        raw = raw.dropna(subset=req_cols).copy()

    clean = pd.DataFrame()
    clean["식품명"] = raw["식품명"].astype(str).str.strip()
    clean["데이터구분명"] = (
        raw["데이터구분명"].fillna("일반식품").astype(str).str.strip()
        if "데이터구분명" in raw.columns
        else "음식"
    )

    if "식품중량" in raw.columns:
        w_num = pd.to_numeric(raw["식품중량"].astype(str).str.extract(r"(\d+\.?\d*)")[0], errors="coerce").fillna(150.0)
    else:
        w_num = pd.Series(150.0, index=raw.index)
    clean["기본중량"] = np.where((w_num >= 20.0) & (w_num <= 600.0), w_num, 150.0)

    for src_col, dst_col in CSV_COL_MAP.items():
        if src_col in raw.columns:
            clean[dst_col] = pd.to_numeric(raw[src_col], errors="coerce").fillna(0.0)
        else:
            clean[dst_col] = 0.0

    meals = clean[clean["데이터구분명"] == "음식"].copy()
    if meals.empty:
        meals = clean.copy()

    meals["표시명"] = meals["식품명"].str.split("_").str[0].str.strip()
    meals["표시명"] = meals["표시명"].str.replace(r"\s*\(.*?\)\s*", "", regex=True).str.strip()
    meals = meals[meals["표시명"] != ""]

    grouped_meals = meals.groupby("표시명", as_index=False)[["기본중량"] + NUTRIENT_COLS].median()
    grouped_meals["식품명"] = grouped_meals["표시명"]
    grouped_meals["분류"] = "음식"

    core_rules = [
        ("피자", clean["식품명"].str.startswith("피자_", na=False), "음식", 200),
        ("라면", clean["식품명"].str.startswith("라면_", na=False), "음식", 500),
        ("치킨", clean["식품명"].str.startswith("닭튀김", na=False), "음식", 250),
        ("양념치킨", clean["식품명"].str.contains("닭강정|양념치킨", na=False) & (~clean["식품명"].str.contains("치밥|도시락|볶음밥|소스", na=False)), "음식", 250),
        ("햄버거", clean["식품명"].str.startswith(("버거", "햄버거"), na=False), "음식", 200),
        ("닭가슴살", clean["식품명"].str.contains("닭가슴살", na=False) & (clean["단백질"] >= 18.0) & (clean["탄수화물"] <= 6.0) & (clean["열량"] <= 180.0), "음식", 150),
        ("닭가슴살 소시지", clean["식품명"].str.contains("닭가슴살", na=False) & clean["식품명"].str.contains("소시지|후랑크", na=False), "간식", 100),
        ("닭가슴살 스테이크", clean["식품명"].str.contains("닭가슴살", na=False) & clean["식품명"].str.contains("스테이크", na=False) & (~clean["식품명"].str.contains("밥|도시락", na=False)), "음식", 150),
        ("현미밥", clean["식품명"].str.contains("순 현미밥|현미밥", na=False) & (~clean["식품명"].str.contains("&|x|X|볶음|덮밥|도시락|김밥|닭|불고기|제육|오리", na=False)), "음식", 210),
        ("계란", clean["식품명"].isin(["달걀_삶은것", "달걀"]), "음식", 100),
        ("삶은 계란", clean["식품명"] == "달걀_삶은것", "음식", 100),
        ("계란후라이", clean["식품명"].str.contains("달걀후라이|달걀부침", na=False), "음식", 60),
        ("계란말이", clean["식품명"].str.contains("달걀말이", na=False), "음식", 100),
        ("계란찜", clean["식품명"] == "달걀찜", "음식", 150),
        ("두부", clean["식품명"].str.contains("두부", na=False) & (~clean["식품명"].str.contains("찌개|국|전골|조림|볶음|무침|김치|과자|칩|스낵|샐러드|스테이크|만두|동그랑땡|달걀", na=False)) & (clean["열량"] <= 140.0), "음식", 150),
        ("연어", clean["식품명"].str.contains("연어구이|훈제연어스테이크", na=False), "음식", 150),
        ("삼겹살", clean["식품명"].str.contains("삼겹살구이", na=False), "음식", 180),
        ("소고기", clean["식품명"].str.contains("소고기구이|수육_소고기", na=False), "음식", 150),
        ("그릭요거트", clean["식품명"].str.contains("그릭요거트|그릭 요거트", na=False) & (~clean["식품명"].str.contains("케이크|크로플|아이스크림|빙수|과자|초콜릿|빵", na=False)) & (clean["열량"] <= 200.0), "간식", 150),
        ("요거트", clean["식품명"].str.contains("플레인요거트|마시는요거트", na=False) & (~clean["식품명"].str.contains("케이크|크로플|아이스크림|빙수", na=False)), "간식", 150),
        ("단백질 쉐이크", clean["식품명"].str.contains("단백질쉐이크|프로틴", na=False) & (~clean["식품명"].str.contains("쿠키|바|초코볼|칩|빵|죽", na=False)), "간식", 40),
        ("두유", clean["식품명"].str.contains("두유", na=False) & (~clean["식품명"].str.contains("케이크|아이스크림|라떼|크림|면|빵", na=False)) & (clean["열량"] <= 100.0), "간식", 190),
        ("아몬드", clean["식품명"].str.contains("아몬드", na=False) & (clean["열량"] >= 500.0) & (clean["단백질"] >= 15.0), "간식", 30),
        ("오트밀", clean["식품명"].str.contains("오트밀", na=False) & (~clean["식품명"].str.contains("쿠키|스콘|빵|케이크|초콜릿|바", na=False)), "음식", 50),
        ("사과", clean["식품명"].str.contains("사과", na=False) & (clean["열량"] >= 40.0) & (clean["열량"] <= 75.0) & (clean["지방"] <= 1.0) & (~clean["식품명"].str.contains("주스|음료|차|식초|케이크|빵", na=False)), "간식", 180),
        ("바나나", clean["식품명"].str.contains("바나나", na=False) & (clean["열량"] >= 70.0) & (clean["열량"] <= 115.0) & (clean["지방"] <= 1.5) & (~clean["식품명"].str.contains("라떼|우유|주스|음료|스무디", na=False)), "간식", 120),
        ("토마토", clean["식품명"].str.contains("토마토", na=False) & (clean["열량"] <= 45.0) & (clean["지방"] <= 1.0) & (~clean["식품명"].str.contains("주스|소스|케첩|커피|차|에이드", na=False)), "간식", 150),
        ("브로콜리", clean["식품명"].str.startswith("브로콜리", na=False), "음식", 100),
        ("아메리카노", clean["식품명"].str.contains("커피_아메리카노", na=False), "간식", 350)
    ]

    core_rows = []
    for rep_name, mask_cond, cat_name, def_weight in core_rules:
        sub = clean[mask_cond]
        if not sub.empty:
            med = sub[NUTRIENT_COLS].median()
            item_dict = {
                "표시명": rep_name,
                "식품명": rep_name,
                "분류": cat_name,
                "기본중량": def_weight
            }
            for col in NUTRIENT_COLS:
                item_dict[col] = round(float(med[col]), 2)
            core_rows.append(item_dict)

    core_df = pd.DataFrame(core_rows) if core_rows else pd.DataFrame(columns=EMPTY_COLUMNS)
    merged = pd.concat([core_df, grouped_meals[EMPTY_COLUMNS]], ignore_index=True)
    merged = merged.drop_duplicates(subset=["표시명"], keep="first").copy()
    merged["기본중량"] = merged["기본중량"].round(0).astype(int)
    for col in NUTRIENT_COLS:
        merged[col] = merged[col].round(2)
    merged = merged.sort_values(by="표시명").reset_index(drop=True)
    return merged

def get_food_dataframe(uploaded_file=None):
    if uploaded_file is not None:
        return parse_csv_source(uploaded_file)
    auto_path = find_default_csv_path()
    if auto_path is not None:
        cached_key = f"simple_csv_df_{auto_path}"
        if cached_key not in st.session_state:
            st.session_state[cached_key] = parse_csv_source(auto_path)
        return st.session_state[cached_key]
    return pd.DataFrame(columns=EMPTY_COLUMNS)

def search_foods(keyword, food_df):
    kw = keyword.strip()
    if food_df.empty or not kw:
        return food_df
    matched = food_df[food_df["표시명"].str.contains(kw, case=False, na=False)].copy()
    if matched.empty:
        return matched
    ranks = np.where(
        matched["표시명"] == kw,
        0,
        np.where(matched["표시명"].str.startswith(kw, na=False), 1, 2)
    )
    matched["_rank"] = ranks
    matched["_len"] = matched["표시명"].str.len()
    return matched.sort_values(by=["_rank", "_len", "표시명"]).drop(columns=["_rank", "_len"]).reset_index(drop=True)

def get_targets(gender, weight, height, age, mode, general_activity):
    bmi = weight / ((height / 100.0) ** 2)
    if bmi < 18.5:
        bmi_status = "저체중"
    elif bmi < 23.0:
        bmi_status = "정상 체중"
    elif bmi < 25.0:
        bmi_status = "과체중(비만전단계)"
    else:
        bmi_status = "비만"
    bmr = 10.0 * weight + 6.25 * height - 5.0 * age + (5.0 if gender == "남성" else -161.0)
    act_factor = ACTIVITY_GENERAL[general_activity][gender] if mode == "일반인" else 1.375
    tdee = bmr * act_factor
    spec = MODE_SPECS[mode]
    target_cal = tdee * spec["cal_mult"]
    is_male = gender == "남성"

    fiber_base = 30.0 if is_male else (25.0 if age >= 50 else 20.0)
    ca_base = (700.0 if age >= 50 else 800.0) if is_male else (800.0 if age >= 50 else 700.0)
    ca_min = (600.0 if age >= 50 else 650.0) if is_male else (600.0 if age >= 50 else 550.0)
    ca_max = 2000.0 if age >= 50 else 2500.0

    fe_base = (9.0 if age >= 50 else 10.0) if is_male else (8.0 if age >= 50 else 14.0)
    fe_min = (7.0 if age >= 50 else 8.0) if is_male else (6.0 if age >= 50 else 11.0)

    vita_base = (700.0 if age >= 65 else (750.0 if age >= 50 else 800.0)) if is_male else (600.0 if age >= 50 else 650.0)
    vita_min = (450.0 if age >= 65 else (500.0 if age >= 50 else 550.0)) if is_male else (400.0 if age >= 50 else 450.0)

    vitd_base = 15.0 if age >= 65 else 10.0
    na_adeq = 1100.0 if age >= 75 else (1300.0 if age >= 65 else 1500.0)
    p_max = 3000.0 if age >= 70 else 3500.0

    mm = spec["micro_mult"]
    targets = {
        "열량": round(target_cal, 1),
        "탄수화물": round((target_cal * spec["carb_ratio"]) / 4.0, 1),
        "단백질": round((target_cal * spec["prot_ratio"]) / 4.0, 1),
        "지방": round((target_cal * spec["fat_ratio"]) / 9.0, 1),
        "나트륨": round(spec["sodium_max"], 1),
        "당류": round((target_cal * spec["sugar_ratio"]) / 4.0, 1),
        "포화지방산": round((target_cal * spec["sat_fat_ratio"]) / 9.0, 1),
        "트랜스지방산": round((target_cal * spec["trans_fat_ratio"]) / 9.0, 2),
        "콜레스테롤": round(spec["chol_max"], 1),
        "식이섬유": round(fiber_base * mm["식이섬유"], 1),
        "칼슘": round(ca_base * mm["칼슘"], 1),
        "철분": round(fe_base * mm["철분"], 1),
        "칼륨": round(3500.0 * mm["칼륨"], 1),
        "인": round(700.0 * mm["인"], 1),
        "비타민A": round(vita_base * mm["비타민A"], 1),
        "티아민": round((1.2 if is_male else 1.1) * mm["티아민"], 2),
        "리보플라빈": round((1.5 if is_male else 1.2) * mm["리보플라빈"], 2),
        "니아신": round((16.0 if is_male else 14.0) * mm["니아신"], 1),
        "비타민C": round(100.0 * mm["비타민C"], 1),
        "비타민D": round(vitd_base * mm["비타민D"], 1)
    }

    min_limits = {
        "칼슘": ca_min,
        "철분": fe_min,
        "인": 580.0,
        "비타민A": vita_min,
        "티아민": 1.0 if is_male else 0.9,
        "리보플라빈": 1.3 if is_male else 1.0,
        "니아신": 12.0 if is_male else 11.0,
        "비타민C": 75.0,
        "나트륨_충분": na_adeq
    }

    max_limits = {
        "열량": round(target_cal * 1.1, 1),
        "탄수화물": round(targets["탄수화물"] * 1.15, 1),
        "단백질": round(targets["단백질"] * 1.3, 1),
        "지방": round(targets["지방"] * 1.15, 1),
        "나트륨": targets["나트륨"],
        "당류": targets["당류"],
        "포화지방산": targets["포화지방산"],
        "트랜스지방산": targets["트랜스지방산"],
        "콜레스테롤": targets["콜레스테롤"],
        "칼슘": ca_max,
        "철분": 45.0,
        "인": p_max,
        "비타민A": 3000.0,
        "니아신": 35.0,
        "비타민C": 2000.0,
        "비타민D": 100.0
    }

    return {
        "bmi": round(bmi, 1),
        "bmi_status": bmi_status,
        "bmr": round(bmr, 0),
        "tdee": round(tdee, 0),
        "act_factor": act_factor,
        "spec": spec,
        "targets": targets,
        "min_limits": min_limits,
        "max_limits": max_limits
    }

def compute_intake_totals(meal_log):
    actual = {k: 0.0 for k in NUTRIENT_COLS}
    planned = {k: 0.0 for k in NUTRIENT_COLS}
    combined = {k: 0.0 for k in NUTRIENT_COLS}
    for item in meal_log:
        bucket = actual if item["구분"] == "실제" else planned
        for col in NUTRIENT_COLS:
            val = float(item.get(col, 0.0))
            bucket[col] += val
            combined[col] += val
    return actual, planned, combined

def evaluate_nutrients(totals, profile_res):
    targets = profile_res["targets"]
    min_limits = profile_res["min_limits"]
    max_limits = profile_res["max_limits"]
    upper_only = {"나트륨", "당류", "포화지방산", "트랜스지방산", "콜레스테롤"}

    deficient = []
    excessive = []
    all_rows = []

    for name, group, unit in NUTRIENT_META:
        cur = round(totals.get(name, 0.0), 2)
        tgt = targets[name]
        pct = round((cur / tgt * 100.0), 1) if tgt > 0 else 0.0
        min_v = min_limits.get(name, None)
        max_v = max_limits.get(name, None)
        status = "적정"

        if name in upper_only:
            if cur > tgt:
                status = "초과(상한선 돌파)"
                excessive.append({
                    "영양소": name,
                    "현재 섭취량": f"{cur:g} {unit}",
                    "권장 상한": f"{tgt:g} {unit}",
                    "초과량": f"+{round(cur - tgt, 2):g} {unit}",
                    "관리 및 주의 식품": FOOD_GUIDE.get(name, "")
                })
            elif cur >= tgt * 0.85:
                status = "주의(상한 근접)"
            else:
                status = "안정(여유)"
        else:
            if max_v is not None and cur > max_v:
                status = "초과(최대/허용량 초과)"
                excessive.append({
                    "영양소": name,
                    "현재 섭취량": f"{cur:g} {unit}",
                    "권장 상한": f"{max_v:g} {unit}",
                    "초과량": f"+{round(cur - max_v, 2):g} {unit}",
                    "관리 및 주의 식품": f"목표({tgt:g}{unit}) 및 허용 상한 초과"
                })
            elif min_v is not None and cur < min_v:
                status = "심각 부족(최소섭취량 미달)"
                deficient.append({
                    "영양소": name,
                    "부족 단계": "최소섭취량 미달",
                    "현재 섭취량": f"{cur:g} {unit}",
                    "목표 권장량": f"{tgt:g} {unit} (최소 {min_v:g})",
                    "부족량": f"-{round(tgt - cur, 2):g} {unit}",
                    "추천 식품 예시": FOOD_GUIDE.get(name, "")
                })
            elif cur < tgt * 0.85:
                status = "부족(권장량 미달)"
                deficient.append({
                    "영양소": name,
                    "부족 단계": "권장섭취량 미달",
                    "현재 섭취량": f"{cur:g} {unit}",
                    "목표 권장량": f"{tgt:g} {unit}",
                    "부족량": f"-{round(tgt - cur, 2):g} {unit}",
                    "추천 식품 예시": FOOD_GUIDE.get(name, "")
                })

        all_rows.append({
            "구분": group,
            "영양소": name,
            "현재 섭취": f"{cur:g} {unit}",
            "목표/상한": f"{tgt:g} {unit}",
            "달성률(%)": pct,
            "상태": status
        })

    return deficient, excessive, pd.DataFrame(all_rows)

def recommend_meals(food_df, totals, profile_res, mode, next_meal_type, top_n=12, logged_names=None):
    targets = profile_res["targets"]
    rem_cal = targets["열량"] - totals["열량"]
    rem_carb = targets["탄수화물"] - totals["탄수화물"]
    rem_prot = targets["단백질"] - totals["단백질"]
    rem_fat = targets["지방"] - totals["지방"]
    rem_na = targets["나트륨"] - totals["나트륨"]

    rem_summary = {
        "남은칼로리": round(rem_cal, 0),
        "남은탄수화물": round(rem_carb, 1),
        "남은단백질": round(rem_prot, 1),
        "남은지방": round(rem_fat, 1),
        "남은나트륨": round(rem_na, 0)
    }

    if food_df.empty:
        return pd.DataFrame(), False, rem_summary

    if next_meal_type == "간식":
        candidates = food_df[~food_df["표시명"].str.contains(SNACK_EXCLUDE_PATTERN, na=False)].copy()
        serving_g = candidates["기본중량"].clip(30, 180)
    else:
        meal_subset = food_df[
            (food_df["분류"] == "음식") & (~food_df["표시명"].str.contains(NON_MEAL_PATTERN, na=False))
        ]
        if meal_subset.empty:
            meal_subset = food_df[~food_df["표시명"].str.contains(NON_MEAL_PATTERN, na=False)]
        candidates = meal_subset.copy()
        serving_g = candidates["기본중량"].clip(100, 300)

    if logged_names:
        unlogged = candidates[~candidates["표시명"].isin(logged_names)]
        if len(unlogged) >= top_n:
            candidates = unlogged.copy()
            serving_g = serving_g.loc[candidates.index]

    if candidates.empty:
        return pd.DataFrame(), False, rem_summary

    ratio = serving_g / 100.0
    candidates["제공중량"] = serving_g.round(0).astype(int)
    for col in ["열량", "탄수화물", "단백질", "지방", "나트륨", "당류", "식이섬유"]:
        candidates[f"메뉴_{col}"] = (candidates[col] * ratio).round(1)

    min_cal = 30.0 if next_meal_type == "간식" else 60.0
    candidates = candidates[(candidates["메뉴_열량"] >= min_cal) & (candidates["메뉴_당류"] <= 25.0)].copy()
    if candidates.empty:
        return pd.DataFrame(), False, rem_summary

    low_budget_mode = (rem_na <= 0) or (rem_cal <= 150)
    if not low_budget_mode:
        filtered = candidates[
            (candidates["메뉴_열량"] <= rem_cal * 1.1) &
            (candidates["메뉴_나트륨"] <= rem_na)
        ].copy()
        if len(filtered) < top_n:
            relaxed = candidates[
                (candidates["메뉴_열량"] <= max(rem_cal * 1.25, 350.0)) &
                (candidates["메뉴_나트륨"] <= max(rem_na * 1.2, 400.0))
            ].copy()
            filtered = relaxed if len(relaxed) >= top_n else candidates.sort_values(by=["메뉴_나트륨", "메뉴_열량"]).head(max(top_n * 2, 30)).copy()
            if rem_na <= 0 or rem_cal <= 150:
                low_budget_mode = True
    else:
        filtered = candidates[
            (candidates["메뉴_나트륨"] <= 350.0) &
            (candidates["메뉴_열량"] <= max(300.0, rem_cal * 1.15))
        ].copy()
        if len(filtered) < top_n:
            filtered = candidates.sort_values(by=["메뉴_나트륨", "메뉴_열량"]).head(max(top_n * 2, 30)).copy()

    prot_weight = 3.5 if mode in ["다이어트", "린매스업"] else (2.8 if mode == "벌크업" else 2.2)
    carb_weight = 1.6 if mode in ["벌크업", "린매스업"] else 1.0

    p_gain = np.minimum(filtered["메뉴_단백질"], max(rem_prot, 0.0)) if rem_prot > 0 else filtered["메뉴_단백질"] * 0.2
    c_gain = np.minimum(filtered["메뉴_탄수화물"], max(rem_carb, 0.0)) if rem_carb > 0 else 0.0
    fib_gain = filtered["메뉴_식이섬유"] * 2.0
    na_pen = (filtered["메뉴_나트륨"] / max(rem_na, 300.0)) * 20.0
    sugar_pen = filtered["메뉴_당류"] * 1.5
    fat_pen = np.maximum(0.0, filtered["메뉴_지방"] - max(rem_fat, 5.0)) * 2.5
    cal_pen = np.maximum(0.0, filtered["메뉴_열량"] - max(rem_cal, 150.0)) * 0.15

    filtered["추천점수"] = p_gain * prot_weight + c_gain * carb_weight + fib_gain - na_pen - sugar_pen - fat_pen - cal_pen
    top_recs = filtered.sort_values(by="추천점수", ascending=False).drop_duplicates(subset=["표시명"]).head(top_n).reset_index(drop=True)

    reasons = []
    for _, row in top_recs.iterrows():
        cal_pct = round((row["메뉴_열량"] / rem_cal * 100.0), 0) if rem_cal > 0 else 100
        na_tag = "여유 내" if row["메뉴_나트륨"] <= max(rem_na, 0) else "저염 관리"
        cal_txt = f"남은 칼로리의 {int(cal_pct)}% 사용" if rem_cal > 0 else "저열량·저염 집중"
        reasons.append(f"단백질 +{row['메뉴_단백질']:.1f}g 보충 · 나트륨 {int(row['메뉴_나트륨'])}mg({na_tag}) · {cal_txt}")
    top_recs["추천사유"] = reasons

    return top_recs, low_budget_mode, rem_summary

def make_log_entry(food_row, status_type, meal_time, grams):
    ratio = grams / 100.0
    entry = {
        "구분": status_type,
        "끼니": meal_time,
        "식품명": food_row["표시명"],
        "분량": int(grams)
    }
    for col in NUTRIENT_COLS:
        entry[col] = round(float(food_row[col]) * ratio, 2)
    return entry

def run_dashboard():
    st.set_page_config(page_title="식단·영양 헬스케어 대시보드", layout="wide")
    inject_custom_styles()

    if "meal_log" not in st.session_state:
        st.session_state.meal_log = []

    st.title("식단·영양 헬스케어 대시보드")

    with st.container(border=True):
        render_main_header("1. 신체 프로필 설정 및 기초 대사 지표")
        p_col1, p_col2, p_col3, p_col4 = st.columns(4)
        with p_col1:
            gender = st.selectbox("성별", ["남성", "여성"], index=0)
        with p_col2:
            height = st.number_input("키 (cm)", min_value=120.0, max_value=230.0, value=175.0, step=0.5)
        with p_col3:
            age = st.number_input("나이 (세)", min_value=15, max_value=100, value=22, step=1)
        with p_col4:
            weight = st.number_input("몸무게 (kg)", min_value=30.0, max_value=200.0, value=70.0, step=0.5)

        profile_placeholder = st.container()

    auto_csv = find_default_csv_path()

    with st.sidebar:
        with st.container(border=True):
            render_side_header("목표 모드 설정")
            mode = st.selectbox("운동 / 식단 모드", ["일반인", "다이어트", "린매스업", "벌크업"], index=2)
            general_activity = "2. 저활동적"
            if mode == "일반인":
                render_dashed_line()
                general_activity = st.radio(
                    "일반인 활동 수준 (4단계)",
                    list(ACTIVITY_GENERAL.keys()),
                    index=1
                )
                sel_coef = ACTIVITY_GENERAL[general_activity][gender]
                desc_plain = ACTIVITY_GENERAL[general_activity]["desc"]
                st.markdown(
                    f"<div class='desc-box'><b>적용 계수({gender}): {sel_coef}</b><br>{desc_plain}</div>",
                    unsafe_allow_html=True
                )

            profile_res = get_targets(gender, weight, height, age, mode, general_activity)
            spec = profile_res["spec"]
            tgt = profile_res["targets"]
            st.markdown(
                f"<div class='target-box'>"
                f"일일 기준: {tgt['열량']:,.0f} kcal<br>"
                f"권장 비율: 탄 {int(spec['carb_ratio']*100)}% / 단 {int(spec['prot_ratio']*100)}% / 지 {int(spec['fat_ratio']*100)}%"
                f"</div>",
                unsafe_allow_html=True
            )

        with st.container(border=True):
            render_side_header("식단 검색 및 추가")
            uploaded_csv = None
            if auto_csv is None:
                uploaded_csv = st.file_uploader("식품영양성분 CSV 파일 선택", type=["csv"])

            food_df = get_food_dataframe(uploaded_csv)

            s_col1, s_col2 = st.columns(2)
            with s_col1:
                intake_type = st.radio("섭취 구분", ["실제", "예정"], horizontal=True)
            with s_col2:
                meal_time = st.selectbox("끼니 선택", ["아침", "점심", "저녁", "간식"], index=2)

            render_dashed_line()
            search_kw = st.text_input("음식명 검색", placeholder="예: 라면, 피자, 닭가슴살, 현미밥")
            matched_df = search_foods(search_kw, food_df)

            if matched_df.empty:
                selected_food_label = None
                default_g = 150
                if food_df.empty:
                    st.warning("CSV 파일을 코드 폴더나 다운로드 폴더에 넣어주세요.")
                else:
                    st.caption("일치하는 검색 결과가 없습니다.")
            else:
                food_options = matched_df["표시명"].tolist()
                selected_food_label = st.selectbox("대표 음식 선택", food_options)
                sel_row = matched_df[matched_df["표시명"] == selected_food_label].iloc[0]
                default_g = int(sel_row.get("기본중량", 150))

            grams = st.number_input("섭취 분량 (g)", min_value=5, max_value=2000, value=default_g, step=10)

            btn_c1, btn_c2 = st.columns(2)
            with btn_c1:
                if st.button("+ 식단에 추가", type="primary", use_container_width=True, disabled=(selected_food_label is None)):
                    row_data = matched_df[matched_df["표시명"] == selected_food_label].iloc[0]
                    st.session_state.meal_log.append(make_log_entry(row_data, intake_type, meal_time, grams))
                    st.rerun()
            with btn_c2:
                if st.button("예시 식단 넣기", use_container_width=True, disabled=food_df.empty):
                    sample_queries = [
                        ("삶은 계란", "실제", "아침", 100),
                        ("현미밥", "실제", "점심", 210),
                        ("닭가슴살", "실제", "점심", 150),
                        ("김치찌개", "예정", "저녁", 250)
                    ]
                    for q_kw, s_type, m_time, g_val in sample_queries:
                        found = search_foods(q_kw, food_df)
                        if not found.empty:
                            st.session_state.meal_log.append(make_log_entry(found.iloc[0], s_type, m_time, g_val))
                    st.rerun()

        with st.container(border=True):
            render_side_header(f"담긴 식단 목록 ({len(st.session_state.meal_log)}개)")
            if not st.session_state.meal_log:
                st.caption("아직 추가된 음식이 없습니다.")
            else:
                for idx, item in enumerate(st.session_state.meal_log):
                    with st.container(border=True):
                        i_col1, i_col2 = st.columns([3.6, 1.2])
                        with i_col1:
                            st.markdown(
                                f"**[{item['끼니']} · {item['구분']}] {item['식품명']}**<br>"
                                f"<span style='font-size:0.82rem;'>{item['분량']}g | {item['열량']:.0f}kcal | 단 {item['단백질']:.1f}g</span>",
                                unsafe_allow_html=True
                            )
                        with i_col2:
                            if st.button("삭제", key=f"del_{idx}", use_container_width=True):
                                st.session_state.meal_log.pop(idx)
                                st.rerun()

                if st.button("전체 식단 초기화", use_container_width=True):
                    st.session_state.meal_log = []
                    st.rerun()

    with profile_placeholder:
        render_dashed_line()
        info_c1, info_c2, info_c3, info_c4 = st.columns(4)
        info_c1.metric("BMI (체질량지수)", f"{profile_res['bmi']}", profile_res["bmi_status"])
        info_c2.metric("기초대사량 (BMR)", f"{profile_res['bmr']:,.0f} kcal", "생명 유지 최소 열량")
        info_c3.metric("유지 열량 (TDEE)", f"{profile_res['tdee']:,.0f} kcal", f"활동계수 {profile_res['act_factor']}")
        info_c4.metric(f"선택 모드 ({mode}) 목표", f"{tgt['열량']:,.0f} kcal", f"체중당 단백질 {tgt['단백질']/weight:.2f}g/kg")

    with st.expander("프로젝트 설명서 및 이용 안내 보기 (클릭)"):
        st.markdown(
            "- **프로필 & 모드 맞춤 계산**: 상단 박스(성별·키·나이·몸무게)와 좌측 사이드바 모드(일반인/다이어트/린매스업/벌크업)에 따라 기초대사량 및 20대 영양소 목표·상한선이 자동 산출됩니다.\n"
            "- **대표 음식 간편 검색**: `피자`, `라면`, `닭가슴살`, `김치찌개` 등 직관적인 대표 음식 단위로 통합되어 빠르게 식단을 구성할 수 있습니다.\n"
            "- **실제 + 예정 식단 점검 및 다음 끼니 추천**: 먹은 음식(`실제`)과 먹을 음식(`예정`)을 합산해 부족·초과 영양소를 분리 진단하고 맞춤형 다음 끼니를 추천합니다."
        )

    actual_tot, planned_tot, total_intake = compute_intake_totals(st.session_state.meal_log)

    with st.container(border=True):
        render_main_header("2. 오늘의 5대 영양소 섭취 요약 (실제 + 예정 합산)")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("총 칼로리", f"{total_intake['열량']:,.0f} kcal", f"실제 {actual_tot['열량']:,.0f} + 예정 {planned_tot['열량']:,.0f}")
        m2.metric("탄수화물", f"{total_intake['탄수화물']:.1f} g", f"목표 {tgt['탄수화물']:.0f}g")
        m3.metric("단백질", f"{total_intake['단백질']:.1f} g", f"목표 {tgt['단백질']:.0f}g")
        m4.metric("지방", f"{total_intake['지방']:.1f} g", f"목표 {tgt['지방']:.0f}g")
        m5.metric("나트륨", f"{total_intake['나트륨']:,.0f} mg", f"상한 {tgt['나트륨']:,.0f}mg")

    deficient_list, excessive_list, all_eval_df = evaluate_nutrients(total_intake, profile_res)

    with st.container(border=True):
        render_main_header("3. 목표 대비 과부족 게이지 & 헬스케어 리포트")
        tab1, tab2, tab3 = st.tabs([
            "5대 영양소 달성률 게이지",
            f"부족({len(deficient_list)}) · 초과({len(excessive_list)}) 영양소 상세 진단",
            "20대 영양소 전체 기준표 비교"
        ])

        with tab1:
            core_items = [
                ("칼로리", "열량", "kcal"),
                ("탄수화물", "탄수화물", "g"),
                ("단백질", "단백질", "g"),
                ("지방", "지방", "g"),
                ("나트륨 (상한 기준)", "나트륨", "mg")
            ]
            for label, key, unit in core_items:
                cur_v = total_intake[key]
                tgt_v = tgt[key]
                ratio_pct = (cur_v / tgt_v * 100.0) if tgt_v > 0 else 0.0
                with st.container(border=True):
                    g_col1, g_col2 = st.columns([3.4, 1.2])
                    with g_col1:
                        st.progress(
                            min(max(ratio_pct / 100.0, 0.0), 1.0),
                            text=f"**{label}** — {cur_v:,.1f} {unit} / {tgt_v:,.1f} {unit} ({ratio_pct:.1f}%)"
                        )
                    with g_col2:
                        diff = tgt_v - cur_v
                        if key == "나트륨":
                            badge_txt = f"여유 {int(diff):,}mg" if diff >= 0 else f"초과 +{int(-diff):,}mg"
                        else:
                            badge_txt = f"부족 {diff:.1f}{unit}" if diff > 0 else f"충족 (+{-diff:.1f}{unit})"
                        st.markdown(f"**판정:** {badge_txt}")

            prot_gap = round(tgt["단백질"] - total_intake["단백질"], 1)
            na_rem = round(tgt["나트륨"] - total_intake["나트륨"], 0)
            msg_parts = []
            if prot_gap > 0:
                msg_parts.append(f"단백질이 목표보다 **{prot_gap}g** 부족해요.")
            else:
                msg_parts.append("단백질 목표량을 충분히 달성했어요.")
            if na_rem >= 0:
                msg_parts.append(f"나트륨은 남은 한도 **{int(na_rem):,}mg** 이내로 관리가 필요합니다.")
            else:
                msg_parts.append(f"나트륨이 권장 상한을 **{int(-na_rem):,}mg** 초과했습니다! 저염 식단으로 조절하세요.")
            st.info("헬스케어 요약 점검: " + " ".join(msg_parts))

        with tab2:
            d_col1, d_col2 = st.columns(2)
            with d_col1:
                with st.container(border=True):
                    st.markdown("**[초과된 영양소 진단]**")
                    if excessive_list:
                        st.error(f"총 {len(excessive_list)}개 영양소가 권장 상한/허용치를 초과했습니다.")
                        st.dataframe(pd.DataFrame(excessive_list), use_container_width=True, hide_index=True)
                    else:
                        st.success("현재 상한선을 초과한 영양소가 없습니다.")
            with d_col2:
                with st.container(border=True):
                    st.markdown("**[부족한 영양소 진단]**")
                    if deficient_list:
                        st.warning(f"총 {len(deficient_list)}개 영양소가 권장량 또는 최소섭취량보다 부족합니다.")
                        st.dataframe(pd.DataFrame(deficient_list), use_container_width=True, hide_index=True)
                    else:
                        st.success("모든 주요 영양소가 권장 기준 이상 채워졌습니다.")

        with tab3:
            st.dataframe(all_eval_df, use_container_width=True, hide_index=True)

    with st.container(border=True):
        render_main_header("4. 부족 영양소 맞춤 '다음 끼니' 추천")
        with st.container(border=True):
            rec_head1, rec_head2, rec_head3 = st.columns([2.4, 1, 1])
            with rec_head2:
                next_target_meal = st.selectbox("추천 담기 대상 끼니", ["저녁", "간식", "점심", "아침"], index=0)
            with rec_head3:
                rec_count = st.selectbox("추천 음식 표시 개수", [6, 9, 12, 18, 24], index=2)
            with rec_head1:
                already_logged = {item["식품명"] for item in st.session_state.meal_log}
                recs_df, is_low_budget, rem_dict = recommend_meals(
                    food_df, total_intake, profile_res, mode, next_target_meal, top_n=rec_count, logged_names=already_logged
                )
                prot_badge = f"+{rem_dict['남은단백질']:.1f}g 필요" if rem_dict["남은단백질"] > 0 else "목표 달성"
                st.markdown(
                    f"**현재 남은 여력 요약 ({next_target_meal} 기준)**<br>"
                    f"칼로리 여유: 약 **{rem_dict['남은칼로리']:,.0f} kcal** &nbsp;|&nbsp; "
                    f"나트륨 여유: **{rem_dict['남은나트륨']:,.0f} mg** &nbsp;|&nbsp; "
                    f"단백질 보충: **{prot_badge}**",
                    unsafe_allow_html=True
                )
                if is_low_budget:
                    st.caption("남은 열량 여력이 적거나 나트륨 상한에 도달하여 저염·저열량 중심 메뉴를 우선 안내합니다.")

        if recs_df.empty:
            st.caption("조건에 맞는 추천 후보가 없습니다.")
        else:
            cols_per_row = 3
            for row_start in range(0, len(recs_df), cols_per_row):
                rec_cols = st.columns(cols_per_row)
                chunk = recs_df.iloc[row_start:row_start + cols_per_row]
                for col_idx, (rec_idx, r_row) in enumerate(chunk.iterrows()):
                    with rec_cols[col_idx]:
                        with st.container(border=True):
                            st.markdown(f"**추천 {rec_idx+1}. {r_row['표시명']} ({r_row['제공중량']}g)**")
                            render_dashed_line()
                            st.write(
                                f"열량 {r_row['메뉴_열량']:.0f}kcal | "
                                f"탄 {r_row['메뉴_탄수화물']:.1f}g | "
                                f"단 {r_row['메뉴_단백질']:.1f}g | "
                                f"지 {r_row['메뉴_지방']:.1f}g | "
                                f"나트륨 {r_row['메뉴_나트륨']:.0f}mg"
                            )
                            st.caption(r_row["추천사유"])
                            if st.button(f"+ {next_target_meal}에 담기", key=f"rec_add_{rec_idx}", use_container_width=True):
                                orig_row = food_df[food_df["표시명"] == r_row["표시명"]].iloc[0]
                                st.session_state.meal_log.append(
                                    make_log_entry(orig_row, "예정", next_target_meal, r_row["제공중량"])
                                )
                                st.rerun()

def is_streamlit_context():
    if os.environ.get("STREAMLIT_AUTO_RUN") == "1":
        return True
    try:
        if hasattr(st, "runtime") and st.runtime.exists():
            return True
    except Exception:
        pass
    for mod_name in (
        "streamlit.runtime.scriptrunner_utils.script_run_context",
        "streamlit.runtime.scriptrunner",
    ):
        try:
            mod = __import__(mod_name, fromlist=["get_script_run_ctx"])
            if mod.get_script_run_ctx() is not None:
                return True
        except Exception:
            pass
    return False

def is_port_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0

def find_available_port(start_port=8501):
    for p in range(start_port, start_port + 50):
        if not is_port_open(p):
            return p
    return start_port

if is_streamlit_context():
    run_dashboard()
elif __name__ == "__main__":
    port = find_available_port(8501)
    env = os.environ.copy()
    env["STREAMLIT_AUTO_RUN"] = "1"
    subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run", os.path.abspath(__file__),
            "--server.port", str(port),
            "--server.headless", "true",
            "--browser.gatherUsageStats", "false"
        ],
        env=env,
        stdin=subprocess.DEVNULL
    )
    for _ in range(40):
        if is_port_open(port):
            break
        time.sleep(0.5)
    url = f"http://localhost:{port}"
    print(f"스트림릿 실행 완료: {url}")
    webbrowser.open(url)