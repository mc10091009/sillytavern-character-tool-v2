# 雲端同步設置指南

本工具支持三種同步方式：

## 1. 本地同步（默認）
- 無需配置
- 數據存儲在服務器本地 SQLite 數據庫
- 適合單機使用

## 2. Google Cloud Storage
文件存儲方式，簡單易用。

### 設置步驟：

1. **創建 Google Cloud 項目**
   - 訪問：https://console.cloud.google.com/
   - 創建新項目或選擇現有項目

2. **啟用 Cloud Storage API**
   - 在項目中搜索 "Cloud Storage API"
   - 點擊"啟用"

3. **創建存儲桶（Bucket）**
   - 訪問：https://console.cloud.google.com/storage
   - 點擊"創建存儲桶"
   - 輸入名稱（例如：`my-sillytavern-data`）
   - 選擇區域（建議選擇離你最近的）
   - 點擊"創建"

4. **創建服務帳號**
   - 訪問：https://console.cloud.google.com/iam-admin/serviceaccounts
   - 點擊"創建服務帳號"
   - 輸入名稱和描述
   - 授予角色：`Storage Object Admin`
   - 點擊"完成"

5. **下載密鑰文件**
   - 點擊剛創建的服務帳號
   - 切換到"密鑰"標籤
   - 點擊"添加密鑰" → "創建新密鑰"
   - 選擇 JSON 格式
   - 下載並保存為 `gcs-credentials.json`

6. **配置應用**
   - 複製 `cloud_config.example.json` 為 `cloud_config.json`
   - 編輯 `cloud_config.json`：
   ```json
   {
     "gcs": {
       "enabled": true,
       "credentials_path": "gcs-credentials.json",
       "bucket_name": "your-bucket-name"
     }
   }
   ```

7. **重啟應用**
   ```bash
   python app.py
   ```

## 3. Google Firestore
實時數據庫，支持自動同步。

### 設置步驟：

1. **創建 Google Cloud 項目**（同上）

2. **啟用 Firestore API**
   - 在項目中搜索 "Firestore API"
   - 點擊"啟用"

3. **創建 Firestore 數據庫**
   - 訪問：https://console.cloud.google.com/firestore
   - 點擊"創建數據庫"
   - 選擇"生產模式"
   - 選擇區域
   - 點擊"創建"

4. **創建服務帳號**（同上）
   - 授予角色：`Cloud Datastore User`

5. **下載密鑰文件**（同上）
   - 保存為 `firestore-credentials.json`

6. **配置應用**
   - 編輯 `cloud_config.json`：
   ```json
   {
     "firestore": {
       "enabled": true,
       "credentials_path": "firestore-credentials.json"
     }
   }
   ```

7. **重啟應用**

## 費用說明

### Google Cloud Storage
- 免費額度：5GB 存儲
- 超出後：約 $0.02/GB/月

### Google Firestore
- 免費額度：
  - 1GB 存儲
  - 50,000 次讀取/天
  - 20,000 次寫入/天
- 超出後按量計費

## 安全建議

1. **不要將密鑰文件上傳到 GitHub**
   - 已在 `.gitignore` 中排除
   
2. **定期輪換密鑰**
   - 建議每 90 天更換一次

3. **限制服務帳號權限**
   - 只授予必要的權限

4. **使用環境變量**（可選）
   - 在生產環境中使用環境變量而不是文件

## 故障排除

### 錯誤：找不到憑證文件
- 確認文件路徑正確
- 確認文件存在且可讀

### 錯誤：權限不足
- 檢查服務帳號是否有正確的角色
- 重新創建密鑰

### 錯誤：API 未啟用
- 確認已在 Google Cloud Console 中啟用相應的 API

## 使用方法

1. 打開網站
2. 點擊導航欄的"同步"按鈕
3. 選擇同步方式（本地/GCS/Firestore）
4. 點擊"上傳到雲端"或"從雲端下載"

## 注意事項

- 首次使用需要手動上傳數據
- 切換同步方式不會自動遷移數據
- 建議定期備份重要數據
