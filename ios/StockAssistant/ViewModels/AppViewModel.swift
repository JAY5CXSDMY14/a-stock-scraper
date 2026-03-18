import SwiftUI
import Combine

// MARK: - 主市场ViewModel
@MainActor
class MarketViewModel: ObservableObject {
    @Published var indices: [MarketIndex] = []
    @Published var overview: MarketOverview?
    @Published var topGainers: [StockQuote] = []
    @Published var topLosers: [StockQuote] = []
    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var lastUpdated: Date?

    func load() async {
        isLoading = true
        errorMessage = nil
        do {
            async let indicesTask = APIService.shared.fetchIndices()
            async let overviewTask = APIService.shared.fetchMarketOverview()
            async let gainersTask = APIService.shared.fetchTopGainers(limit: 20)
            async let losersTask = APIService.shared.fetchTopLosers(limit: 20)

            (indices, overview, topGainers, topLosers) = try await (indicesTask, overviewTask, gainersTask, losersTask)
            lastUpdated = Date()
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }
}

// MARK: - 选股ViewModel
@MainActor
class ScreenerViewModel: ObservableObject {
    @Published var strategies: [Strategy] = []
    @Published var selectedStrategy: Strategy?
    @Published var results: [ScreenResult] = []
    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var lastUpdated: Date?
    @Published var strategyName: String?

    func loadStrategies() async {
        do {
            strategies = try await APIService.shared.fetchStrategies()
            if selectedStrategy == nil {
                selectedStrategy = strategies.first
            }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func runScreener(useCache: Bool = true) async {
        guard let strategy = selectedStrategy else { return }
        isLoading = true
        errorMessage = nil
        do {
            let (screenResults, name) = try await APIService.shared.runScreener(
                strategyId: strategy.id, useCache: useCache
            )
            results = screenResults
            strategyName = name
            lastUpdated = Date()
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func clearCacheAndRefresh() async {
        await runScreener(useCache: false)
    }
}

// MARK: - 持仓ViewModel
@MainActor
class PortfolioViewModel: ObservableObject {
    @Published var summary: PortfolioSummary?
    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var showAddPosition = false

    func load() async {
        isLoading = true
        errorMessage = nil
        do {
            summary = try await APIService.shared.fetchPortfolioSummary()
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func addPosition(code: String, name: String, shares: Int, costPrice: Double, entryDate: String, notes: String = "") async {
        let body: [String: Any] = [
            "code": code,
            "name": name,
            "shares": shares,
            "cost_price": costPrice,
            "entry_date": entryDate,
            "notes": notes,
        ]
        do {
            try await APIService.shared.addPosition(body)
            await load()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func deletePosition(code: String) async {
        do {
            try await APIService.shared.deletePosition(code: code)
            await load()
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

// MARK: - 自选股ViewModel
@MainActor
class WatchlistViewModel: ObservableObject {
    @Published var items: [WatchItem] = []
    @Published var isLoading = false
    @Published var errorMessage: String?

    func load() async {
        isLoading = true
        do {
            items = try await APIService.shared.fetchWatchlist()
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func addStock(code: String, notes: String = "") async {
        do {
            try await APIService.shared.addToWatchlist(code: code, notes: notes)
            await load()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func removeStock(code: String) async {
        do {
            try await APIService.shared.removeFromWatchlist(code: code)
            items.removeAll { $0.code == code }
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

// MARK: - 策略管理ViewModel
@MainActor
class StrategyViewModel: ObservableObject {
    @Published var strategies: [Strategy] = []
    @Published var isLoading = false
    @Published var errorMessage: String?

    func load() async {
        isLoading = true
        do {
            strategies = try await APIService.shared.fetchStrategies()
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func delete(id: String) async {
        do {
            try await APIService.shared.deleteStrategy(id: id)
            strategies.removeAll { $0.id == id }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func saveStrategy(_ strategy: Strategy) async {
        let conditionsData = strategy.conditions.map { c in
            [
                "condition_type": c.condition_type,
                "operator": c.operator_,
                "value": c.value,
                "value2": c.value2,
                "period": c.period,
                "period2": c.period2,
                "string_value": c.string_value,
                "description": c.description,
            ] as [String: Any]
        }
        let body: [String: Any] = [
            "id": strategy.id,
            "name": strategy.name,
            "description": strategy.description,
            "tdx_code": strategy.tdx_code,
            "conditions": conditionsData,
            "universe": strategy.universe,
            "custom_stocks": strategy.custom_stocks,
            "stop_loss_pct": strategy.stop_loss_pct,
            "take_profit_pct": strategy.take_profit_pct,
            "is_active": strategy.is_active,
        ]
        do {
            if strategies.contains(where: { $0.id == strategy.id }) {
                try await APIService.shared.updateStrategy(id: strategy.id, update: body)
            } else {
                let _ = try await APIService.shared.createStrategy(body)
            }
            await load()
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

// MARK: - 股票详情ViewModel
@MainActor
class StockDetailViewModel: ObservableObject {
    @Published var detail: StockDetail?
    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var isInWatchlist = false

    var code: String = ""

    func load(code: String) async {
        self.code = code
        isLoading = true
        errorMessage = nil
        do {
            detail = try await APIService.shared.fetchStockDetail(code: code)
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func toggleWatchlist() async {
        do {
            if isInWatchlist {
                try await APIService.shared.removeFromWatchlist(code: code)
            } else {
                try await APIService.shared.addToWatchlist(code: code)
            }
            isInWatchlist.toggle()
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
