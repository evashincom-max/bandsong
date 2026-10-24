
import streamlit as st
import pandas as pd
from supabase import create_client

# -----------------------------
# 페이지 설정
# -----------------------------
st.set_page_config(
    page_title="밴드 곡 추천 서비스",
    page_icon="🎸",
    layout="wide"
)

# -----------------------------
# Supabase 연결
# -----------------------------
@st.cache_resource
def init_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

supabase = init_supabase()

st.title("🎸 밴드 곡 추천 서비스")
st.markdown("---")

# -----------------------------
# 사용자
# -----------------------------
user_id = st.sidebar.text_input(
    "👤 사용자 이름",
    "guest"
).strip()

if not user_id:
    user_id = "guest"

# -----------------------------
# 데이터베이스 불러오기
# -----------------------------
def load_data():
    try:
        all_data = []
        start = 0
        page_size = 1000

        while True:
            response = (
                supabase.table("songs")
                .select("*")
                .order("id")
                .range(start, start + page_size - 1)
                .execute()
            )

            batch = response.data or []
            all_data.extend(batch)

            if len(batch) < page_size:
                break

            start += page_size

        return pd.DataFrame(all_data)

    except Exception as e:
        st.error(f"데이터 불러오기 오류: {e}")
        return pd.DataFrame()

df = load_data()

# -----------------------------
# 데이터 확인
# -----------------------------
st.sidebar.write(f"📊 등록된 곡: {len(df)}곡")

# -----------------------------
# 난이도 계산
# -----------------------------
difficulty_map = {
    "쉬움": 1,
    "중간": 2,
    "어려움": 3,
    "없음": 0
}

positions = [
    "vocal",
    "guitar",
    "drum",
    "bass",
    "keyboard"
]

def calc_total(row):
    vals = [
        difficulty_map.get(row[p], 0)
        for p in positions
    ]

    avg = sum(vals) / len(vals)

    if avg < 1.7:
        return "쉬움"
    elif avg < 2.3:
        return "중간"
    else:
        return "어려움"

if not df.empty:
    required_columns = [
        "title", "artist", "user_id"
    ] + positions

    for col in required_columns:
        if col not in df.columns:
            df[col] = None

    df["전체난이도"] = df.apply(
        calc_total,
        axis=1
    )

# -----------------------------
# 필터
# -----------------------------
st.sidebar.header("🔍 필터")

position = st.sidebar.selectbox(
    "포지션 선택",
    ["전체난이도"] + positions
)

difficulty = st.sidebar.selectbox(
    "난이도 선택",
    ["전체", "쉬움", "중간", "어려움"]
)

filtered_df = df.copy()

if not filtered_df.empty and difficulty != "전체":
    filtered_df = filtered_df[
        filtered_df[position] == difficulty
    ]

# -----------------------------
# 추천 곡 출력
# -----------------------------
st.subheader("🎶 추천 곡")

if filtered_df.empty:
    st.warning("조건에 맞는 곡이 없습니다.")

    if df.empty:
        st.info(
            "Supabase에서 조회된 곡이 없습니다. "
            "RLS 정책과 프로젝트 연결 정보를 확인해주세요."
        )

else:
    st.write(f"총 {len(filtered_df)}곡")

    for _, row in filtered_df.iterrows():

        with st.container(border=True):

            st.subheader(
                f"{row['title']} - {row['artist']}"
            )

            if (
                pd.notna(row["user_id"])
                and row["user_id"] != "global"
            ):
                st.caption(
                    f"👤 {row['user_id']}의 곡"
                )

            st.write(
                f"전체 난이도: {row['전체난이도']}"
            )

            st.write(
                f"🎤 보컬: {row['vocal']} | "
                f"🎸 기타: {row['guitar']}"
            )

            st.write(
                f"🥁 드럼: {row['drum']} | "
                f"🎵 베이스: {row['bass']} | "
                f"🎹 건반: {row['keyboard']}"
            )

# -----------------------------
# 세트리스트 자동 생성
# -----------------------------
st.subheader("🎸 세트리스트 자동 생성")

if st.button("세트리스트 만들기"):

    if df.empty:
        st.warning("등록된 곡이 없습니다.")

    else:
        easy = df[
            df["전체난이도"] == "쉬움"
        ]

        mid = df[
            df["전체난이도"] == "중간"
        ]

        hard = df[
            df["전체난이도"] == "어려움"
        ]

        setlist = []

        if not easy.empty:
            setlist.extend(
                easy.sample(1).to_dict("records")
            )

        if not mid.empty:
            count = min(2, len(mid))

            setlist.extend(
                mid.sample(count).to_dict("records")
            )

        if not hard.empty:
            setlist.extend(
                hard.sample(1).to_dict("records")
            )

        if setlist:
            st.success("세트리스트 생성 완료!")

            for i, song in enumerate(setlist):
                st.write(
                    f"{i+1}. "
                    f"{song['title']} - "
                    f"{song['artist']}"
                )
        else:
            st.warning("선택할 곡이 없습니다.")

# -----------------------------
# 곡 추가 Dialog
# -----------------------------
@st.dialog("➕ 내 곡 추가")
def add_song_dialog():

    with st.form("add_song_form"):

        title = st.text_input("곡 제목")
        artist = st.text_input("아티스트")

        st.markdown("### 🎸 포지션별 난이도")

        options = [
            "쉬움", "중간", "어려움", "없음"
        ]

        vocal = st.selectbox(
            "보컬 난이도", options
        )

        guitar = st.selectbox(
            "기타 난이도", options
        )

        drum = st.selectbox(
            "드럼 난이도", options
        )

        bass = st.selectbox(
            "베이스 난이도", options
        )

        keyboard = st.selectbox(
            "건반 난이도", options
        )

        submitted = st.form_submit_button(
            "➕ 곡 추가"
        )

    if submitted:

        if not title.strip() or not artist.strip():
            st.warning(
                "곡 제목과 아티스트를 입력해주세요."
            )
            return

        song_data = {
            "title": title.strip(),
            "artist": artist.strip(),
            "vocal": vocal,
            "guitar": guitar,
            "drum": drum,
            "bass": bass,
            "keyboard": keyboard,
            "user_id": user_id
        }

        try:
            supabase.table("songs").insert(
                song_data
            ).execute()

            st.rerun()

        except Exception as e:
            st.error(
                f"곡 추가 중 오류 발생: {e}"
            )

# -----------------------------
# 곡 추가 버튼
# -----------------------------
if st.sidebar.button("➕ 곡 추가"):
    add_song_dialog()
