from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional
import logging

from services.storage_service import load_strategies
from services.screener_service import screen_stocks
from models.strategy import Strategy, StrategyCondition

router = APIRouter()
logger = logging.getLogger(__name__)

# 缓存最近一次选股结果
_screen_cache = {}


@router.get("/run/{strategy_id}")
async def run_screener(strategy_id: str, use_cache: bool = True):
    """
    执行选股
    - strategy_id: 策略ID（使用已保存的策略）
    - use_cache: 是否使用缓存结果（默认True，5分钟内不重复运行）
    """
    import time
    cache_key = strategy_id
    if use_cache and cache_key in _screen_cache:
        cached = _screen_cache[cache_key]
        if time.time() - cached["timestamp"] < 300:  # 5分钟缓存
            return {
                "data": cached["results"],
                "count": len(cached["results"]),
                "cached": True,
                "cached_at": cached["cached_at"],
            }

    strategies = load_strategies()
    s_data = next((s for s in strategies if s["id"] == strategy_id), None)
    if not s_data:
        raise HTTPException(status_code=404, detail=f"策略 {strategy_id} 不存在")

    try:
        # 将dict转为Strategy对象
        conditions = [StrategyCondition(**c) for c in s_data.get("conditions", [])]
        strategy = Strategy(
            id=s_data["id"],
            name=s_data["name"],
            description=s_data.get("description", ""),
            tdx_code=s_data.get("tdx_code", ""),
            conditions=conditions,
            universe=s_data.get("universe", "all"),
            custom_stocks=s_data.get("custom_stocks", []),
            stop_loss_pct=s_data.get("stop_loss_pct", 8.0),
            take_profit_pct=s_data.get("take_profit_pct", 20.0),
        )
        results = screen_stocks(strategy)
        results_dict = [r.dict() for r in results]

        import datetime
        now_str = datetime.datetime.now().strftime("%H:%M:%S")
        _screen_cache[cache_key] = {
            "results": results_dict,
            "timestamp": time.time(),
            "cached_at": now_str,
        }

        return {
            "data": results_dict,
            "count": len(results_dict),
            "cached": False,
            "strategy_name": strategy.name,
        }
    except Exception as e:
        logger.error(f"选股失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"选股执行失败: {str(e)}")


@router.post("/run/custom")
async def run_custom_screener(strategy: dict):
    """
    使用临时自定义策略运行选股（不保存）
    body: 策略dict，格式同Strategy模型
    """
    try:
        conditions = [StrategyCondition(**c) for c in strategy.get("conditions", [])]
        s = Strategy(
            id="custom",
            name=strategy.get("name", "自定义"),
            conditions=conditions,
            universe=strategy.get("universe", "all"),
            custom_stocks=strategy.get("custom_stocks", []),
            stop_loss_pct=strategy.get("stop_loss_pct", 8.0),
            take_profit_pct=strategy.get("take_profit_pct", 20.0),
        )
        results = screen_stocks(s)
        return {
            "data": [r.dict() for r in results],
            "count": len(results),
        }
    except Exception as e:
        logger.error(f"自定义选股失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/cache/{strategy_id}")
async def clear_cache(strategy_id: str):
    """清除指定策略的选股缓存"""
    _screen_cache.pop(strategy_id, None)
    return {"success": True, "message": "缓存已清除"}
