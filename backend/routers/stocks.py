from fastapi import APIRouter, HTTPException
from typing import Optional
from services.data_service import fetch_stock_quote, fetch_kline, fetch_all_a_stocks
from services.indicator_service import calc_all_indicators, generate_signals
from models.stock import StockDetail, StockQuote, KLineBar, TechnicalIndicators, StockSignal

router = APIRouter()


@router.get("/search")
async def search_stocks(q: str):
    """搜索股票（按代码或名称）"""
    all_stocks = fetch_all_a_stocks(use_cache=True)
    q = q.strip().upper()
    results = [
        s for s in all_stocks
        if q in s.get("code", "").upper()
        or q in s.get("name", "").upper()
    ][:20]
    return {"data": results}


@router.get("/{code}/quote")
async def get_quote(code: str):
    """获取股票实时行情"""
    quote = fetch_stock_quote(code)
    if not quote:
        raise HTTPException(status_code=404, detail=f"找不到股票 {code}")
    return {"data": quote}


@router.get("/{code}/kline")
async def get_kline(code: str, days: int = 120):
    """获取K线数据"""
    df = fetch_kline(code, days=days)
    if df.empty:
        raise HTTPException(status_code=404, detail=f"找不到K线数据 {code}")
    bars = []
    for _, row in df.iterrows():
        bars.append({
            "date": str(row["date"].date()) if hasattr(row["date"], "date") else str(row["date"]),
            "open": row["open"],
            "close": row["close"],
            "high": row["high"],
            "low": row["low"],
            "volume": row["volume"],
            "turnover": row["turnover"],
            "change_pct": row["change_pct"],
            "turnover_rate": row["turnover_rate"],
        })
    return {"data": bars}


@router.get("/{code}/detail")
async def get_stock_detail(code: str):
    """获取股票完整分析：行情 + K线 + 技术指标 + 信号"""
    # 获取行情
    quote = fetch_stock_quote(code)
    if not quote:
        # 从全量数据中找
        all_stocks = fetch_all_a_stocks(use_cache=True)
        quote = next((s for s in all_stocks if s["code"] == code), None)
    if not quote:
        raise HTTPException(status_code=404, detail=f"找不到股票 {code}")

    # 获取K线
    df = fetch_kline(code, days=120)
    bars = []
    indicators = {}
    if not df.empty:
        for _, row in df.iterrows():
            bars.append({
                "date": str(row["date"].date()) if hasattr(row["date"], "date") else str(row["date"]),
                "open": row["open"],
                "close": row["close"],
                "high": row["high"],
                "low": row["low"],
                "volume": row["volume"],
                "turnover": row["turnover"],
                "change_pct": row["change_pct"],
                "turnover_rate": row["turnover_rate"],
            })
        indicators = calc_all_indicators(df)

    # 生成信号
    signals, suggestion, suggestion_detail = generate_signals(quote, indicators)

    return {
        "quote": quote,
        "klines": bars,
        "indicators": indicators,
        "signals": signals,
        "suggestion": suggestion,
        "suggestion_detail": suggestion_detail,
    }
