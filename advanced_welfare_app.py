import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
import plotly.express as px
from math import radians, cos, sin, asin, sqrt

# --- 설정 및 스타일 ---
st.set_page_config(page_title="서울시 복지 접근성 위험도 대시보드", layout="wide")

st.markdown("""
    <style>
    .stButton > button {
        height: 100px; border-radius: 15px; font-size: 18px; font-weight: bold;
        background-color: #ffffff; border: 2px solid #f0f2f6; transition: all 0.3s;
    }
    .stButton > button:hover { border-color: #1f4e79; background-color: #f8f9fa; transform: translateY(-3px); }
    </style>
""", unsafe_allow_html=True)

# --- 거리 계산 함수 ---
def haversine(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon, dlat = lon2 - lon1, lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    return 2 * asin(sqrt(a)) * 6371

# --- 데이터 로드 ---
if 'menu_select' not in st.session_state:
    st.session_state.menu_select = "Home"

@st.cache_data
def get_base_data():
    data = {
        '구': ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구', '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구', '관악구', '서초구', '강남구', '송파구', '강동구'],
        '인구수': [25000, 20000, 22000, 28000, 35000, 32000, 41000, 42000, 39000, 33000, 52000, 48000, 31000, 36000, 43000, 58000, 39000, 25000, 36000, 38000, 49000, 37000, 51000, 65000, 44000],
        '시설수': [62, 40, 55, 96, 59, 68, 71, 94, 64, 63, 137, 88, 65, 102, 100, 132, 101, 42, 100, 82, 70, 80, 109, 110, 68],
        'lat': [37.5730, 37.5641, 37.5384, 37.5633, 37.5485, 37.5744, 37.6065, 37.5891, 37.6396, 37.6688, 37.6542, 37.6027, 37.5791, 37.5661, 37.5169, 37.5509, 37.4954, 37.4568, 37.5262, 37.5047, 37.4781, 37.4835, 37.5172, 37.5145, 37.5301],
        'lon': [126.9794, 126.9979, 126.9654, 127.0371, 127.0859, 127.0400, 127.0927, 127.0182, 127.0250, 127.0471, 127.0564, 126.9291, 126.9368, 126.9016, 126.8664, 126.8494, 126.8586, 126.8954, 126.8959, 126.9411, 126.9515, 127.0326, 127.0473, 127.1062, 127.1237]
    }
    return pd.DataFrame(data)

df = get_base_data()

# --- 메인 홈 ---
if st.session_state.menu_select == "Home":
    st.title("🛡️ 복지 시설 접근성 통합 분석 시스템")
    st.write("원하시는 분석 단계를 클릭하세요.")
    cols = st.columns(4)
    if cols[0].button("📥\n데이터 전처리", use_container_width=True): st.session_state.menu_select = "Data"; st.rerun()
    if cols[1].button("📏\n지수 산출", use_container_width=True): st.session_state.menu_select = "Analysis"; st.rerun()
    if cols[2].button("💡\n시뮬레이션", use_container_width=True): st.session_state.menu_select = "Sim"; st.rerun()
    if cols[3].button("🗺️\n위험 시각화", use_container_width=True): st.session_state.menu_select = "Viz"; st.rerun()

# --- 1. 데이터 전처리 모듈 ---
elif st.session_state.menu_select == "Data":
    st.header("📥 데이터 로드 및 전처리")
    if st.button("🏠 홈으로"): st.session_state.menu_select = "Home"; st.rerun()
    
    st.subheader("CSV 데이터 업로드")
    uploaded_file = st.file_uploader("파일을 선택하세요", type="csv")
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        st.success("데이터 로드 완료!")
    
    st.write("결측치 처리: 좌표(lat, lon)가 없는 데이터를 필터링합니다.")
    df_clean = df.dropna(subset=['lat', 'lon'])
    st.dataframe(df_clean, use_container_width=True)

# --- 2. 지수 산출 모듈 ---
elif st.session_state.menu_select == "Analysis":
    st.header("📏 접근성 지수 및 랭킹")
    if st.button("🏠 홈으로"): st.session_state.menu_select = "Home"; st.rerun()
    
    penalty = st.slider("거리 페널티 가중치", 0.0, 1.0, 0.3)
    df['basic_score'] = (df['시설수'] / df['인구수']) * 1000
    df['dist_penalty'] = df.apply(lambda r: haversine(126.9780, 37.5665, r['lon'], r['lat']), axis=1) * penalty
    df['final_score'] = df['basic_score'] - df['dist_penalty']
    
    st.subheader("🚨 접근성 취약 지역 상위 5")
    st.table(df.sort_values('final_score').head(5)[['구', 'final_score']])

# --- 3. 시뮬레이션 모듈 ---
elif st.session_state.menu_select == "Sim":
    st.header("💡 신설 시설 효과 시뮬레이션")
    if st.button("🏠 홈으로"): st.session_state.menu_select = "Home"; st.rerun()
    
    target = st.selectbox("대상 구 선택", df['구'].unique())
    add_count = st.number_input("신설 시설 수", 1, 5, 1)
    
    df['current_score'] = (df['시설수'] / df['인구수']) * 1000
    current_rank = df['current_score'].rank(ascending=False).astype(int)
    
    # 시뮬레이션
    df_sim = df.copy()
    df_sim.loc[df_sim['구'] == target, '시설수'] += add_count
    df_sim['new_score'] = (df_sim['시설수'] / df_sim['인구수']) * 1000
    new_rank = df_sim['new_score'].rank(ascending=False).astype(int)
    
    st.metric(f"{target} 순위 변화", f"{new_rank.loc[df['구']==target].values[0]}위", 
              f"{current_rank.loc[df['구']==target].values[0] - new_rank.loc[df['구']==target].values[0]} 단계 상승")

# --- 4. 위험 시각화 모듈 ---
elif st.session_state.menu_select == "Viz":
    st.header("🗺️ 서울시 복지 위험성 지도")
    if st.button("🏠 홈으로"): st.session_state.menu_select = "Home"; st.rerun()
    
    df['score'] = (df['시설수'] / df['인구수']) * 1000
    df['risk_index'] = 10 - df['score']
    
    st.pydeck_chart(pdk.Deck(
        initial_view_state=pdk.ViewState(latitude=37.5665, longitude=126.9780, zoom=10, pitch=45),
        layers=[
            pdk.Layer('ScatterplotLayer', df, get_position='[lon, lat]',
                      get_color='[255, 0, 0, 160]', get_radius='risk_index * 200', pickable=True),
            pdk.Layer('TextLayer', df, get_position='[lon, lat]', get_text='구', get_size=15)
        ],
        tooltip={"text": "{구}\n위험도: {risk_index:.2f}"}
    ))
    
    fig = px.bar(df.sort_values('risk_index', ascending=False), x='구', y='risk_index', color='risk_index', color_continuous_scale='Reds')
    st.plotly_chart(fig, use_container_width=True)