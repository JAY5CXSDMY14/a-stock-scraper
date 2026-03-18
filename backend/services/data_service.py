"""
A股数据服务 - 使用东方财富API获取实时行情数据
"""
import requests
import pandas as pd
import numpy as np
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import time
import logging

logger = logging.getLogger(__name__)

# 东方财富API基础URL
EASTMONEY_LIST_URL = "http://push2.eastmoney.com/api/qt/clist/get"
EASTMONEY_KLINE_URL = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
EASTMONEY_QUOTE_URL = "http://push2.eastmoney.com/api/qt/stock/get"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://quote.eastmoney.com/",
}

# 缓存
_market_cache: Dict = {"data": None, "timestamp": 0}
CACHE_TTL = 300  # 5分钟缓存


def _get_secid(code: str) -> str:
    """将股票代码转换为东方财富secid格式"""
    if code.startswith("6"):
        return f"1.{code}"
    elif code.startswith("0") or code.startswith("3"):
        return f"0.{code}"
    elif code.startswith("sh"):
        return f"1.{code[2:]}"
    elif code.startswith("sz"):
        return f"0.{code[2:]}"
    return f"1.{code}"


def _get_exchange(code: str) -> str:
    if code.startswith("6"):
        return "sh"
    return "sz"


def fetch_all_a_stocks(use_cache: bool = True) -> List[Dict]:
    """
    获取全部A股实时行情数据（约5000支股票）
    字段: code, name, price, change_pct, change_amount, volume, turnover,
          amplitude, turnover_rate, volume_ratio, high, low, open, prev_close,
          total_market_cap, float_market_cap, pb_ratio, industry, exchange
    """
    global _market_cache
    now = time.time()
    if use_cache and _market_cache["data"] and (now - _market_cache["timestamp"]) < CACHE_TTL:
        return _market_cache["data"]

    stocks = []
    # 分批获取：沪市主板+深市主板+创业板+科创板
    markets = [
        "m:1+t:2,m:1+t:23",   # 沪市主板
        "m:0+t:6,m:0+t:13",   # 深市主板+中小板
        "m:0+t:80",            # 创业板
        "m:1+t:23",            # 科创板
    ]
    fields = "f2,f3,f4,f5,f6,f7,f8,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f100"

    seen_codes = set()
    for fs in markets:
        try:
            params = {
                "pn": 1, "pz": 3000, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426281",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": fs,
                "fields": fields,
                "_": int(time.time() * 1000),
            }
            resp = requests.get(EASTMONEY_LIST_URL, params=params, headers=HEADERS, timeout=15)
            data = resp.json()
            diff = data.get("data", {}).get("diff", [])
            for item in diff:
                code = str(item.get("f12", "")).zfill(6)
                if not code or code in seen_codes:
                    continue
                seen_codes.add(code)
                exchange_id = item.get("f13", 0)
                exchange = "sh" if exchange_id == 1 else "sz"

                def safe_float(v, default=0.0):
                    try:
                        f = float(v)
                        return f if f != "-" and not np.isnan(f) else default
                    except (TypeError, ValueError):
                        return default

                stocks.append({
                    "code": code,
                    "name": str(item.get("f14", "")),
                    "price": safe_float(item.get("f2")),
                    "change_pct": safe_float(item.get("f3")),
                    "change_amount": safe_float(item.get("f4")),
                    "volume": safe_float(item.get("f5")),
                    "turnover": safe_float(item.get("f6")),
                    "amplitude": safe_float(item.get("f7")),
                    "turnover_rate": safe_float(item.get("f8")),
                    "volume_ratio": safe_float(item.get("f10")),
                    "high": safe_float(item.get("f15")),
                    "low": safe_float(item.get("f16")),
                    "open": safe_float(item.get("f17")),
                    "prev_close": safe_float(item.get("f18")),
                    "total_market_cap": safe_float(item.get("f20")),
                    "float_market_cap": safe_float(item.get("f21")),
                    "pb_ratio": safe_float(item.get("f23")),
                    "industry": str(item.get("f100", "")),
                    "exchange": exchange,
                })
        except Exception as e:
            logger.error(f"获取市场数据失败 ({fs}): {e}")

    if stocks:
        _market_cache = {"data": stocks, "timestamp": now}
    return stocks


def fetch_stock_quote(code: str) -> Optional[Dict]:
    """获取单支股票实时行情"""
    secid = _get_secid(code)
    fields = "f43,f57,f58,f169,f170,f46,f44,f51,f168,f47,f48,f50,f60,f45,f52,f55,f59,f163,f116,f117,f100"
    try:
        params = {
            "secid": secid,
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fields": fields,
            "invt": 2, "fltt": 2,
            "_": int(time.time() * 1000),
        }
        resp = requests.get(EASTMONEY_QUOTE_URL, params=params, headers=HEADERS, timeout=10)
        data = resp.json().get("data", {})
        if not data:
            return None

        def safe_float(v, default=0.0):
            try:
                f = float(v)
                return f if not np.isnan(f) else default
            except (TypeError, ValueError):
                return default

        return {
            "code": code,
            "name": str(data.get("f57", "")),
            "price": safe_float(data.get("f43")),
            "prev_close": safe_float(data.get("f60")),
            "open": safe_float(data.get("f46")),
            "high": safe_float(data.get("f44")),
            "low": safe_float(data.get("f45")),
            "volume": safe_float(data.get("f47")),
            "turnover": safe_float(data.get("f48")),
            "change_pct": safe_float(data.get("f170")),
            "change_amount": safe_float(data.get("f169")),
            "turnover_rate": safe_float(data.get("f168")),
            "volume_ratio": safe_float(data.get("f50")),
            "amplitude": safe_float(data.get("f163")),
            "total_market_cap": safe_float(data.get("f116")),
            "float_market_cap": safe_float(data.get("f117")),
            "pb_ratio": 0.0,
            "industry": str(data.get("f100", "")),
            "exchange": _get_exchange(code),
        }
    except Exception as e:
        logger.error(f"获取股票行情失败 ({code}): {e}")
        return None


def fetch_kline(code: str, days: int = 120, adjust: str = "qfq") -> pd.DataFrame:
    """
    获取K线数据（前复权）
    返回DataFrame，列：date, open, close, high, low, volume, turnover, change_pct, turnover_rate
    """
    secid = _get_secid(code)
    fqt = 1 if adjust == "qfq" else (2 if adjust == "hfq" else 0)
    try:
        params = {
            "secid": secid,
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": 101,   # 日线
            "fqt": fqt,
            "end": "20500101",
            "lmt": days,
            "_": int(time.time() * 1000),
        }
        resp = requests.get(EASTMONEY_KLINE_URL, params=params, headers=HEADERS, timeout=15)
        klines_raw = resp.json().get("data", {}).get("klines", [])
        if not klines_raw:
            return pd.DataFrame()

        records = []
        for bar in klines_raw:
            parts = bar.split(",")
            if len(parts) < 11:
                continue
            try:
                records.append({
                    "date": parts[0],
                    "open": float(parts[1]),
                    "close": float(parts[2]),
                    "high": float(parts[3]),
                    "low": float(parts[4]),
                    "volume": float(parts[5]),
                    "turnover": float(parts[6]),
                    "amplitude": float(parts[7]),
                    "change_pct": float(parts[8]),
                    "change_amount": float(parts[9]),
                    "turnover_rate": float(parts[10]),
                })
            except (ValueError, IndexError):
                continue

        df = pd.DataFrame(records)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)
        return df
    except Exception as e:
        logger.error(f"获取K线数据失败 ({code}): {e}")
        return pd.DataFrame()


def fetch_market_indices() -> List[Dict]:
    """获取主要指数行情"""
    indices = [
        {"secid": "1.000001", "name": "上证指数"},
        {"secid": "0.399001", "name": "深证成指"},
        {"secid": "0.399006", "name": "创业板指"},
        {"secid": "1.000300", "name": "沪深300"},
        {"secid": "0.399905", "name": "中证500"},
        {"secid": "1.000016", "name": "上证50"},
    ]
    fields = "f43,f44,f45,f46,f47,f169,f170,f168"
    results = []
    for idx in indices:
        try:
            params = {
                "secid": idx["secid"],
                "ut": "bd1d9ddb04089700cf9c27f6f7426281",
                "fields": fields,
                "invt": 2, "fltt": 2,
                "_": int(time.time() * 1000),
            }
            resp = requests.get(EASTMONEY_QUOTE_URL, params=params, headers=HEADERS, timeout=8)
            data = resp.json().get("data", {})
            if data:
                results.append({
                    "name": idx["name"],
                    "price": float(data.get("f43", 0) or 0),
                    "change_pct": float(data.get("f170", 0) or 0),
                    "change_amount": float(data.get("f169", 0) or 0),
                    "high": float(data.get("f44", 0) or 0),
                    "low": float(data.get("f45", 0) or 0),
                    "open": float(data.get("f46", 0) or 0),
                    "volume": float(data.get("f47", 0) or 0),
                })
        except Exception as e:
            logger.error(f"获取指数失败 ({idx['name']}): {e}")
    return results
