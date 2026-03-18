import Foundation

// MARK: - 通用响应包装
struct APIResponse<T: Codable>: Codable {
    let data: T?
    let error: String?
    let count: Int?
    let cached: Bool?
    let strategy_name: String?
}

enum APIError: LocalizedError {
    case invalidURL
    case networkError(Error)
    case decodingError(Error)
    case serverError(String)
    case noData

    var errorDescription: String? {
        switch self {
        case .invalidURL: return "无效的URL"
        case .networkError(let e): return "网络错误: \(e.localizedDescription)"
        case .decodingError(let e): return "数据解析失败: \(e.localizedDescription)"
        case .serverError(let msg): return "服务器错误: \(msg)"
        case .noData: return "无数据"
        }
    }
}

// MARK: - API Service
actor APIService {
    static let shared = APIService()

    private let session: URLSession = {
        let config = URLSessionConfiguration.default
        config.timeoutIntervalForRequest = 30
        return URLSession(configuration: config)
    }()

    private func request<T: Codable>(_ path: String, method: String = "GET", body: [String: Any]? = nil) async throws -> T {
        guard let url = URL(string: "\(Config.apiURL)\(path)") else {
            throw APIError.invalidURL
        }
        var req = URLRequest(url: url)
        req.httpMethod = method
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let body {
            req.httpBody = try? JSONSerialization.data(withJSONObject: body)
        }

        let (data, response) = try await session.data(for: req)

        if let httpResponse = response as? HTTPURLResponse, httpResponse.statusCode >= 400 {
            let msg = String(data: data, encoding: .utf8) ?? "未知错误"
            throw APIError.serverError(msg)
        }

        do {
            return try JSONDecoder().decode(T.self, from: data)
        } catch {
            throw APIError.decodingError(error)
        }
    }

    private func requestArray<T: Codable>(_ path: String) async throws -> [T] {
        let wrapper: APIResponse<[T]> = try await request(path)
        return wrapper.data ?? []
    }

    // MARK: - 市场行情

    func fetchIndices() async throws -> [MarketIndex] {
        return try await requestArray("/market/indices")
    }

    func fetchMarketOverview() async throws -> MarketOverview {
        let wrapper: APIResponse<MarketOverview> = try await request("/market/overview")
        guard let data = wrapper.data else { throw APIError.noData }
        return data
    }

    func fetchTopGainers(limit: Int = 20) async throws -> [StockQuote] {
        return try await requestArray("/market/top_gainers?limit=\(limit)")
    }

    func fetchTopLosers(limit: Int = 20) async throws -> [StockQuote] {
        return try await requestArray("/market/top_losers?limit=\(limit)")
    }

    func fetchTopVolume(limit: Int = 20) async throws -> [StockQuote] {
        return try await requestArray("/market/top_volume?limit=\(limit)")
    }

    // MARK: - 股票

    func searchStocks(query: String) async throws -> [StockQuote] {
        let encoded = query.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? query
        return try await requestArray("/stocks/search?q=\(encoded)")
    }

    func fetchStockDetail(code: String) async throws -> StockDetail {
        let wrapper: APIResponse<StockDetail> = try await request("/stocks/\(code)/detail")
        // 直接解码（该接口返回的不是 data: 包装）
        // 尝试直接解码
        if let data = wrapper.data { return data }
        // 回退：直接解码
        guard let url = URL(string: "\(Config.apiURL)/stocks/\(code)/detail") else {
            throw APIError.invalidURL
        }
        let (rawData, _) = try await session.data(from: url)
        do {
            return try JSONDecoder().decode(StockDetail.self, from: rawData)
        } catch {
            throw APIError.decodingError(error)
        }
    }

    func fetchKLine(code: String, days: Int = 120) async throws -> [KLineBar] {
        return try await requestArray("/stocks/\(code)/kline?days=\(days)")
    }

    // MARK: - 选股

    func runScreener(strategyId: String, useCache: Bool = true) async throws -> ([ScreenResult], String?) {
        guard let url = URL(string: "\(Config.apiURL)/screener/run/\(strategyId)?use_cache=\(useCache)") else {
            throw APIError.invalidURL
        }
        let (data, _) = try await session.data(from: url)

        struct ScreenResponse: Codable {
            let data: [ScreenResult]?
            let count: Int?
            let cached: Bool?
            let strategy_name: String?
        }
        let resp = try JSONDecoder().decode(ScreenResponse.self, from: data)
        return (resp.data ?? [], resp.strategy_name)
    }

    // MARK: - 持仓

    func fetchPortfolioSummary() async throws -> PortfolioSummary {
        guard let url = URL(string: "\(Config.apiURL)/portfolio/summary") else {
            throw APIError.invalidURL
        }
        let (data, _) = try await session.data(from: url)
        return try JSONDecoder().decode(PortfolioSummary.self, from: data)
    }

    func addPosition(_ position: [String: Any]) async throws {
        let _: [String: String] = try await request("/portfolio/position", method: "POST", body: position)
    }

    func deletePosition(code: String) async throws {
        guard let url = URL(string: "\(Config.apiURL)/portfolio/position/\(code)") else {
            throw APIError.invalidURL
        }
        var req = URLRequest(url: url)
        req.httpMethod = "DELETE"
        _ = try await session.data(for: req)
    }

    // MARK: - 自选股

    func fetchWatchlist() async throws -> [WatchItem] {
        return try await requestArray("/watchlist")
    }

    func addToWatchlist(code: String, notes: String = "") async throws {
        let _: [String: String] = try await request("/watchlist/\(code)", method: "POST", body: ["notes": notes])
    }

    func removeFromWatchlist(code: String) async throws {
        guard let url = URL(string: "\(Config.apiURL)/watchlist/\(code)") else {
            throw APIError.invalidURL
        }
        var req = URLRequest(url: url)
        req.httpMethod = "DELETE"
        _ = try await session.data(for: req)
    }

    // MARK: - 策略

    func fetchStrategies() async throws -> [Strategy] {
        return try await requestArray("/strategy")
    }

    func createStrategy(_ strategy: [String: Any]) async throws -> Strategy {
        struct StrategyResponse: Codable {
            let success: Bool?
            let data: Strategy?
        }
        let resp: StrategyResponse = try await request("/strategy", method: "POST", body: strategy)
        guard let s = resp.data else { throw APIError.noData }
        return s
    }

    func updateStrategy(id: String, update: [String: Any]) async throws {
        let _: [String: String] = try await request("/strategy/\(id)", method: "PUT", body: update)
    }

    func deleteStrategy(id: String) async throws {
        guard let url = URL(string: "\(Config.apiURL)/strategy/\(id)") else {
            throw APIError.invalidURL
        }
        var req = URLRequest(url: url)
        req.httpMethod = "DELETE"
        _ = try await session.data(for: req)
    }

    // MARK: - 连通性测试

    func ping() async -> Bool {
        guard let url = URL(string: "\(Config.baseURL)/health") else { return false }
        do {
            let (_, resp) = try await session.data(from: url)
            return (resp as? HTTPURLResponse)?.statusCode == 200
        } catch {
            return false
        }
    }
}
