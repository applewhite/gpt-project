# backtests/backtest_vectorbt.py
import argparse
import pandas as pd
from sqlalchemy import text
from scripts.utils import get_engine
import vectorbt as vbt
from pathlib import Path
import webbrowser

# 가격 로드
def load_price(ticker: str, source: str = None, date_from=None, date_to=None):
    eng = get_engine()
    query = '''
        SELECT date, adj_close
        FROM prices
        WHERE ticker = :ticker
    '''
    params = {'ticker': ticker}
    if source:
        query += ' AND source = :source'
        params['source'] = source
    query += ' ORDER BY date ASC'

    df = pd.read_sql_query(text(query), eng, params=params, parse_dates=['date']).set_index('date')
    if date_from:
        df = df[df.index >= pd.to_datetime(date_from)]
    if date_to:
        df = df[df.index <= pd.to_datetime(date_to)]
    return df['adj_close']

# 차트 한글화
def localize_plot_ko(fig):
    if hasattr(fig.layout, "annotations") and fig.layout.annotations:
        for ann in fig.layout.annotations:
            if ann.text == "Orders": ann.text = "주문"
            elif ann.text == "Trade PnL": ann.text = "거래 손익"
            elif ann.text == "Cumulative Returns": ann.text = "누적 수익률"
    fig.update_yaxes(title_text="가격", row=1, col=1)
    fig.update_yaxes(title_text="거래 손익", row=2, col=1)
    fig.update_yaxes(title_text="누적 수익률", row=3, col=1)
    fig.update_xaxes(title_text="날짜", row=3, col=1)
    name_map = {
        "Close":"종가","Open":"시가","Buy":"매수","Sell":"매도",
        "Benchmark":"벤치마크","Value":"자산가치",
        "Closed - Profit":"청산·이익","Closed - Loss":"청산·손실",
    }
    for tr in fig.data:
        if getattr(tr, "name", None) in name_map:
            tr.name = name_map[tr.name]
    fig.update_layout(font=dict(family="Malgun Gothic, Apple SD Gothic Neo, Arial", size=12),
                      legend_title_text="범례", separators=",.")
    return fig

# HTML 표 생성
def stats_to_html(stats_df, ticker, fast, slow, source):
    stats_df = stats_df.copy().applymap(lambda x: round(x, 4) if isinstance(x, (float, int)) else x)
    table = stats_df.to_html(index=False, justify="center")
    header = f"<h2>백테스트 요약 (SMA 교차)</h2><p>종목: {ticker} | 단기: {fast} | 장기: {slow} | 소스: {source or '미지정'}</p>"
    return header + table

# 실행 로직
def run_sma(bt_ticker: str, fast: int, slow: int, source: str, date_from: str, date_to: str, auto_open: bool):
    price = load_price(bt_ticker, source, date_from, date_to).dropna()
    if price.empty:
        raise ValueError("가격 데이터를 불러오지 못했습니다. 먼저 데이터를 적재하세요.")

    fast_ma = vbt.MA.run(price, window=fast).ma
    slow_ma = vbt.MA.run(price, window=slow).ma
    entries, exits = fast_ma > slow_ma, fast_ma < slow_ma

    pf = vbt.Portfolio.from_signals(price, entries, exits, fees=0.0005, slippage=0.0005)
    stats = pf.stats()

    # 한글 라벨링
    rename_map = {
        "Start":"시작일","End":"종료일","Period":"기간(영업일)",
        "Start Value":"초기자본","End Value":"최종자본",
        "Total Return [%]":"총수익률[%]","Benchmark Return [%]":"벤치마크 수익률[%]",
        "Max Gross Exposure [%]":"최대 익스포저[%]","Total Fees Paid":"누적 수수료",
        "Max Drawdown [%]":"최대낙폭[%]","Max Drawdown Duration":"최대낙폭 지속일",
        "Total Trades":"총 거래수","Total Closed Trades":"청산 거래수",
        "Total Open Trades":"미청산 거래수","Open Trade PnL":"미청산 손익",
        "Win Rate [%]":"승률[%]","Best Trade [%]":"최고 거래수익[%]",
        "Worst Trade [%]":"최저 거래손실[%]","Avg Winning Trade [%]":"평균 이익거래[%]",
        "Avg Losing Trade [%]":"평균 손실거래[%]",
        "Avg Winning Trade Duration":"이익거래 평균보유일",
        "Avg Losing Trade Duration":"손실거래 평균보유일",
        "Profit Factor":"프로핏팩터","Expectancy":"기대값",
        "Sharpe Ratio":"샤프비율","Calmar Ratio":"칼마비율",
        "Omega Ratio":"오메가비율","Sortino Ratio":"소르티노비율",
    }
    stats_df = pd.DataFrame({
        "지표(한글)":[rename_map.get(k, k) for k in stats.index],
        "원문키":stats.index,
        "값":stats.values
    })
    print(f"=== 백테스트 요약 (SMA 교차) ===\n종목: {bt_ticker} | 단기: {fast} | 장기: {slow} | 소스: {source or '미지정'}")
    print(stats_df)

    # 차트 및 HTML
    fig = pf.plot()
    fig.update_layout(title=f"SMA 교차 전략: {bt_ticker} (단기={fast}, 장기={slow})")
    localize_plot_ko(fig)
    fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
    stats_html = stats_to_html(stats_df, bt_ticker, fast, slow, source)
    full_html = f"<html><meta charset='utf-8'><body>{stats_html}{fig_html}</body></html>"

    out_path = Path(f"backtest_{bt_ticker}_{fast}_{slow}.html").resolve()
    out_path.write_text(full_html, encoding="utf-8")
    print(f"결과 HTML 저장 완료: {out_path}")

    if auto_open:
        try:
            webbrowser.open(out_path.as_uri(), new=2)  # 새 탭 우선
        except Exception:
            # 일부 환경에서 as_uri 실패 시 파일 경로로 재시도
            webbrowser.open(str(out_path))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ticker', required=True, help='티커 (예: NVDA 또는 005930)')
    ap.add_argument('--source', default=None, help='US 또는 KR (선택)')
    ap.add_argument('--fast', type=int, default=20)
    ap.add_argument('--slow', type=int, default=60)
    ap.add_argument('--from', dest='date_from', default=None)
    ap.add_argument('--to', dest='date_to', default=None)
    ap.add_argument('--no-open', action='store_true', help='결과 HTML 자동 열기 비활성화')
    args = ap.parse_args()

    run_sma(args.ticker, args.fast, args.slow, args.source, args.date_from, args.date_to, auto_open=not args.no_open)

if __name__ == "__main__":
    main()
                                                                                                                                                                                                                                    