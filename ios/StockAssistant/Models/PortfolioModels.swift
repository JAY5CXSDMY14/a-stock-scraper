import Foundation

// MARK: - 持仓
struct Position: Codable, Identifiable {
    var id: String { code }
    var code: String
    var name: String
    var shares: Int
    var cost_price: Double
    var entry_date: String
    var strategy_id: String?
    var notes: String?

    var costValue: Double { Double(shares) * cost_price }
}

// MARK: - 持仓 + 盈亏
struct PositionWithProfit: Codable, Identifiable {
    var id: String { position.code }
    let position: Position
    let current_price: Double
    let current_value: Double
    let cost_value: Double
    let profit_amount: Double
    let profit_pct: Double
    let today_change_pct: Double
    let suggestion: String
    let suggestion_detail: String

    var isProfit: Bool { profit_amount >= 0 }
    var profitText: String {
        let sign = profit_amount >= 0 ? "+" : ""
        return "\(sign)\(String(format: "%.0f", profit_amount))元 (\(sign)\(String(format: "%.2f", profit_pct))%)"
    }
    var todayChangeText: String {
        let sign = today_change_pct >= 0 ? "+" : ""
        return "\(sign)\(String(format: "%.2f", today_change_pct))%"
    }
}

// MARK: - 持仓汇总
struct PortfolioSummary: Codable {
    let total_cost: Double
    let total_value: Double
    let total_profit_amount: Double
    let total_profit_pct: Double
    let today_profit_amount: Double
    let today_profit_pct: Double
    let positions: [PositionWithProfit]

    var isProfit: Bool { total_profit_amount >= 0 }
    var isTodayUp: Bool { today_profit_amount >= 0 }
}

// MARK: - 自选股
struct WatchItem: Codable, Identifiable {
    var id: String { code }
    let code: String
    let name: String
    let price: Double
    let change_pct: Double
    let volume_ratio: Double
    let turnover_rate: Double
    let industry: String
    let notes: String
    let added_date: String
    let suggestion: String

    var isUp: Bool { change_pct >= 0 }
    var changeText: String {
        let sign = change_pct >= 0 ? "+" : ""
        return "\(sign)\(String(format: "%.2f", change_pct))%"
    }

    // 解码时容忍缺失字段
    enum CodingKeys: String, CodingKey {
        case code, name, price, change_pct, volume_ratio, turnover_rate, industry, notes, added_date, suggestion
    }
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        code = try c.decode(String.self, forKey: .code)
        name = (try? c.decode(String.self, forKey: .name)) ?? code
        price = (try? c.decode(Double.self, forKey: .price)) ?? 0
        change_pct = (try? c.decode(Double.self, forKey: .change_pct)) ?? 0
        volume_ratio = (try? c.decode(Double.self, forKey: .volume_ratio)) ?? 1
        turnover_rate = (try? c.decode(Double.self, forKey: .turnover_rate)) ?? 0
        industry = (try? c.decode(String.self, forKey: .industry)) ?? ""
        notes = (try? c.decode(String.self, forKey: .notes)) ?? ""
        added_date = (try? c.decode(String.self, forKey: .added_date)) ?? ""
        suggestion = (try? c.decode(String.self, forKey: .suggestion)) ?? "建议观望"
    }
}
