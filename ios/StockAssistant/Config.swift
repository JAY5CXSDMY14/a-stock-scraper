import Foundation

/// 全局配置，后端服务器地址可在App设置中修改
enum Config {
    static var baseURL: String {
        get { UserDefaults.standard.string(forKey: "api_base_url") ?? "http://localhost:8000" }
        set { UserDefaults.standard.set(newValue, forKey: "api_base_url") }
    }

    static var apiURL: String { "\(baseURL)/api" }

    // 刷新间隔（秒）
    static let autoRefreshInterval: TimeInterval = 60
}
