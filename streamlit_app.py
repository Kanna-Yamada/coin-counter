import streamlit as st
from PIL import Image
from ultralytics import YOLO

st.set_page_config(page_title="小銭の自動計算", page_icon="🪙")

VALUES = {'1yen': 1, '5yen': 5, '10yen': 10, '50yen': 50, '100yen': 100, '500yen': 500}


@st.cache_resource  # モデルは最初の1回だけ読み込む（毎回読むと遅いので）
def load_model():
    return YOLO('best.pt')


model = load_model()

# ===== ここからデザイン（CSS）=====
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@400;700;800&display=swap');

/* 文字を丸いフォントに */
h1, h2, h3, p, label, button,
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
    font-family: 'M PLUS Rounded 1c', sans-serif !important;
}

/* 画面全体の背景 */
.stApp {
    background-color: #FFF6F9;
}
p, label {
    color: #5A4A52;
}

/* ボタン */
.stButton > button {
    background-color: #FF8FB1 !important;
    color: white !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 700;
}
.stButton > button:hover {
    background-color: #FF6F9C !important;
}

/* タブの下線 */
[data-baseweb="tab-highlight"] {
    background-color: #FF8FB1 !important;
}

/* 写真を入れる欄 */
[data-testid="stFileUploaderDropzone"] {
    background-color: #FFE3EC;
    border-radius: 20px;
}

/* タイトル */
h1 {
    text-align: center;
    color: #FF6F9C !important;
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

/* 判定結果の写真を角丸に */
[data-testid="stImage"] img {
    border-radius: 20px;
}
</style>
""", unsafe_allow_html=True)
# ===== デザインここまで =====

st.title('🪙 小銭の自動計算 🐷')
st.markdown('<p style="text-align:center">小銭を並べた写真を入れると、<br>種類ごとの枚数と合計金額を表示するよ ✨</p>', unsafe_allow_html=True)

CONF = 0.5  # 判定のきびしさ（固定）。0.1〜0.9で、大きいほど自信のあるものだけ数える

# 「もう一度判定する」用の番号。番号が変わると、写真の欄が空っぽにリセットされる
if 'round' not in st.session_state:
    st.session_state['round'] = 0


def reset():
    st.session_state['round'] += 1

tab1, tab2 = st.tabs(['📁 写真を選ぶ', '📷 カメラで撮る'])
with tab1:
    uploaded = st.file_uploader('小銭の写真', type=['jpg', 'jpeg', 'png'],
                                key=f"up_{st.session_state['round']}")
with tab2:
    camera = st.camera_input('小銭を撮影', key=f"cam_{st.session_state['round']}")

file = uploaded or camera

if file:
    img = Image.open(file).convert('RGB')
    r = model.predict(img, conf=CONF)[0]

    counts = {k: 0 for k in VALUES}
    for c in r.boxes.cls.tolist():
        counts[model.names[int(c)]] += 1
    total = sum(VALUES[k] * n for k, n in counts.items())

    st.image(r.plot()[:, :, ::-1], caption='判定結果', use_container_width=True)
    st.metric('💰 合計金額', f'{total:,}円')

    found = {k.replace('yen', '円'): n for k, n in counts.items() if n > 0}
    if found:
        cols = st.columns(len(found))
        for col, (name, n) in zip(cols, found.items()):
            col.metric(name, f'{n}枚')
    else:
        st.warning('硬貨が見つからなかったよ…🥲')

    st.button('🔄 もう一度判定する', on_click=reset, type='primary', use_container_width=True)
