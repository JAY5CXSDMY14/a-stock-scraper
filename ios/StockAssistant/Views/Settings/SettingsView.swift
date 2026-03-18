import SwiftUI

struct SettingsView: View {
    @State private var baseURL = Config.baseURL
    @State private var isConnected: Bool? = nil
    @State private var testing = false
    @State private var showSaved = false

    var body: some View {
        NavigationView {
            Form {
                Section {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("后端服务器地址")
                            .font(.caption).foregroundColor(.secondary)
                        TextField("http://192.168.x.x:8000", text: $baseURL)
                            .keyboardType(.URL)
                            .autocapitalization(.none)
                            .autocorrectionDisabled()
                    }
                    Button(action: testConnection) {
                        HStack {
                            if testing {
                                ProgressView().scaleEffect(0.8)
                            } else if let ok = isConnected {
                                Image(systemName: ok ? "checkmark.circle.fill" : "xmark.circle.fill")
                                    .foregroundColor(ok ? .stockGreen : .stockRed)
                            } else {
                                Image(systemName: "network")
                            }
                            Text(testing ? "测试中..." : (isConnected == true ? "已连接" : (isConnected == false ? "连接失败" : "测试连接")))
                        }
                    }
                    .disabled(testing)
                } header: {
                    Text("服务器配置")
                } footer: {
                    Text("后端运行在您的Mac上。在同一WiFi环境下，使用Mac的局域网IP地址（如 http://192.168.1.100:8000）。\n\n在Mac上运行：cd backend && python main.py")
                        .font(.caption)
                }

                Section("保存设置") {
                    Button(action: saveSettings) {
                        HStack {
                            Image(systemName: showSaved ? "checkmark" : "square.and.arrow.down")
                            Text(showSaved ? "已保存！" : "保存服务器地址")
                        }
                        .foregroundColor(.accentColor)
                    }
                }

                Section("关于") {
                    LabeledContent("版本", value: "1.0.0")
                    LabeledContent("数据来源", value: "东方财富行情数据")
                    LabeledContent("免责声明") {
                        Text("本应用仅供辅助分析参考，不构成投资建议，投资决策需自行判断。")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
            }
            .navigationTitle("设置")
            .navigationBarTitleDisplayMode(.large)
        }
    }

    func testConnection() {
        testing = true
        isConnected = nil
        Config.baseURL = baseURL
        Task {
            isConnected = await APIService.shared.ping()
            testing = false
        }
    }

    func saveSettings() {
        Config.baseURL = baseURL
        showSaved = true
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
            showSaved = false
        }
    }
}
