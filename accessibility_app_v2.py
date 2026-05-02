import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk

# 페이지 설정
st.set_page_config(page_title="복지 접근성 취약점수 분석", layout="wide")

# 스타일 설정
st.markdown("""
    <style>
    .main { background-color: #f9f9f9; }
    .stMetric { background-color: white; padding: 15px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
    h1, h2 { color: #1f4e79; }
    </style>
""", unsafe_allow_html=True)

# --- 1. 데이터 로드 (사용자 제공 데이터 기반) ---
@st.cache_data
def load_welfare_data():
    # 노인 데이터 (서울시 25개구 통계)
    elderly_data = {
        '구': ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구', '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구', '관악구', '서초구', '강남구', '송파구', '강동구'],
        'lat': [37.5730, 37.5641, 37.5384, 37.5633, 37.5485, 37.5744, 37.6065, 37.5891, 37.6396, 37.6688, 37.6542, 37.6027, 37.5791, 37.5661, 37.5169, 37.5509, 37.4954, 37.4568, 37.5262, 37.5047, 37.4781, 37.4835, 37.5172, 37.5145, 37.5301],
        'lon': [126.9794, 126.9979, 126.9654, 127.0371, 127.0859, 127.0400, 127.0927, 127.0182, 127.0250, 127.0471, 127.0564, 126.9291, 126.9368, 126.9016, 126.8664, 126.8494, 126.8586, 126.8954, 126.8959, 126.9411, 126.9515, 127.0326, 127.0473, 127.1062, 127.1237],
        '시설_천명당': [2.49, 1.99, 2.74, 3.42, 1.70, 2.14, 1.73, 2.25, 1.65, 1.93, 2.64, 1.85, 2.11, 2.83, 2.32, 2.27, 2.61, 1.70, 2.79, 2.16, 1.44, 2.17, 2.15, 1.69, 1.56],
        '교통_밀도': [16.94, 25.00, 15.96, 27.82, 18.05, 23.42, 21.24, 24.91, 17.58, 18.06, 14.87, 17.40, 26.55, 25.32, 19.53, 14.96, 25.45, 27.50, 20.57, 27.71, 16.40, 13.92, 14.30, 16.23, 18.58],
        '병원_밀도': [19.95, 60.14, 14.82, 28.53, 34.47, 43.88, 30.65, 22.79, 20.21, 18.45, 21.47, 23.86, 25.30, 33.04, 39.00, 22.99, 30.32, 28.11, 33.81, 37.00, 24.38, 31.83, 75.63, 37.28, 36.48]
    }
    
    # 장애인 데이터 (서울시 25개구 통계)
    disabled_data = {
        '구': elderly_data['구'],
        'lat': elderly_data['lat'],
        'lon': elderly_data['lon'],
        '편의시설_인당': [0.4292, 0.6141, 0.4100, 0.1915, 0.2997, 0.1664, 0.1949, 0.1602, 0.1020, 0.1640, 0.0591, 0.1451, 0.1746, 0.2934, 0.1308, 0.1851, 0.1609, 0.2671, 0.2748, 0.1074, 0.1170, 0.7591, 0.7566, 0.2283, 0.2731],
        '복지시설_천명당': [0.71, 2.07, 0.87, 0.74, 0.83, 0.39, 0.20, 0.18, 0.59, 0.73, 1.16, 0.56, 0.84, 0.89, 0.51, 0.68, 0.62, 0.50, 0.54, 0.64, 0.60, 1.28, 1.10, 0.84, 0.90],
        '복지시설_밀도': [0.17, 1.10, 0.27, 0.47, 0.59, 0.42, 0.22, 0.12, 0.42, 0.53, 0.85, 0.40, 0.57, 0.46, 0.52, 0.46, 0.60, 0.46, 0.33, 0.55, 0.41, 0.28, 0.43, 0.50, 0.69]
    }
    
    return pd.DataFrame(elderly_data), pd.DataFrame(disabled_data)

df_elderly, df_disabled = load_welfare_data()

# --- 2. 점수 산출 및 순위 부여 함수 ---
def process_scores(df, cols, weights):
    # 표준화 (0~1 사이로 변환)
    for col in cols:
        df[f'{col}_norm'] = (df[col] - df[col].min()) / (df[col].max() - df[col].min())
    
    # 종합 점수 계산 (사용자 설정 가중치 반영)
    df['total_score'] = 0
    for i, col in enumerate(cols):
        df['total_score'] += df[f'{col}_norm'] * weights[i]
    
    df['total_score'] = df['total_score'] * 100
    
    # 순위 부여 (점수가 높을수록 복지 환경이 좋음)
    df['rank'] = df['total_score'].rank(ascending=False).astype(int)
    
    # 위험 등급 부여 (점수 기반 하위 20%는 고위험)
    def get_risk_grade(score):
        if score < df['total_score'].quantile(0.2): return "고위험"
        elif score < df['total_score'].quantile(0.5): return "주의"
        elif score < df['total_score'].quantile(0.8): return "보통"
        else: return "양호"
    
    df['위험등급'] = df['total_score'].apply(get_risk_grade)
    return df

# --- 3. UI 메인 대시보드 ---
st.title("🛡️ 복지 접근성 취약점수 및 위험도 분석 시스템")
st.markdown("지역별 실제 통계 데이터를 바탕으로 **점수 산출 → 순위 부여 → 위험 등급 설정 → 히트맵 시각화**를 수행합니다.")

tab1, tab2 = st.tabs(["👵 노인 복지 분석", "♿ 장애인 복지 분석"])

with tab1:
    st.subheader("노인 복지 접근성 지표 및 가중치 설정")
    w1 = st.slider("노인 시설 수급률 가중치", 0.0, 1.0, 0.4, key='e1')
    w2 = st.slider("교통 접근성(지하철/버스) 가중치", 0.0, 1.0, 0.3, key='e2')
    w3 = st.slider("의료 시설 밀도 가중치", 0.0, 1.0, 0.3, key='e3')
    
    res_e = process_scores(df_elderly, ['시설_천명당', '교통_밀도', '병원_밀도'], [w1, w2, w3])
    
    c1, c2 = st.columns([2, 1])
    with c1:
        # 히트맵 시각화
        st.pydeck_chart(pdk.Deck(
            map_style='mapbox://styles/mapbox/light-v9',
            initial_view_state=pdk.ViewState(latitude=37.5665, longitude=126.9780, zoom=10.5, pitch=45),
            layers=[pdk.Layer(
                'ScatterplotLayer', res_e, get_position='[lon, lat]',
                get_color='[255 - (total_score * 2.5), total_score * 2.5, 0, 160]',
                get_radius='100 + (total_score * 10)', pickable=True
            )],
            tooltip={"text": "{구}\n종합점수: {total_score:.1f}\n순위: {rank}위\n등급: {위험등급}"}
        ))
    with c2:
        st.write("**자치구별 순위 및 등급**")
        st.dataframe(res_e[['구', 'rank', 'total_score', '위험등급']].sort_values('rank'), hide_index=True)

with tab2:
    st.subheader("장애인 복지 접근성 지표 및 가중치 설정")
    dw1 = st.slider("장애인 편의시설 수급률 가중치", 0.0, 1.0, 0.4, key='d1')
    dw2 = st.slider("장애인 복지시설 수급률 가중치", 0.0, 1.0, 0.4, key='d2')
    dw3 = st.slider("복지시설 공간 밀도 가중치", 0.0, 1.0, 0.2, key='d3')
    
    res_d = process_scores(df_disabled, ['편의시설_인당', '복지시설_천명당', '복지시설_밀도'], [dw1, dw2, dw3])
    
    d1, d2 = st.columns([2, 1])
    with d1:
        # 히트맵 시각화
        st.pydeck_chart(pdk.Deck(
            map_style='mapbox://styles/mapbox/light-v9',
            initial_view_state=pdk.ViewState(latitude=37.5665, longitude=126.9780, zoom=10.5, pitch=45),
            layers=[pdk.Layer(
                'ScatterplotLayer', res_d, get_position='[lon, lat]',
                get_color='[255 - (total_score * 2.5), total_score * 2.5, 0, 160]',
                get_radius='100 + (total_score * 10)', pickable=True
            )],
            tooltip={"text": "{구}\n종합점수: {total_score:.1f}\n순위: {rank}위\n등급: {위험등급}"}
        ))
    with d2:
        st.write("**자치구별 순위 및 등급**")
        st.dataframe(res_d[['구', 'rank', 'total_score', '위험등급']].sort_values('rank'), hide_index=True)

st.divider()
st.caption("본 분석 도구는 사용자가 입력한 통계 수치를 표준화하여 상대적인 취약 지역을 찾아내는 시뮬레이션 시스템입니다.")