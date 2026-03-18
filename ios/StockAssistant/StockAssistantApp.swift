import SwiftUI

@main
struct StockAssistantApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
                .preferredColorScheme(nil)  // 跟随系统深色/浅色模式
        }
    }
}
