"""
JSON文件存储服务
数据存储在 backend/data/ 目录下
"""
import json
import os
from typing import Any, Dict
import logging

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

PORTFOLIO_FILE = os.path.join(DATA_DIR, "portfolio.json")
WATCHLIST_FILE = os.path.join(DATA_DIR, "watchlist.json")
STRATEGIES_FILE = os.path.join(DATA_DIR, "strategies.json")


def _load(filepath: str, default: Any) -> Any:
    if not os.path.exists(filepath):
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"读取文件失败 {filepath}: {e}")
        return default


def _save(filepath: str, data: Any) -> bool:
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"保存文件失败 {filepath}: {e}")
        return False


# ── 持仓 ───────────────────────────────────────────────────

def load_portfolio() -> Dict:
    return _load(PORTFOLIO_FILE, {"positions": [], "cash": 0.0})


def save_portfolio(data: Dict) -> bool:
    return _save(PORTFOLIO_FILE, data)


# ── 自选股 ─────────────────────────────────────────────────

def load_watchlist() -> list:
    return _load(WATCHLIST_FILE, [])


def save_watchlist(data: list) -> bool:
    return _save(WATCHLIST_FILE, data)


# ── 策略 ───────────────────────────────────────────────────

def load_strategies() -> list:
    return _load(STRATEGIES_FILE, _default_strategies())


def save_strategies(data: list) -> bool:
    return _save(STRATEGIES_FILE, data)


def _default_strategies() -> list:
    """预置策略（含用户提供的砖型图+B1公式）"""
    return [
        {
            "id": "demo_volume_ma",
            "name": "量价突破策略",
            "description": "量比放大 + 价格站上MA20，寻找趋势启动机会",
            "tdx_code": "CLOSE>MA(CLOSE,20) AND VOLUME>MA(VOLUME,5)*1.5 AND CLOSE>REF(CLOSE,1)*1.01",
            "conditions": [
                {
                    "condition_type": "volume_ratio",
                    "operator": ">",
                    "value": 1.5,
                    "value2": 0,
                    "period": 14,
                    "period2": 26,
                    "string_value": "",
                    "description": "量比 > 1.5"
                },
                {
                    "condition_type": "price_change_pct",
                    "operator": ">",
                    "value": 1.0,
                    "value2": 0,
                    "period": 14,
                    "period2": 26,
                    "string_value": "",
                    "description": "涨幅 > 1%"
                },
                {
                    "condition_type": "price_vs_ma",
                    "operator": ">",
                    "value": 0,
                    "value2": 0,
                    "period": 20,
                    "period2": 26,
                    "string_value": "",
                    "description": "价格 > MA20"
                }
            ],
            "universe": "all",
            "custom_stocks": [],
            "stop_loss_pct": 8.0,
            "take_profit_pct": 20.0,
            "is_active": True,
            "created_at": "2026-01-01",
            "updated_at": "2026-01-01"
        },
        {
            "id": "demo_macd_golden",
            "name": "MACD金叉策略",
            "description": "MACD金叉 + RSI未超买，捕捉趋势反转",
            "tdx_code": "CROSS(DIF,DEA) AND RSI(CLOSE,14)<70",
            "conditions": [
                {
                    "condition_type": "macd_cross",
                    "operator": "cross_up",
                    "value": 0,
                    "value2": 0,
                    "period": 12,
                    "period2": 26,
                    "string_value": "",
                    "description": "MACD金叉"
                },
                {
                    "condition_type": "rsi",
                    "operator": "<",
                    "value": 70,
                    "value2": 0,
                    "period": 14,
                    "period2": 26,
                    "string_value": "",
                    "description": "RSI < 70（未超买）"
                }
            ],
            "universe": "all",
            "custom_stocks": [],
            "stop_loss_pct": 8.0,
            "take_profit_pct": 25.0,
            "is_active": True,
            "created_at": "2026-01-01",
            "updated_at": "2026-01-01"
        },
        {
            "id": "demo_breakout",
            "name": "20日突破策略",
            "description": "股价突破20日最高点，量比>1.5，换手率活跃",
            "tdx_code": "CLOSE>HHV(CLOSE,20) AND VOLUME>MA(VOLUME,5)*1.5",
            "conditions": [
                {
                    "condition_type": "price_breakout",
                    "operator": ">",
                    "value": 0,
                    "value2": 0,
                    "period": 20,
                    "period2": 26,
                    "string_value": "",
                    "description": "突破20日高点"
                },
                {
                    "condition_type": "volume_ratio",
                    "operator": ">",
                    "value": 1.5,
                    "value2": 0,
                    "period": 14,
                    "period2": 26,
                    "string_value": "",
                    "description": "量比 > 1.5"
                },
                {
                    "condition_type": "turnover_rate",
                    "operator": ">",
                    "value": 3.0,
                    "value2": 0,
                    "period": 14,
                    "period2": 26,
                    "string_value": "",
                    "description": "换手率 > 3%"
                }
            ],
            "universe": "all",
            "custom_stocks": [],
            "stop_loss_pct": 7.0,
            "take_profit_pct": 20.0,
            "is_active": True,
            "created_at": "2026-01-01",
            "updated_at": "2026-01-01"
        },
        {
            "id": "zhuanxing_b1_loose",
            "name": "砖型图+B1（宽松版）",
            "description": "砖型图绿转红+满足2/3 AND KDJ J值低于历史均值底部（B1宽松）",
            "tdx_code": (
                "VAR1A:=(HHV(HIGH,4)-CLOSE)/(HHV(HIGH,4)-LLV(LOW,4))*100-90;\n"
                "VAR2A:=SMA(VAR1A,4,1)+100;\n"
                "VAR3A:=(CLOSE-LLV(LOW,4))/(HHV(HIGH,4)-LLV(LOW,4))*100;\n"
                "VAR4A:=SMA(VAR3A,6,1);\n"
                "VAR5A:=SMA(VAR4A,6,1)+100;\n"
                "VAR6A:=VAR5A-VAR2A;\n"
                "砖型图:=IF(VAR6A>4,VAR6A-4,0);\n"
                "绿转红:=REF(砖型图,1)<砖型图 AND REF(砖型图,1)>0;\n"
                "满足2_3:=砖型图 > REF(砖型图,1) * (2/3);\n"
                "砖型图买入:=绿转红 AND 满足2_3;\n"
                "RSV:=(CLOSE-LLV(LOW,9))/(HHV(HIGH,9)-LLV(LOW,9))*100;\n"
                "K:=SMA(RSV,3,1);\nD:=SMA(K,3,1);\nJ:=3*K-2*D;\n"
                "J拐点:=J<REF(J,1) AND J<REFX(J,1) AND J<55 AND J<D AND J<K AND K<D;\n"
                "IS_B1:=J<=MIN_J;\n"
                "选股:砖型图买入 AND IS_B1;"
            ),
            "conditions": [
                {
                    "condition_type": "custom_zhuanxing_b1",
                    "operator": "==",
                    "value": 1,
                    "value2": 0,
                    "period": 120,
                    "period2": 0,
                    "string_value": "",
                    "description": "砖型图买入 AND B1宽松"
                }
            ],
            "universe": "all",
            "custom_stocks": [],
            "stop_loss_pct": 8.0,
            "take_profit_pct": 20.0,
            "is_active": True,
            "created_at": "2026-01-01",
            "updated_at": "2026-01-01"
        },
        {
            "id": "strict_b1",
            "name": "严格B1（量价过滤）",
            "description": "J<=13 + 倍量柱/关键K线 + 阴阳量过滤 + 无高位放量阴线，全方位过滤",
            "tdx_code": (
                "DEN:=HHV(H,9)-LLV(L,9);\n"
                "RSV:=IF(DEN=0,50,(C-LLV(L,9))/DEN*100);\n"
                "K:=SMA(RSV,3,1);D:=SMA(K,3,1);J:=3*K-2*D;\n"
                "J_OK:=J<=13;\n"
                "REAL_YANG:=C>O AND NOT(C<REF(C,1));\n"
                "REAL_YIN :=C<O AND NOT(C>REF(C,1));\n"
                "YANGYIN_OK:=(VOL_YANG21>1.5*VOL_YIN21) OR (VOL_YANG14>1.5*VOL_YIN14);\n"
                "LQ:=MA(AMOUNT,28)/100000000>=0.005;\n"
                "MVOK:=MV>=50;\n"
                "GOOD28:=COUNT(TOP15O AND FD15,28)=0;\n"
                "MAX28_OK:=COUNT(VOL=MAXVOL28 AND REAL_YIN,28)=0;\n"
                "PLRY_CNT:=COUNT(PLRY,28)>=3;\n"
                "TRIGGER:= PLRY_CNT OR (BD AND BIGV AND POSOK);\n"
                "XG:= TRIGGER AND J_OK AND LQ AND MVOK AND GOOD28 AND MAX28_OK AND YANGYIN_OK;"
            ),
            "conditions": [
                {
                    "condition_type": "custom_strict_b1",
                    "operator": "==",
                    "value": 1,
                    "value2": 0,
                    "period": 120,
                    "period2": 0,
                    "string_value": "",
                    "description": "严格B1全条件"
                }
            ],
            "universe": "all",
            "custom_stocks": [],
            "stop_loss_pct": 8.0,
            "take_profit_pct": 25.0,
            "is_active": True,
            "created_at": "2026-01-01",
            "updated_at": "2026-01-01"
        }
    ]
