import base64
import io
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from ultralytics import YOLO

import numpy as np
from PIL import Image

def fix_color(img):
    img = img.convert('RGB')
    a = np.asarray(img).astype(np.float32)
    mean = a.reshape(-1, 3).mean(axis=0)
    cast = mean.max() / mean.min()
    if 1.2 <= cast <= 1.6:
        a *= mean.mean() / mean
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return img

st.set_page_config(page_title="小銭の自動計算", page_icon="🪙")

VALUES = {'1yen': 1, '5yen': 5, '10yen': 10, '50yen': 50, '100yen': 100, '500yen': 500}
CONF = 0.5  # 判定のきびしさ（固定）。0.1〜0.9で、大きいほど自信のあるものだけ数える


@st.cache_resource  # モデルは最初の1回だけ読み込む（毎回読むと遅いので）
def load_model():
    return YOLO('best.pt')


model = load_model()

# 「写真を選ぶ」「カメラで撮る」の2つのボタン（coin_picker フォルダの index.html で作ってる）
coin_picker = components.declare_component(
    'coin_picker', path=str(Path(__file__).parent / 'coin_picker'))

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
.app-label {
    text-align: center;
    font-size: 12px;
    letter-spacing: 0.35em;
    color: #FF8FB1;
    font-weight: 700;
    margin-top: 0.5rem;
}
.app-title {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.35em;
    color: #FF6F9C;
    font-weight: 800;
    font-size: clamp(20px, 7.5vw, 40px);
    white-space: nowrap;
    margin: 0.1rem 0 0.2rem;
}
.app-title svg {
    width: 1.1em;
    height: 1.1em;
    flex-shrink: 0;
}
.app-sub {
    text-align: center;
    margin-bottom: 1.2rem;
}

/* 使い方カード */
.howto {
    background: white;
    border-radius: 20px;
    padding: 16px 20px;
    margin-bottom: 1.2rem;
}
.howto-title {
    font-size: 12px;
    letter-spacing: 0.2em;
    color: #FF8FB1;
    font-weight: 700;
    margin-bottom: 8px;
}
.step {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 6px 0;
    color: #5A4A52;
}
.step-num {
    width: 26px;
    height: 26px;
    border-radius: 50%;
    background: #FF8FB1;
    color: white;
    font-size: 13px;
    font-weight: 800;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

/* ボタンを横に並べたとき、スマホでも縦に崩れないようにする */
[data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
    gap: 10px !important;
}
[data-testid="stColumn"], [data-testid="column"] {
    min-width: 0 !important;
    flex: 1 1 0 !important;
    width: auto !important;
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

/* 合計金額の数字：内側の要素にもフォントを効かせる */
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] * {
    font-family: 'M PLUS Rounded 1c', sans-serif !important;
    font-weight: 800 !important;
    color: #FF6F9C !important;
}
[data-testid="stMetricLabel"] * {
    font-family: 'M PLUS Rounded 1c', sans-serif !important;
}

""", unsafe_allow_html=True)
# ===== デザインここまで =====


# ===== 画面の切り替え =====
# photo: 選ばれた写真（まだなら None）
if 'photo' not in st.session_state:
    st.session_state['photo'] = None
# round: ボタンをリセットするための番号
if 'round' not in st.session_state:
    st.session_state['round'] = 0


def reset():
    st.session_state['photo'] = None
    st.session_state['round'] += 1


# ----- タイトル（どの画面でも表示）-----
LOGO = '''<svg viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
<circle cx="19" cy="28" r="14" fill="#FFE3EC" stroke="#FF6F9C" stroke-width="3"/>
<circle cx="30" cy="19" r="14" fill="#FFFFFF" stroke="#FF6F9C" stroke-width="3"/>
<text x="30" y="25" text-anchor="middle" font-size="17" font-weight="800" fill="#FF6F9C">¥</text>
</svg>'''
st.markdown('<div class="app-label">COIN COUNTER</div>', unsafe_allow_html=True)
st.markdown(f'<div class="app-title">{LOGO}<span>小銭の自動計算</span></div>', unsafe_allow_html=True)


# ----- ① 最初の画面 -----
if st.session_state['photo'] is None:
    st.markdown('<p class="app-sub">小銭の写真から、合計金額を出すよ</p>', unsafe_allow_html=True)
    st.markdown("""
<div class="howto">
<div class="howto-title">HOW TO USE</div>
<div class="step"><div class="step-num">1</div>下のボタンを選ぶ</div>
<div class="step"><div class="step-num">2</div>小銭の写真を選ぶ・撮る</div>
<div class="step"><div class="step-num">3</div>合計金額が出る</div>
</div>
""", unsafe_allow_html=True)

    data = coin_picker(key=f"pick_{st.session_state['round']}", default=None)
    st.caption('硬貨が重ならないように並べると、よく数えられるよ')

    if data:  # 写真が届いたら、結果の画面へ
        st.session_state['photo'] = data
        st.rerun()


# ----- ② 結果 -----
else:
    raw = base64.b64decode(st.session_state['photo'].split(',', 1)[1])
    img = Image.open(io.BytesIO(raw)).convert('RGB')
    r = model.predict(fix_color(img), conf=0.7, imgsz=960)[0]

    counts = {k: 0 for k in VALUES}
    for c in r.boxes.cls.tolist():
        counts[model.names[int(c)]] += 1
    total = sum(VALUES[k] * n for k, n in counts.items())

    st.image(r.plot()[:, :, ::-1], caption='判定結果')
    st.metric('合計金額', f'{total:,}円')

    found = {k.replace('yen', '円'): n for k, n in counts.items() if n > 0}
    if found:
        cards = ''.join(
            f'<div class="coin-card"><div class="coin-name">{name}</div>'
            f'<div class="coin-num">{n}枚</div></div>'
            for name, n in found.items()
        )
        st.markdown(f'<div class="coin-grid">{cards}</div>', unsafe_allow_html=True)
    else:
        st.warning('硬貨が見つからなかったよ')

    st.button('もう一度判定する', icon=':material/refresh:', on_click=reset, type='primary')
