from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import date

from services.storage_service import load_portfolio, save_portfolio
from services.data_service import fetch_stock_quote, fetch_all_a_stocks
from services.indicator_service import calc_all_indicators, generate_signals
from services.data_service import fetch_kline

router = APIRouter()


@router.get("")
async def get_portfolio():
    """获取持仓列表"""
    return load_portfolio()


@router.get("/summary")
async def get_portfolio_summary():
    """获取持仓汇总，包含盈亏和操作建议"""
    portfolio = load_portfolio()
    positions = portfolio.get("positions", [])
    if not positions:
        return {
            "total_cost": 0, "total_value": 0,
            "total_profit_amount": 0, "total_profit_pct": 0,
            "today_profit_amount": 0, "today_profit_pct": 0,
            "positions": []
        }

    # 批量获取行情
    all_stocks_map = {s["code"]: s for s in fetch_all_a_stocks(use_cache=True)}

    enriched = []
    total_cost = 0
    total_value = 0
    today_profit = 0

    for pos in positions:
        code = pos["code"]
        shares = pos.get("shares", 0)
        cost_price = pos.get("cost_price", 0)
        cost_val = shares * cost_price

        quote = all_stocks_map.get(code) or fetch_stock_quote(code)
        if not quote:
            continue

        current_price = quote.get("price", cost_price)
        current_val = shares * current_price
        profit_amount = current_val - cost_val
        profit_pct = (profit_amount / cost_val * 100) if cost_val > 0 else 0
        today_change_pct = quote.get("change_pct", 0)
        today_profit_pos = shares * current_price * today_change_pct / (100 + today_change_pct)

        # 获取操作建议
        df = fetch_kline(code, days=60)
        indicators = calc_all_indicators(df) if not df.empty else {}
        _, suggestion, suggestion_detail = generate_signals(quote, indicators)

        # 止盈止损检查
        stop_loss_pct = -8.0
        take_profit_pct = 20.0
        if profit_pct <= stop_loss_pct:
            suggestion = "⚠️ 建议止损"
            suggestion_detail = f"亏损已达{abs(profit_pct):.1f}%，建议执行止损"
        elif profit_pct >= take_profit_pct:
            suggestion = "🎯 建议止盈"
            suggestion_detail = f"盈利已达{profit_pct:.1f}%，建议考虑止盈"

        total_cost += cost_val
        total_value += current_val
        today_profit += today_profit_pos

        enriched.append({
            "position": pos,
            "current_price": current_price,
            "current_value": round(current_val, 2),
            "cost_value": round(cost_val, 2),
            "profit_amount": round(profit_amount, 2),
            "profit_pct": round(profit_pct, 2),
            "today_change_pct": today_change_pct,
            "suggestion": suggestion,
            "suggestion_detail": suggestion_detail,
        })

    total_profit = total_value - total_cost
    return {
        "total_cost": round(total_cost, 2),
        "total_value": round(total_value, 2),
        "total_profit_amount": round(total_profit, 2),
        "total_profit_pct": round((total_profit / total_cost * 100) if total_cost > 0 else 0, 2),
        "today_profit_amount": round(today_profit, 2),
        "today_profit_pct": round((today_profit / total_cost * 100) if total_cost > 0 else 0, 2),
        "positions": enriched,
    }


@router.post("/position")
async def add_or_update_position(position: dict):
    """添加或更新持仓"""
    required = ["code", "name", "shares", "cost_price", "entry_date"]
    for field in required:
        if field not in position:
            raise HTTPException(status_code=400, detail=f"缺少字段: {field}")

    portfolio = load_portfolio()
    positions = portfolio.get("positions", [])
    code = position["code"]

    existing = next((p for p in positions if p["code"] == code), None)
    if existing:
        # 更新：加权平均成本
        old_shares = existing.get("shares", 0)
        old_cost = existing.get("cost_price", 0)
        new_shares = position.get("shares", 0)
        new_cost = position.get("cost_price", 0)
        total_shares = old_shares + new_shares
        if total_shares > 0:
            avg_cost = (old_shares * old_cost + new_shares * new_cost) / total_shares
            existing["shares"] = total_shares
            existing["cost_price"] = round(avg_cost, 4)
            existing["notes"] = position.get("notes", existing.get("notes", ""))
    else:
        positions.append(position)

    portfolio["positions"] = positions
    save_portfolio(portfolio)
    return {"success": True, "message": "持仓已更新"}


@router.put("/position/{code}")
async def update_position(code: str, update: dict):
    """直接覆盖更新持仓信息"""
    portfolio = load_portfolio()
    positions = portfolio.get("positions", [])
    pos = next((p for p in positions if p["code"] == code), None)
    if not pos:
        raise HTTPException(status_code=404, detail=f"持仓中没有 {code}")
    pos.update(update)
    save_portfolio(portfolio)
    return {"success": True}


@router.delete("/position/{code}")
async def delete_position(code: str):
    """删除持仓"""
    portfolio = load_portfolio()
    positions = portfolio.get("positions", [])
    new_positions = [p for p in positions if p["code"] != code]
    if len(new_positions) == len(positions):
        raise HTTPException(status_code=404, detail=f"持仓中没有 {code}")
    portfolio["positions"] = new_positions
    save_portfolio(portfolio)
    return {"success": True, "message": f"已删除 {code} 持仓"}
