from fastapi import APIRouter, HTTPException
from typing import List
import uuid
from datetime import date

from services.storage_service import load_strategies, save_strategies

router = APIRouter()


@router.get("")
async def get_strategies():
    """获取所有策略"""
    return {"data": load_strategies()}


@router.get("/{strategy_id}")
async def get_strategy(strategy_id: str):
    """获取单个策略"""
    strategies = load_strategies()
    s = next((x for x in strategies if x["id"] == strategy_id), None)
    if not s:
        raise HTTPException(status_code=404, detail=f"策略 {strategy_id} 不存在")
    return {"data": s}


@router.post("")
async def create_strategy(strategy: dict):
    """创建新策略"""
    if not strategy.get("name"):
        raise HTTPException(status_code=400, detail="策略名称不能为空")

    strategies = load_strategies()
    today = str(date.today())
    strategy["id"] = strategy.get("id") or str(uuid.uuid4())[:8]
    strategy["created_at"] = today
    strategy["updated_at"] = today
    strategy.setdefault("conditions", [])
    strategy.setdefault("universe", "all")
    strategy.setdefault("custom_stocks", [])
    strategy.setdefault("stop_loss_pct", 8.0)
    strategy.setdefault("take_profit_pct", 20.0)
    strategy.setdefault("is_active", True)

    # 检查ID是否重复
    if any(s["id"] == strategy["id"] for s in strategies):
        strategy["id"] = str(uuid.uuid4())[:8]

    strategies.append(strategy)
    save_strategies(strategies)
    return {"success": True, "data": strategy}


@router.put("/{strategy_id}")
async def update_strategy(strategy_id: str, update: dict):
    """更新策略"""
    strategies = load_strategies()
    s = next((x for x in strategies if x["id"] == strategy_id), None)
    if not s:
        raise HTTPException(status_code=404, detail=f"策略 {strategy_id} 不存在")
    update.pop("id", None)  # 不允许修改ID
    update["updated_at"] = str(date.today())
    s.update(update)
    save_strategies(strategies)
    return {"success": True, "data": s}


@router.delete("/{strategy_id}")
async def delete_strategy(strategy_id: str):
    """删除策略"""
    strategies = load_strategies()
    new_list = [s for s in strategies if s["id"] != strategy_id]
    if len(new_list) == len(strategies):
        raise HTTPException(status_code=404, detail=f"策略 {strategy_id} 不存在")
    save_strategies(new_list)
    return {"success": True}
