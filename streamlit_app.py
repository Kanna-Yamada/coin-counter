import streamlit as st
from PIL import Image
from ultralytics import YOLO

st.set_page_config(page_title="小銭の自動計算", page_icon="🪙")

VALUES = {'1yen': 1, '5yen': 5, '10yen': 10, '50yen': 50, '100yen': 100, '500yen': 500}
CONF = 0.5  # 判定のきびしさ（固定）。0.1〜0.9で、大きいほど自信のあるものだけ数える


@st.cache_resource  # モデルは最初の1回だけ読み込む（毎回読むと遅いので）
def load_model():
    return YOLO('best.pt')


model = load_model()

# ===== ここからデザイン（CSS）=====
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@400;700;800&display=swap');

/* 画面全体の背景 */
.stApp {
    background-color: #FFF6F9;
}
p, label {
    color: #5A4A52;
}

/* 文字を丸いフォントに */
h1, h2, h3, p, label, button, .app-title,
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
    font-family: 'M PLUS Rounded 1c', sans-serif !important;
}

/* タイトル：画面の横幅に合わせて文字サイズが変わる＆改行しない */
.app-title {
    text-align: center;
    color: #FF6F9C;
    font-weight: 800;
    font-size: clamp(20px, 7.5vw, 44px);
    white-space: nowrap;
    margin: 0.5rem 0 0.2rem;
}
.app-sub {
    text-align: center;
    margin-bottom: 1.2rem;
}

/* 使い方カード */
.howto {
    background: white;
    border-radius: 20px;
    padding: 14px 20px;
    margin-bottom: 1.2rem;
    line-height: 1.9;
}

/* ボタン共通：横幅いっぱい・丸 */
.stButton > button, [data-testid="stButton"] button {
    width: 100%;
    border-radius: 999px !important;
    padding: 0.7rem 1rem !important;
    font-weight: 700;
}
/* メインのボタン（ピンク） */
button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background-color: #FF8FB1 !important;
    color: white !important;
    border: none !important;
}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background-color: #FF6F9C !important;
}
/* サブのボタン（白＋ピンクの枠） */
button[kind="secondary"], [data-testid="stBaseButton-secondary"] {
    background-color: white !important;
    color: #FF6F9C !important;
    border: 2px solid #FF8FB1 !important;
}

/* 写真を入れる欄 */
[data-testid="stFileUploaderDropzone"] {
    background-color: #FFE3EC;
    border-radius: 20px;
}

/* 金額・枚数のカード */
[data-testid="stMetric"] {
    background: white;
    border: 3px solid #FFD1DF;
    border-radius: 24px;
    padding: 12px 16px;
    box-shadow: 0 4px 0 #FFD1DF;
    text-align: center;
}
[data-testid="stMetricValue"] {
    color: #FF6F9C;
}

/* 枚数のカード：スマホは2列、PCは3列 */
.coin-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
    margin: 0.8rem 0 1.2rem;
}
@media (min-width: 640px) {
    .coin-grid { grid-template-columns: repeat(3, 1fr); }
}
.coin-card {
    background: white;
    border: 3px solid #FFD1DF;
    border-radius: 20px;
    box-shadow: 0 4px 0 #FFD1DF;
    padding: 10px;
    text-align: center;
    font-family: 'M PLUS Rounded 1c', sans-serif;
}
.coin-name { font-size: 14px; color: #5A4A52; }
.coin-num  { font-size: 26px; font-weight: 800; color: #FF6F9C; }

/* 判定結果の写真を角丸に */
[data-testid="stImage"] img {
    border-radius: 20px;
}
</style>
""", unsafe_allow_html=True)
# ===== デザインここまで =====


# ===== 画面の切り替え =====
# mode: 'top'（最初の画面）/ 'upload'（写真を選ぶ）/ 'camera'（カメラで撮る）
if 'mode' not in st.session_state:
    st.session_state['mode'] = 'top'
# round: 写真の欄をリセットするための番号
if 'round' not in st.session_state:
    st.session_state['round'] = 0


def go(mode):
    st.session_state['mode'] = mode


def reset():
    st.session_state['mode'] = 'top'
    st.session_state['round'] += 1


# ----- タイトル（どの画面でも表示）-----
st.markdown('<div class="app-title">🪙 小銭の自動計算 🐷</div>', unsafe_allow_html=True)


# ----- ① 最初の画面 -----
if st.session_state['mode'] == 'top':
    st.markdown('<p class="app-sub">小銭の写真から、合計金額を出すよ ✨</p>', unsafe_allow_html=True)
    st.markdown("""
<div class="howto">
<b>使い方</b><br>
1. 下のボタンを選ぶ<br>
2. 小銭の写真を入れる<br>
3. 合計金額が出る 💰
</div>
""", unsafe_allow_html=True)
    st.button('📁 写真を選ぶ', on_click=go, args=('upload',), type='primary')
    st.button('📷 カメラで撮る', on_click=go, args=('camera',), type='secondary')


# ----- ② 写真を選ぶ / カメラで撮る -----
else:
    st.button('← もどる', on_click=reset, type='secondary')

    key = st.session_state['round']
    if st.session_state['mode'] == 'upload':
        file = st.file_uploader('写真を選んでね', type=['jpg', 'jpeg', 'png'], key=f'up_{key}')
    else:
        file = st.camera_input('小銭を撮影してね', key=f'cam_{key}')

    if not file:
        st.caption('💡 硬貨が重ならないように並べると、よく数えられるよ')

    # ----- ③ 結果 -----
    else:
        img = Image.open(file).convert('RGB')
        r = model.predict(img, conf=CONF)[0]

        counts = {k: 0 for k in VALUES}
        for c in r.boxes.cls.tolist():
            counts[model.names[int(c)]] += 1
        total = sum(VALUES[k] * n for k, n in counts.items())

        st.image(r.plot()[:, :, ::-1], caption='判定結果')
        st.metric('💰 合計金額', f'{total:,}円')

        found = {k.replace('yen', '円'): n for k, n in counts.items() if n > 0}
        if found:
            cards = ''.join(
                f'<div class="coin-card"><div class="coin-name">{name}</div>'
                f'<div class="coin-num">{n}枚</div></div>'
                for name, n in found.items()
            )
            st.markdown(f'<div class="coin-grid">{cards}</div>', unsafe_allow_html=True)
        else:
            st.warning('硬貨が見つからなかったよ…🥲')

        st.button('🔄 もう一度判定する', on_click=reset, type='primary')
