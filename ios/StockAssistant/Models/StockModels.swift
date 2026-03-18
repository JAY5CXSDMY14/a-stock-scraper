import Foundation

// MARK: - 股票行情
struct StockQuote: Codable, Identifiable {
    var id: String { code }
    let code: String
    let name: String
    let price: Double
    let change_pct: Double
    let change_amount: Double
    let volume: Double
    let turnover: Double
    let amplitude: Double
    let turnover_rate: Double
    let volume_ratio: Double
    let high: Double
    let low: Double
    let open: Double
    let prev_close: Double
    let total_market_cap: Double
    let float_market_cap: Double
    let pb_ratio: Double
    let industry: String
    let exchange: String

    var isUp: Bool { change_pct >= 0 }
    var changeText: String {
        let sign = change_pct >= 0 ? "+" : ""
        return "\(sign)\(String(format: "%.2f", change_pct))%"
    }
    var priceText: String { String(format: "%.2f", price) }
    var marketCapText: String {
        let cap = float_market_cap / 1e8
        if cap > 1000 { return String(format: "%.0f亿", cap) }
        return String(format: "%.1f亿", cap)
    }
}

// MARK: - K线
struct KLineBar: Codable, Identifiable {
    var id: String { date }
    let date: String
    let open: Double
    let close: Double
    let high: Double
    let low: Double
    let volume: Double
    let turnover: Double
    let change_pct: Double
    let turnover_rate: Double

    var isUp: Bool { close >= open }
}

// MARK: - 技术指标
struct TechnicalIndicators: Codable {
    var ma5: Double?
    var ma10: Double?
    var ma20: Double?
    var ma60: Double?
    var macd_dif: Double?
    var macd_dea: Double?
    var macd_hist: Double?
    var macd_golden_cross: Bool?
    var macd_death_cross: Bool?
    var macd_above_zero: Bool?
    var rsi6: Double?
    var rsi12: Double?
    var rsi24: Double?
    var kdj_k: Double?
    var kdj_d: Double?
    var kdj_j: Double?
    var boll_upper: Double?
    var boll_mid: Double?
    var boll_lower: Double?
    var boll_position: Double?
    var break_high_20: Bool?
}

// MARK: - 交易信号
struct TradeSignal: Codable, Identifiable {
    var id: UUID { UUID() }
    let type: String     // "buy" / "sell" / "watch"
    let reason: String
    let strength: Int

    var color: String {
        switch type {
        case "buy": return "green"
        case "sell": return "red"
        default: return "orange"
        }
    }
}

// MARK: - 股票详情
struct StockDetail: Codable {
    let quote: StockQuote
    let klines: [KLineBar]
    let indicators: TechnicalIndicators
    let signals: [TradeSignal]
    let suggestion: String
    let suggestion_detail: String
}

// MARK: - 选股结果
struct ScreenResult: Codable, Identifiable {
    var id: String { code }
    let code: String
    let name: String
    let price: Double
    let change_pct: Double
    let volume_ratio: Double
    let turnover_rate: Double
    let industry: String
    let match_score: Int
    let matched_conditions: [String]
    let signals: [String]
    let suggestion: String

    var isUp: Bool { change_pct >= 0 }
    var changeText: String {
        let sign = change_pct >= 0 ? "+" : ""
        return "\(sign)\(String(format: "%.2f", change_pct))%"
    }
}

// MARK: - 市场指数
struct MarketIndex: Codable, Identifiable {
    var id: String { name }
    let name: String
    let price: Double
    let change_pct: Double
    let change_amount: Double
    let high: Double
    let low: Double
    let open: Double
    let volume: Double

    var isUp: Bool { change_pct >= 0 }
    var changeText: String {
        let sign = change_pct >= 0 ? "+" : ""
        return "\(sign)\(String(format: "%.2f", change_pct))%"
    }
    var priceText: String { String(format: "%.2f", price) }
}

// MARK: - 市场概况
struct MarketOverview: Codable {
    let total: Int
    let up_count: Int
    let down_count: Int
    let flat_count: Int
    let limit_up: Int
    let limit_down: Int
    let avg_change_pct: Double
    let total_turnover: Double
}
