from fastapi import APIRouter
from services.data_service import fetch_market_indices, fetch_all_a_stocks

router = APIRouter()


@router.get("/indices")
async def get_indices():
    """获取主要市场指数行情"""
    indices = fetch_market_indices()
    return {"data": indices}


@router.get("/overview")
async def get_market_overview():
    """获取市场整体概况：涨跌统计、量价概况"""
    all_stocks = fetch_all_a_stocks(use_cache=True)
    if not all_stocks:
        return {"error": "获取市场数据失败"}

    up_count = sum(1 for s in all_stocks if s.get("change_pct", 0) > 0)
    down_count = sum(1 for s in all_stocks if s.get("change_pct", 0) < 0)
    flat_count = len(all_stocks) - up_count - down_count
    limit_up = sum(1 for s in all_stocks if s.get("change_pct", 0) >= 9.9)
    limit_down = sum(1 for s in all_stocks if s.get("change_pct", 0) <= -9.9)
    avg_change = sum(s.get("change_pct", 0) for s in all_stocks) / len(all_stocks) if all_stocks else 0
    total_turnover = sum(s.get("turnover", 0) for s in all_stocks)

    return {
        "total": len(all_stocks),
        "up_count": up_count,
        "down_count": down_count,
        "flat_count": flat_count,
        "limit_up": limit_up,
        "limit_down": limit_down,
        "avg_change_pct": round(avg_change, 2),
        "total_turnover": total_turnover,
    }


@router.get("/top_gainers")
async def get_top_gainers(limit: int = 20):
    """涨幅榜"""
    stocks = fetch_all_a_stocks(use_cache=True)
    filtered = [s for s in stocks if s.get("change_pct", 0) < 20 and s.get("price", 0) > 0]
    top = sorted(filtered, key=lambda x: x.get("change_pct", 0), reverse=True)[:limit]
    return {"data": top}


@router.get("/top_losers")
async def get_top_losers(limit: int = 20):
    """跌幅榜"""
    stocks = fetch_all_a_stocks(use_cache=True)
    filtered = [s for s in stocks if s.get("change_pct", 0) > -20 and s.get("price", 0) > 0]
    bottom = sorted(filtered, key=lambda x: x.get("change_pct", 0))[:limit]
    return {"data": bottom}


@router.get("/top_volume")
async def get_top_volume(limit: int = 20):
    """成交额榜"""
    stocks = fetch_all_a_stocks(use_cache=True)
    top = sorted(stocks, key=lambda x: x.get("turnover", 0), reverse=True)[:limit]
    return {"data": top}
