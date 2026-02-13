#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股数据爬虫 - 实时分析
基于Baostock开源库
"""

import baostock as bs
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import argparse
import json
import sys

# 登录Baostock
def login():
    """登录数据接口"""
    lg = bs.login()
    if lg.error_code != '0':
        print(f"❌ 登录失败: {lg.error_msg}")
        return False
    print(f"✅ 已登录 Baostock")
    return True

def logout():
    """登出"""
    bs.logout()

def get_index():
    """获取大盘指数"""
    rs = bs.query_history_k_data_plus(
        "sh.000001",
        "date,code,open,high,low,close,volume,amount",
        start_date=datetime.now().strftime('%Y-%m-%d'),
        end_date=datetime.now().strftime('%Y-%m-%d'),
        frequency="d",
        adjustflag="3"
    )
    
    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())
    
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        return df
    return None

def get_stock_price(stock_code):
    """获取个股实时价格"""
    # 添加交易所后缀
    if stock_code.startswith('6'):
        code = f"sh.{stock_code}"
    else:
        code = f"sz.{stock_code}"
    
    rs = bs.query_history_k_data_plus(
        code,
        "date,code,open,high,low,close,volume,amount,turn,pctChg",
        start_date=datetime.now().strftime('%Y-%m-%d'),
        end_date=datetime.now().strftime('%Y-%m-%d'),
        frequency="d",
        adjustflag="3"
    )
    
    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())
    
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        return df
    return None

def get_kline(stock_code, days=30):
    """获取K线数据"""
    if stock_code.startswith('6'):
        code = f"sh.{stock_code}"
    else:
        code = f"sz.{stock_code}"
    
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    
    rs = bs.query_history_k_data_plus(
        code,
        "date,open,high,low,close,volume,amount,pctChg",
        start_date=start_date,
        end_date=datetime.now().strftime('%Y-%m-%d'),
        frequency="d",
        adjustflag="3"
    )
    
    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())
    
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        return df
    return None

def calculate_ma(df, periods=[5, 10, 20]):
    """计算移动平均线"""
    for period in periods:
        df[f'MA{period}'] = df['close'].rolling(window=period).mean()
    return df

def calculate_macd(df):
    """计算MACD指标"""
    exp1 = df['close'].ewm(span=12, adjust=False).mean()
    exp2 = df['close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['Histogram'] = df['MACD'] - df['Signal']
    return df

def calculate_rsi(df, period=14):
    """计算RSI指标"""
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

def analyze_stock(stock_code):
    """综合分析个股"""
    print(f"\n📊 分析股票: {stock_code}")
    print("=" * 50)
    
    # 获取K线数据
    df = get_kline(stock_code, days=30)
    if df is None or df.empty:
        print(f"❌ 无法获取 {stock_code} 的数据")
        return
    
    # 转换数值类型
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # 计算技术指标
    df = calculate_ma(df)
    df = calculate_macd(df)
    df = calculate_rsi(df)
    
    # 获取最新数据
    latest = df.iloc[-1]
    
    print(f"\n💰 当前价格: ¥{latest['close']}")
    print(f"📈 涨跌幅: {latest.get('pctChg', 'N/A')}%")
    
    print(f"\n📊 均线分析:")
    print(f"  MA5:  ¥{latest.get('MA5', 'N/A'):.2f}" if pd.notna(latest.get('MA5')) else "  MA5: N/A")
    print(f"  MA10: ¥{latest.get('MA10', 'N/A'):.2f}" if pd.notna(latest.get('MA10')) else "  MA10: N/A")
    print(f"  MA20: ¥{latest.get('MA20', 'N/A'):.2f}" if pd.notna(latest.get('MA20')) else "  MA20: N/A")
    
    print(f"\n📉 MACD指标:")
    print(f"  MACD: {latest.get('MACD', 'N/A'):.4f}" if pd.notna(latest.get('MACD')) else "  MACD: N/A")
    print(f"  Signal: {latest.get('Signal', 'N/A'):.4f}" if pd.notna(latest.get('Signal')) else "  Signal: N/A")
    print(f"  Histogram: {latest.get('Histogram', 'N/A'):.4f}" if pd.notna(latest.get('Histogram')) else "  Histogram: N/A")
    
    # RSI分析
    rsi = latest.get('RSI', 0)
    if pd.notna(rsi):
        if rsi > 70:
            rsi_signal = "⚠️ 超买区域"
        elif rsi < 30:
            rsi_signal = "⚠️ 超卖区域"
        else:
            rsi_signal = "✅ 正常区域"
        print(f"\n🎯 RSI(14): {rsi:.2f} {rsi_signal}")
    
    # 简单建议
    print(f"\n💡 建议:")
    if pd.notna(latest.get('MACD')) and pd.notna(latest.get('Signal')):
        if latest['MACD'] > latest['Signal']:
            print("  - MACD金叉，短期看多")
        else:
            print("  - MACD死叉，短期看空")
    
    if pd.notna(rsi):
        if rsi > 70:
            print("  - RSI超买，注意风险")
        elif rsi < 30:
            print("  - RSI超卖，可能反弹")

def monitor_stocks(stocks):
    """监控多只股票"""
    print(f"\n🔍 监控股票: {', '.join(stocks)}")
    print("=" * 50)
    
    results = []
    for stock in stocks:
        df = get_stock_price(stock)
        if df is not None and not df.empty:
            latest = df.iloc[-1]
            results.append({
                'code': stock,
                'close': float(latest['close']),
                'pctChg': float(latest.get('pctChg', 0))
            })
    
    # 按涨跌幅排序
    results.sort(key=lambda x: x['pctChg'], reverse=True)
    
    print(f"\n📊 监控结果:")
    for r in results:
        emoji = "🟢" if r['pctChg'] > 0 else "🔴"
        print(f"  {emoji} {r['code']}: ¥{r['close']:.2f} ({r['pctChg']:+.2f}%)")

def main():
    parser = argparse.ArgumentParser(description='A股数据爬虫')
    parser.add_argument('--index', action='store_true', help='获取大盘指数')
    parser.add_argument('--stock', type=str, help='获取个股行情')
    parser.add_argument('--kline', type=str, help='获取K线数据')
    parser.add_argument('--days', type=int, default=30, help='K线天数')
    parser.add_argument('--analyze', type=str, help='综合分析个股')
    parser.add_argument('--monitor', action='store_true', help='启动监控模式')
    parser.add_argument('--stocks', type=str, help='监控的股票列表(逗号分隔)')
    
    args = parser.parse_args()
    
    if not login():
        sys.exit(1)
    
    try:
        if args.index:
            df = get_index()
            if df is not None:
                print(f"\n📈 大盘指数:")
                print(df.to_string(index=False))
        
        elif args.stock:
            df = get_stock_price(args.stock)
            if df is not None:
                print(f"\n📊 {args.stock} 行情:")
                print(df.to_string(index=False))
        
        elif args.kline:
            df = get_kline(args.kline, args.days)
            if df is not None:
                print(f"\n📈 {args.kline} K线({args.days}天):")
                print(df.to_string(index=False))
        
        elif args.analyze:
            analyze_stock(args.analyze)
        
        elif args.monitor:
            # 默认监控列表
            stocks = args.stocks.split(',') if args.stocks else ['600519', '000858', '601318']
            monitor_stocks(stocks)
        
        else:
            parser.print_help()
    
    finally:
        logout()

if __name__ == '__main__':
    main()
