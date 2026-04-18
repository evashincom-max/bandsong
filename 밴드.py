import streamlit as st
import pandas as pd
import sqlite3

import streamlit as st
import pandas as pd
import sqlite3

st.set_page_config(
    page_title="밴드 곡 추천 서비스",
    page_icon="🎸",
    layout="wide"
)



st.title("🎸 밴드 곡 추천 서비스")

st.markdown("---")

# -----------------------------
# 👤 사용자
# -----------------------------
user_id = st.sidebar.text_input("👤 사용자 이름", "guest")
if not user_id:
    user_id = "guest"

# -----------------------------
# DB 불러오기
# -----------------------------
def load_data(user_id):
    conn = sqlite3.connect("songs.db")
    query = """
    SELECT * FROM songs
    WHERE user_id = 'global' OR user_id = ?
    """
    df = pd.read_sql_query(query, conn, params=(user_id,))
    conn.close()
    return df

df = load_data(user_id)

# -----------------------------
# 난이도 계산
# -----------------------------
difficulty_map = {"쉬움": 1, "중간": 2, "어려움": 3, "없음": 0}

def calc_total(row):
    vals = [difficulty_map[row[p]] for p in ["vocal","guitar","drum","bass","keyboard"]]
    avg = sum(vals)/len(vals)

    if avg < 1.7:
        return "쉬움"
    elif avg < 2.3:
        return "중간"
    else:
        return "어려움"

df["전체난이도"] = df.apply(calc_total, axis=1)

# -----------------------------
# 🔍 필터
# -----------------------------
st.sidebar.header("🔍 필터")

position = st.sidebar.selectbox(
    "포지션 선택",
    ["전체난이도","vocal","guitar","drum","bass","keyboard"]
)

difficulty = st.sidebar.selectbox(
    "난이도 선택",
    ["전체","쉬움","중간","어려움"]
)

filtered_df = df.copy()

if difficulty != "전체":
    if position == "전체난이도":
        filtered_df = filtered_df[filtered_df["전체난이도"] == difficulty]
    else:
        filtered_df = filtered_df[filtered_df[position] == difficulty]

# -----------------------------
# 🎶 출력
# -----------------------------
st.subheader("🎶 추천 곡")

if len(filtered_df) == 0:
    st.warning("조건에 맞는 곡이 없음 😢")
else:
    for _, row in filtered_df.iterrows():
        st.write(f"**{row['title']} - {row['artist']}**")

        if row["user_id"] != "global":
            st.caption(f"👤 {row['user_id']}의 곡")

        st.write(f"전체 난이도: {row['전체난이도']}")
        st.write(
            f"보컬:{row['vocal']} / 기타:{row['guitar']} / 드럼:{row['drum']} / 베이스:{row['bass']} / 건반:{row['keyboard']}"
        )

        # 🎥 포지션별 영상 (에러 방지 버전)
        video_cols = {
            "youtube_vocal": "🎤 보컬",
            "youtube_guitar": "🎸 기타",
            "youtube_drum": "🥁 드럼",
            "youtube_bass": "🎵 베이스",
            "youtube_keyboard": "🎹 건반"
        }

        for col, label in video_cols.items():
            if col in row and pd.notna(row[col]) and row[col] != "":
                st.write(label)
                st.video(row[col])

        st.markdown("---")

# -----------------------------
# 🎸 세트리스트 자동 생성
# -----------------------------
st.subheader("🎸 세트리스트 자동 생성")

if st.button("세트리스트 만들기"):
    easy = df[df["전체난이도"]=="쉬움"]
    mid = df[df["전체난이도"]=="중간"]
    hard = df[df["전체난이도"]=="어려움"]

    setlist = []

    if len(easy) > 0:
        setlist.append(easy.sample(1).iloc[0])
    if len(mid) > 1:
        setlist += list(mid.sample(2).itertuples())
    if len(hard) > 0:
        setlist.append(hard.sample(1).iloc[0])

    for i, song in enumerate(setlist):
        st.write(f"{i+1}. {song.title} - {song.artist}")

# -----------------------------
# 🎯 Dialog (곡 추가)
# -----------------------------
@st.dialog("➕ 내 곡 추가")
def add_song_dialog():

    title = st.text_input("곡 제목")
    artist = st.text_input("아티스트")

    st.markdown("### 🎥 포지션별 유튜브 링크")

    youtube_vocal = st.text_input("보컬 영상")
    youtube_guitar = st.text_input("기타 영상")
    youtube_drum = st.text_input("드럼 영상")
    youtube_bass = st.text_input("베이스 영상")
    youtube_keyboard = st.text_input("건반 영상")

    vocal = st.selectbox("보컬 난이도", ["쉬움","중간","어려움"])
    guitar = st.selectbox("기타 난이도", ["쉬움","중간","어려움"])
    drum = st.selectbox("드럼 난이도", ["쉬움","중간","어려움"])
    bass = st.selectbox("베이스 난이도", ["쉬움","중간","어려움"])
    keyboard = st.selectbox("건반 난이도", ["쉬움","중간","어려움","없음"])

    if st.button("추가", key="add_song_btn"):
        conn = sqlite3.connect("songs.db")
        cur = conn.cursor()

        try:
            cur.execute("""
                INSERT INTO songs (
                    title, artist,
                    vocal, guitar, drum, bass, keyboard,
                    user_id,
                    youtube_vocal, youtube_guitar, youtube_drum,
                    youtube_bass, youtube_keyboard
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                title, artist,
                vocal, guitar, drum, bass, keyboard,
                user_id,
                youtube_vocal, youtube_guitar, youtube_drum,
                youtube_bass, youtube_keyboard
            ))

            conn.commit()
            conn.close()

            st.success("추가 완료!")
            st.rerun()

        except Exception as e:
            st.error(f"에러 발생: {e}")

# -----------------------------
# 버튼
# -----------------------------
if st.sidebar.button("➕ 곡 추가"):
    add_song_dialog()