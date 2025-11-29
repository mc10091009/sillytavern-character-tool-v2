# SillyTavern 角色卡工具 v2 - Web 版本

一個基於 Flask 的 SillyTavern 角色卡編輯器，支援多用戶獨立會話，可部署在 VPS 上供多人使用。

## ✨ 主要特點

- 🌐 **Web 應用**：通過瀏覽器訪問，無需安裝客戶端
- 👥 **多用戶支持**：每個用戶的數據完全獨立，互不干擾
- 🔒 **Session 隔離**：基於 Flask Session 的安全隔離機制
- 💾 **自動保存**：編輯時自動保存到服務器，不會丟失數據
- 📱 **響應式設計**：完美支援手機、平板、電腦
- 🎨 **主題切換**：亮色/暗色主題隨心切換
- 🚀 **易於部署**：支援 VPS、雲服務器部署

## 🎯 功能特性

### 角色卡編輯
- 創建和編輯 SillyTavern 角色卡
- 支援 V1/V2/V3 格式自動識別
- 完整的角色信息編輯（名稱、描述、性格、場景等）
- 備用開場白管理
- 頭像上傳和預覽
- 實時預覽功能

### 世界書編輯
- 管理世界書條目
- 設置觸發關鍵詞
- 內容編輯和排序
- 條目啟用/禁用

### 導入/導出
- 導入 PNG 格式角色卡
- 導出為 PNG（標準 SillyTavern 格式）
- 導出為 JSON（便於查看和編輯）
- 支援大文件（最大 16MB）

## 🚀 快速開始

### Windows 用戶

**雙擊運行 `RUN.bat`**

然後在瀏覽器中訪問 `http://localhost:5000`

### Linux/Mac 用戶

```bash
chmod +x start.sh
./start.sh
```

然後在瀏覽器中訪問 `http://localhost:5000`

### 手動啟動

```bash
# 創建虛擬環境
python3 -m venv venv

# 激活虛擬環境
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 安裝依賴
pip install -r requirements.txt

# 啟動應用
python app.py
```

然後在瀏覽器中訪問 `http://localhost:5000`

## 📖 使用說明

### 創建角色卡

1. 填寫角色名稱（必填）
2. 填寫角色描述、性格、場景等信息
3. 上傳角色頭像（可選）
4. 添加第一條訊息和備用開場白
5. 點擊「導出 PNG」或「導出 JSON」

### 編輯世界書

1. 點擊「編輯世界書」按鈕
2. 點擊「新增條目」
3. 填寫條目名稱和內容
4. 設置觸發關鍵詞
5. 關閉模態框自動保存

### 導入角色卡

1. 點擊「導入角色卡」
2. 選擇 PNG 格式的角色卡文件
3. 系統自動解析並填充表單
4. 可以繼續編輯或直接導出

## 🔧 VPS 部署

### 快速部署

```bash
# 1. 上傳文件到 VPS
scp -r sillytavern-character-tool-v2 user@your-vps:/path/to/

# 2. SSH 連接到 VPS
ssh user@your-vps

# 3. 進入目錄
cd /path/to/sillytavern-character-tool-v2

# 4. 安裝依賴
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 5. 使用 Gunicorn 啟動
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    client_max_body_size 16M;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

詳細部署說明請參考 [部署說明.md](部署說明.md)

## 🔒 安全性

### Session 隔離機制

- 每個用戶通過瀏覽器 Cookie 獲得唯一的 Session ID
- Session 數據存儲在服務器端 `flask_session` 目錄
- 用戶 A 無法訪問用戶 B 的數據
- Session 基於加密的 Cookie，安全可靠

### 安全建議

1. **修改 SECRET_KEY**：在生產環境中使用隨機密鑰
2. **啟用 HTTPS**：使用 Let's Encrypt 獲取免費 SSL 證書
3. **配置防火牆**：限制不必要的端口訪問
4. **定期備份**：備份 `flask_session` 目錄

## 📊 技術架構

### 後端
- **Flask 3.0**：輕量級 Web 框架
- **Flask-Session**：Session 管理（文件系統存儲）
- **Pillow**：圖片處理和 PNG 元數據操作

### 前端
- **原生 JavaScript**：無需額外框架
- **HTML5 + CSS3**：現代化響應式設計
- **Fetch API**：與後端通信

### 數據存儲
- **Session 存儲**：每個用戶的數據獨立存儲
- **文件系統**：Session 文件存儲在 `flask_session` 目錄
- **可擴展**：支援切換到 Redis 存儲

## 📁 項目結構

```
sillytavern-character-tool-v2/
├── app.py                    # Flask 應用主文件
├── requirements.txt          # Python 依賴
├── start.sh                  # Linux/Mac 啟動腳本
├── start.bat                 # Windows 啟動腳本
├── README.md                 # 本文件
├── README-WEB.md             # Web 版詳細說明
├── 部署說明.md               # VPS 部署指南
├── 測試說明.md               # 測試指南
├── templates/                # HTML 模板
│   └── index.html           # 主頁模板
├── static/                   # 靜態資源
│   ├── style.css            # 樣式表
│   ├── script-web.js        # Web 版 JavaScript
│   └── theme-handler.js     # 主題切換
└── flask_session/            # Session 存儲（自動創建）
```

## 🌟 多用戶功能演示

### 場景 1：兩個用戶同時使用

1. **用戶 A** 在 Chrome 中創建角色「艾莉絲」
2. **用戶 B** 在 Firefox 中創建角色「鮑勃」
3. 兩個用戶的數據完全獨立，互不干擾

### 場景 2：數據持久化

1. 用戶創建角色卡並編輯
2. 關閉瀏覽器
3. 重新打開瀏覽器訪問網站
4. 之前的數據仍然存在

### 場景 3：多設備訪問

1. 用戶在電腦上創建角色卡
2. 在手機上訪問同一網站（使用相同瀏覽器）
3. 可以看到相同的數據（因為 Cookie 同步）

## ❓ 常見問題

### Q: 如何修改端口？

A: 編輯 `app.py`，修改最後一行的 `port` 參數。

### Q: Session 數據存儲在哪裡？

A: 存儲在 `flask_session` 目錄中，每個用戶一個文件。

### Q: 如何清理過期的 Session？

A: 可以定期刪除 `flask_session` 目錄中的舊文件。

### Q: 支援多少用戶同時使用？

A: 取決於服務器配置。使用 Gunicorn 多進程模式可支援數百個並發用戶。

### Q: 數據會丟失嗎？

A: Session 數據存儲在服務器端，除非清理 Session 文件或 Session 過期，否則不會丟失。

## 📝 更新日誌

### v2.0 (2024-11-27)
- 重構為 Flask Web 應用
- 支援多用戶獨立會話
- 自動保存功能
- 優化用戶體驗
- 完善部署文檔

## 💾 數據存儲方式

### 🌟 純瀏覽器存儲（推薦）

所有數據都存儲在**用戶的瀏覽器** localStorage 中：

✅ **優點：**
- 完全不佔用 VPS 空間
- 支援無限多用戶
- 每個用戶數據完全獨立
- 隱私保護（數據不上傳服務器）
- 離線可用

⚠️ **注意：**
- 定期導出備份（重要！）
- 不要在公共電腦上使用
- 無痕模式下數據會消失

詳細說明請參考 [瀏覽器存儲說明.md](瀏覽器存儲說明.md)

### 自動保存

- 輸入時自動保存（1 秒延遲）
- 每 10 秒自動保存
- 關閉瀏覽器前自動保存

### 數據備份

**重要！** 定期導出角色卡：
1. 點擊「導出 PNG」或「導出 JSON」
2. 保存到電腦或雲端
3. 這樣即使清空瀏覽器也不會丟失

## 📄 授權

本工具基於原始項目開發，遵循相同的授權條款。

## 🤝 貢獻

歡迎提交問題報告和改進建議！

## 📞 支持

- 查看 [README-WEB.md](README-WEB.md) 了解更多 Web 版功能
- 查看 [部署說明.md](部署說明.md) 了解 VPS 部署
- 查看 [測試說明.md](測試說明.md) 了解如何測試

---

**版本**: v2.0 Web Edition  
**更新日期**: 2024-11-27  
**兼容性**: SillyTavern 1.13.5 及以下版本  
**技術棧**: Flask + Python + JavaScript
