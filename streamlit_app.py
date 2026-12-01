import streamlit as st
from PIL import Image
from ultralytics import YOLO

st.set_page_config(page_title="小銭の自動計算", page_icon="🪙")

VALUES = {'1yen': 1, '5yen': 5, '10yen': 10, '50yen': 50, '100yen': 100, '500yen': 500}


@st.cache_resource  # モデルは最初の1回だけ読み込む（毎回読むと遅いので）
def load_model():
    return YOLO('best.pt')


model = load_model()

st.title('🪙 小銭の自動計算')
st.write('小銭を並べた写真を入れると、種類ごとの枚数と合計金額を表示します。')

conf = st.slider('判定のきびしさ', 0.1, 0.9, 0.5)

tab1, tab2 = st.tabs(['📁 写真を選ぶ', '📷 カメラで撮る'])
with tab1:
    uploaded = st.file_uploader('小銭の写真', type=['jpg', 'jpeg', 'png'])
with tab2:
    camera = st.camera_input('小銭を撮影')

file = uploaded or camera

if file:
    img = Image.open(file).convert('RGB')
    r = model.predict(img, conf=conf)[0]

    counts = {k: 0 for k in VALUES}
    for c in r.boxes.cls.tolist():
        counts[model.names[int(c)]] += 1
    total = sum(VALUES[k] * n for k, n in counts.items())

    st.image(r.plot()[:, :, ::-1], caption='判定結果', use_container_width=True)
    st.metric('合計金額', f'{total:,}円')

    found = {k.replace('yen', '円'): n for k, n in counts.items() if n > 0}
    if found:
        cols = st.columns(len(found))
        for col, (name, n) in zip(cols, found.items()):
            col.metric(name, f'{n}枚')
    else:
        st.warning('硬貨が見つかりませんでした')
