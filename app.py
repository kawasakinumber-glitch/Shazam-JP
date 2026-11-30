import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import timedelta

# 1. ページの設定
st.set_page_config(page_title="Shazam 集計ツール", layout="wide")
st.title("🎵 Shazam 日時別データ分析")
st.markdown(
    '<a href="https://docs.google.com/spreadsheets/d/1BO-Y5NS12H8ydqcWcICy6VH6iQrF6UqmdLxAL1e2Sn4" style="font-size: 18px; color: #0066cc;">スプレッドシートURL(🔗共有×)</a>', 
    unsafe_allow_html=True
)

# タイトルと更新ボタンを横並びに配置
col_title, col_refresh = st.columns([4, 1])
with col_refresh:
    st.write("")  # 縦位置の調整用スペーサー
    if st.button("🔄 データを最新に更新", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# 2. GoogleスプレッドシートからExcel形式（.xlsx）でデータを自動取得
SHEET_URL = "https://docs.google.com/spreadsheets/d/1BO-Y5NS12H8ydqcWcICy6VH6iQrF6UqmdLxAL1e2Sn4/export?format=xlsx"

# タブ名（アーティスト一覧）のみを取得する関数
@st.cache_data(ttl=300)
def get_sheet_names():
    xls = pd.ExcelFile(SHEET_URL)
    return xls.sheet_names

# 選択されたアーティスト（1タブ）のデータのみを読み込む関数
@st.cache_data(ttl=300)
def load_single_sheet(sheet_name):
    df = pd.read_excel(SHEET_URL, sheet_name=sheet_name)
    if not df.empty:
        df.rename(columns={df.columns[0]: 'datetime'}, inplace=True)
        df['datetime'] = pd.to_datetime(df['datetime'], errors='coerce')
        df = df.dropna(subset=['datetime'])
    return df

try:
    # タブ名の一覧だけを取得
    artist_list = get_sheet_names()

    if artist_list:
        # 3. 2段階のセレクトボックスを配置
        col_select1, col_select2 = st.columns(2)
        
        with col_select1:
            # 1段階目：アーティスト（タブ名）を選択
            selected_artist = st.selectbox("アーティストを選択してください：", artist_list)
            
        # 選択されたアーティスト（タブ）のデータのみをロード
        df = load_single_sheet(selected_artist)

        # 2列目以降のヘッダー（曲名）の一覧を取得
        track_list = list(df.columns[1:]) if not df.empty else []

        if track_list:
            with col_select2:
                # 2段階目：曲名を選択
                selected_track = st.selectbox("曲名を選択してください：", track_list)

            # 4. 選択された曲のデータを抽出して並び替え
            track_df = df[['datetime', selected_track]].dropna().sort_values('datetime')
            track_df = track_df.rename(columns={selected_track: 'shazams'})

            if not track_df.empty:
                # 5. 期間の絞り込みフィルター
                st.markdown("---")
                col_period, col_custom = st.columns([2, 3])
                
                with col_period:
                    period_option = st.radio(
                        "表示期間：",
                        ["全期間", "直近7日間", "直近30日間", "カスタム指定"],
                        horizontal=True
                    )

                max_date = track_df['datetime'].max()
                min_date = track_df['datetime'].min()

                if period_option == "直近7日間":
                    start_dt = max_date - timedelta(days=7)
                    filtered_df = track_df[track_df['datetime'] >= start_dt]
                elif period_option == "直近30日間":
                    start_dt = max_date - timedelta(days=30)
                    filtered_df = track_df[track_df['datetime'] >= start_dt]
                elif period_option == "カスタム指定":
                    with col_custom:
                        date_range = st.date_input(
                            "開始日 〜 終了日を選択：",
                            value=(min_date.date(), max_date.date()),
                            min_value=min_date.date(),
                            max_value=max_date.date()
                        )
                    if len(date_range) == 2:
                        start_d, end_d = date_range
                        filtered_df = track_df[
                            (track_df['datetime'].dt.date >= start_d) &
                            (track_df['datetime'].dt.date <= end_d)
                        ]
                    else:
                        filtered_df = track_df
                else:
                    filtered_df = track_df

                # 6. レイアウト（左右2カラムに分割）
                if not filtered_df.empty:
                    col1, col2 = st.columns(2)

                    with col1:
                        st.subheader("📈 Shazam数の推移")
                        fig = px.line(filtered_df, x='datetime', y='shazams', 
                                      labels={'datetime': '日時', 'shazams': 'Shazam数'},
                                      markers=True)
                        fig.update_traces(hovertemplate='日時: %{x|%Y-%m-%d %H:%M}<br>Shazam数: %{y}')
                        st.plotly_chart(fig, use_container_width=True)

                    with col2:
                        st.subheader("📊 データ一覧")
                        display_df = filtered_df.copy()
                        display_df['datetime'] = display_df['datetime'].dt.strftime('%Y-%m-%d %H:%M')
                        st.dataframe(display_df, height=400, use_container_width=True)
                else:
                    st.info("指定された期間内にデータがありません。")
            else:
                st.warning("選択された曲のデータが見つかりませんでした。")
        else:
            st.error("選択したタブ内に曲名が見つかりませんでした。2列目以降に曲名が並んでいるか確認してください。")
    else:
        st.error("スプレッドシートからタブ（アーティスト名）が読み込めませんでした。")

except Exception as e:
    st.error(f"データの読み込みに失敗しました。エラー内容: {e}")