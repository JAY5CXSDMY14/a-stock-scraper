from fastapi import APIRouter, HTTPException
from services.storage_service import load_watchlist, save_watchlist
from services.data_service import fetch_all_a_stocks, fetch_kline
from services.indicator_service import calc_all_indicators, generate_signals

router = APIRouter()


@router.get("")
async def get_watchlist():
    """获取自选股列表（含实时行情和信号）"""
    watchlist = load_watchlist()
    if not watchlist:
        return {"data": []}

    all_stocks_map = {s["code"]: s for s in fetch_all_a_stocks(use_cache=True)}
    results = []
    for item in watchlist:
        code = item["code"]
        quote = all_stocks_map.get(code, {})
        if not quote:
            quote = {"code": code, "name": item.get("name", ""), "price": 0, "change_pct": 0}

        # 简单信号（不获取K线，保持响应速度）
        suggestion = "建议观望"
        change_pct = quote.get("change_pct", 0)
        vol_ratio = quote.get("volume_ratio", 1)
        if vol_ratio > 2 and change_pct > 2:
            suggestion = "建议关注买入"
        elif change_pct < -3:
            suggestion = "注意风险"

        results.append({
            **quote,
            "notes": item.get("notes", ""),
            "added_date": item.get("added_date", ""),
            "suggestion": suggestion,
        })

    results.sort(key=lambda x: x.get("change_pct", 0), reverse=True)
    return {"data": results}


@router.post("/{code}")
async def add_to_watchlist(code: str, body: dict = {}):
    """添加到自选股"""
    watchlist = load_watchlist()
    if any(w["code"] == code for w in watchlist):
        return {"success": True, "message": "已在自选股中"}

    # 获取股票名称
    all_stocks = fetch_all_a_stocks(use_cache=True)
    stock = next((s for s in all_stocks if s["code"] == code), None)
    name = stock["name"] if stock else body.get("name", code)

    from datetime import date
    watchlist.append({
        "code": code,
        "name": name,
        "notes": body.get("notes", ""),
        "added_date": str(date.today()),
    })
    save_watchlist(watchlist)
    return {"success": True, "message": f"已添加 {name} 到自选股"}


@router.delete("/{code}")
async def remove_from_watchlist(code: str):
    """从自选股移除"""
    watchlist = load_watchlist()
    new_list = [w for w in watchlist if w["code"] != code]
    if len(new_list) == len(watchlist):
        raise HTTPException(status_code=404, detail=f"自选股中没有 {code}")
    save_watchlist(new_list)
    return {"success": True, "message": f"已从自选股移除 {code}"}


@router.put("/{code}/notes")
async def update_notes(code: str, body: dict):
    """更新备注"""
    watchlist = load_watchlist()
    item = next((w for w in watchlist if w["code"] == code), None)
    if not item:
        raise HTTPException(status_code=404, detail=f"自选股中没有 {code}")
    item["notes"] = body.get("notes", "")
    save_watchlist(watchlist)
    return {"success": True}
