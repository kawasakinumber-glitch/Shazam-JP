import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta, timezone

# 1. ページの設定
st.set_page_config(page_title="Shazam 集計ツール", layout="wide")

# ==========================================
# ★ 参照したいスプレッドシートをここに追加・編集
# ==========================================
SPREADSHEETS = {
    "TOBE": "1BO-Y5NS12H8ydqcWcICy6VH6iQrF6UqmdLxAL1e2Sn4",
}

# ★ お知らせを管理するタブ名（別ファイルにする場合はURLを直接指定）
NOTICE_SHEET_NAME = "お知らせ"

# タイトルと更新ボタンを横並びに配置
col_title, col_refresh = st.columns((4, 1))
with col_title:
    st.title("🎵 Shazam 日時別データ分析")
with col_refresh:
    st.write("")  # 縦位置の調整用スペーサー
    if st.button("🔄 データを最新に更新", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# タブ名（アーティスト一覧）のみを取得する関数
@st.cache_data(ttl=300)
def get_sheet_names(export_url):
    xls = pd.ExcelFile(export_url)
    return xls.sheet_names

# ★ お知らせデータを読み込む関数
@st.cache_data(ttl=300)
def load_notices(export_url, sheet_name):
    try:
        df = pd.read_excel(export_url, sheet_name=sheet_name)
        return df.dropna(how='all')  # 空行を除外
    except Exception:
        return pd.DataFrame()  # タブが存在しない場合は空を返す

# 選択されたアーティスト（1タブ）のデータのみを読み込む関数
@st.cache_data(ttl=300)
def load_single_sheet(export_url, sheet_name):
    df = pd.read_excel(export_url, sheet_name=sheet_name)
    if not df.empty:
        # 1列目の列名を取得して 'datetime' に変更
        first_col = next(iter(df.columns))
        df = df.rename(columns={first_col: 'datetime'})
        df['datetime'] = pd.to_datetime(df['datetime'], errors='coerce')
        df = df.dropna(subset=['datetime'])
    return df

try:
    # 2. 3段階のセレクトボックスを横並びに配置
    col_select1, col_select2, col_select3 = st.columns(3)

    with col_select1:
        # 1段階目：スプレッドシートを選択
        selected_sheet_label = st.selectbox("スプレッドシートを選択：", list(SPREADSHEETS.keys()))

    # 選択されたスプレッドシートのIDとURLを生成
    sheet_id = SPREADSHEETS[selected_sheet_label]
    sheet_view_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}"
    sheet_export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"

    # ★ お知らせ欄の表示
    notice_df = load_notices(sheet_export_url, NOTICE_SHEET_NAME)
    if not notice_df.empty:
        with st.expander("📢 お知らせ", expanded=True):
            for _, row in notice_df.iterrows():
                # 1列目（日付）と2列目（内容）を取得
                date_val = str(row.iloc[0]) if pd.notna(row.iloc[0]) else ""
                # 日付がdatetime型で読み込まれた場合に整形
                if isinstance(row.iloc[0], pd.Timestamp):
                    date_val = row.iloc[0].strftime('%Y-%m-%d')
                content_val = str(row.iloc[1]) if len(row) > 1 and pd.notna(row.iloc[1]) else ""
                
                if date_val:
                    st.markdown(f"**{date_val}** ： {content_val}")
                else:
                    st.markdown(f"{content_val}")

    # 選択中のスプレッドシートへのリンクを表示
    st.markdown(
        '<a href="https://docs.google.com/forms/d/1wqwdZ0B4eqG_qNqUpBriP6vnvzBFAHvLHhtSlg6WTK0" target="_blank" style="font-size: 16px; color: #0066cc;">Shazam回数データ情報提供フォームを開く</a>', 
        unsafe_allow_html=True
    )

    st.caption('このサイトはTOBE公式およびShazam公式とは関係ありません。いちファンが収集したデータ一覧です。')

    # 選択されたスプレッドシートからタブ名の一覧を取得
    all_sheets = get_sheet_names(sheet_export_url)
    # ★ 「お知らせ」タブをアーティスト一覧から除外
    artist_list = [s for s in all_sheets if s != NOTICE_SHEET_NAME]

    if artist_list:
        with col_select2:
            # 2段階目：アーティスト（タブ名）を選択
            selected_artist = st.selectbox("アーティストを選択：", artist_list)
            
        # 選択されたアーティスト（タブ）のデータのみをロード
        df = load_single_sheet(sheet_export_url, selected_artist)

        # 2列目以降のヘッダー（曲名）の一覧を取得（'datetime' 以外の列を抽出）
        track_list = [col for col in df.columns if col != 'datetime'] if not df.empty else []

        if track_list:
            with col_select3:
                # 3段階目：曲名を選択
                selected_track = st.selectbox("曲名を選択：", track_list)

            # 3. 選択された曲のデータを抽出して並び替え
            track_df = df[['datetime', selected_track]].dropna().sort_values('datetime')
            track_df = track_df.rename(columns={selected_track: 'shazams'})

            if not track_df.empty:
                # 4. 期間の絞り込みフィルター
                st.markdown("---")
                col_period, col_custom = st.columns((3, 2))
                
                with col_period:
                    period_option = st.radio(
                        "表示期間：",
                        ["全期間", "直近7日間", "直近30日間", "カスタム指定"],
                        horizontal=True
                    )

                # 日本時間（JST）の「今日」の日付を取得
                JST = timezone(timedelta(hours=9))
                today_date = datetime.now(JST).date()

                min_date = track_df['datetime'].min().date()
                max_date = track_df['datetime'].max().date()

                if period_option == "直近7日間":
                    start_d = today_date - timedelta(days=6)
                    filtered_df = track_df[track_df['datetime'].dt.date >= start_d]
                elif period_option == "直近30日間":
                    start_d = today_date - timedelta(days=29)
                    filtered_df = track_df[track_df['datetime'].dt.date >= start_d]
                elif period_option == "カスタム指定":
                    with col_custom:
                        date_range = st.date_input(
                            "開始日 〜 終了日を選択：",
                            value=(min_date, max_date),
                            min_value=min_date,
                            max_value=max(max_date, today_date)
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

                # 5. レイアウト（左右2カラムに分割）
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
                    st.info(f"直近の期間（{start_d} 以降）にデータがありません。")
            else:
                st.warning("選択された曲のデータが見つかりませんでした。")
        else:
            st.error("選択したタブ内に曲名が見つかりませんでした。2列目以降に曲名が並んでいるか確認してください。")
    else:
        st.error("スプレッドシートからタブ（アーティスト名）が読み込めませんでした。")

except Exception as e:
    st.error(f"データの読み込みに失敗しました。エラー内容: {e}")