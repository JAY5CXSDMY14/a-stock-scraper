import SwiftUI

struct ContentView: View {
    var body: some View {
        TabView {
            HomeView()
                .tabItem {
                    Label("市场", systemImage: "chart.line.uptrend.xyaxis")
                }

            ScreenerView()
                .tabItem {
                    Label("选股", systemImage: "sparkle.magnifyingglass")
                }

            PortfolioView()
                .tabItem {
                    Label("持仓", systemImage: "briefcase.fill")
                }

            WatchlistView()
                .tabItem {
                    Label("自选", systemImage: "star.fill")
                }

            StrategyView()
                .tabItem {
                    Label("策略", systemImage: "slider.horizontal.3")
                }

            SettingsView()
                .tabItem {
                    Label("设置", systemImage: "gearshape.fill")
                }
        }
        .tint(.red)  // A股主题色：红色代表上涨
    }
}

#Preview {
    ContentView()
}
