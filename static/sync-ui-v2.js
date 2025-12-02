/**
 * 雲端同步 UI 組件 V2 - 支持多種雲端提供者
 */

class SyncUIV2 {
    constructor() {
        this.providers = [];
        this.selectedProvider = localStorage.getItem('selectedProvider') || 'local';
        this.init();
    }

    async init() {
        await this.loadProviders();
        this.setupEventListeners();
    }

    async loadProviders() {
        try {
            const response = await fetch('/api/cloud/providers');
            const data = await response.json();
            if (data.success) {
                this.providers = data.providers;
            }
        } catch (error) {
            console.error('載入提供者失敗:', error);
        }
    }

    setupEventListeners() {
        const syncNavBtn = document.getElementById('syncNavBtn');
        if (syncNavBtn) {
            syncNavBtn.addEventListener('click', (e) => {
                e.preventDefault();
                this.showSyncDialog();
            });
        }
    }

    async showSyncDialog() {
        const dialog = document.createElement('div');
        dialog.className = 'modal-overlay';
        dialog.innerHTML = `
            <div class="modal-content" style="max-width: 800px; max-height: 90vh; overflow-y: auto;">
                <h2 style="margin-bottom: 25px;">
                    <i class="fas fa-cloud"></i> 雲端同步設置
                </h2>

                <!-- 提供者選擇 -->
                <div style="margin-bottom: 30px;">
                    <h3 style="font-size: 16px; margin-bottom: 15px; color: #666;">選擇同步方式</h3>
                    <div class="provider-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 15px;">
                        ${this.providers.map(p => `
                            <div class="provider-card ${p.id === this.selectedProvider ? 'selected' : ''}" 
                                 data-provider="${p.id}"
                                 style="padding: 20px; border: 2px solid ${p.id === this.selectedProvider ? '#4a9eff' : '#ddd'}; 
                                        border-radius: 12px; cursor: pointer; transition: all 0.3s;
                                        background: ${p.id === this.selectedProvider ? '#f0f8ff' : '#fff'};">
                                <div style="font-size: 32px; margin-bottom: 10px;">${p.icon}</div>
                                <div style="font-weight: 600; font-size: 16px; margin-bottom: 8px;">${p.name}</div>
                                <div style="font-size: 13px; color: #666; line-height: 1.5;">${p.description}</div>
                                ${p.id === this.selectedProvider ? '<div style="margin-top: 10px; color: #4a9eff; font-weight: 600;">✓ 已選擇</div>' : ''}
                            </div>
                        `).join('')}
                    </div>
                </div>

                <!-- 同步狀態 -->
                <div style="background: #f8f8f8; padding: 20px; border-radius: 8px; margin-bottom: 25px;">
                    <h3 style="font-size: 16px; margin-bottom: 15px; color: #666;">同步狀態</h3>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px;">
                        <div>
                            <div style="font-size: 13px; color: #888; margin-bottom: 5px;">本地數據</div>
                            <div id="localStatus" style="font-size: 18px; font-weight: 600;">載入中...</div>
                        </div>
                        <div>
                            <div style="font-size: 13px; color: #888; margin-bottom: 5px;">雲端數據</div>
                            <div id="cloudStatus" style="font-size: 18px; font-weight: 600;">載入中...</div>
                        </div>
                        <div>
                            <div style="font-size: 13px; color: #888; margin-bottom: 5px;">最後同步</div>
                            <div id="lastSyncTime" style="font-size: 18px; font-weight: 600;">從未同步</div>
                        </div>
                    </div>
                </div>

                <!-- 操作按鈕 -->
                <div style="display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 20px;">
                    <button class="btn btn-primary" id="uploadToCloudBtn" style="flex: 1; min-width: 150px;">
                        <i class="fas fa-upload"></i> 上傳到雲端
                    </button>
                    <button class="btn btn-success" id="downloadFromCloudBtn" style="flex: 1; min-width: 150px;">
                        <i class="fas fa-download"></i> 從雲端下載
                    </button>
                    <button class="btn btn-info" id="autoSyncBtn" style="flex: 1; min-width: 150px;">
                        <i class="fas fa-sync"></i> 智能同步
                    </button>
                    <button class="btn btn-danger" id="clearCloudDataBtn">
                        <i class="fas fa-trash"></i> 清空雲端
                    </button>
                </div>

                <!-- 日誌 -->
                <div id="syncLog" style="background: #f8f8f8; padding: 15px; border-radius: 8px; max-height: 200px; overflow-y: auto; font-family: monospace; font-size: 13px; display: none;"></div>

                <div style="margin-top: 20px; text-align: right;">
                    <button class="btn btn-secondary" id="closeSyncDialog">關閉</button>
                </div>
            </div>
        `;

        document.body.appendChild(dialog);

        // 綁定事件
        dialog.querySelectorAll('.provider-card').forEach(card => {
            card.addEventListener('click', () => {
                const providerId = card.dataset.provider;
                this.selectProvider(providerId);
                dialog.remove();
                this.showSyncDialog(); // 重新顯示以更新選中狀態
            });
        });

        dialog.getElementById('uploadToCloudBtn').addEventListener('click', () => this.uploadToCloud());
        dialog.getElementById('downloadFromCloudBtn').addEventListener('click', () => this.downloadFromCloud());
        dialog.getElementById('autoSyncBtn').addEventListener('click', () => this.autoSync());
        dialog.getElementById('clearCloudDataBtn').addEventListener('click', () => this.clearCloudData());
        dialog.getElementById('closeSyncDialog').addEventListener('click', () => dialog.remove());

        dialog.addEventListener('click', (e) => {
            if (e.target === dialog) dialog.remove();
        });

        // 載入狀態
        await this.refreshStatus(dialog);
    }

    selectProvider(providerId) {
        this.selectedProvider = providerId;
        localStorage.setItem('selectedProvider', providerId);
        this.log(`已切換到: ${this.providers.find(p => p.id === providerId)?.name}`);
    }

    async refreshStatus(dialog) {
        try {
            // 獲取本地狀態
            const localStats = await window.storageManager.getStorageStats();
            dialog.getElementById('localStatus').textContent = 
                `${localStats.characters} 角色 / ${localStats.lorebooks} 世界書`;

            // 獲取雲端狀態
            const response = await fetch('/api/cloud/status', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    userId: window.storageManager.userId,
                    provider: this.selectedProvider
                })
            });

            const data = await response.json();
            if (data.success) {
                dialog.getElementById('cloudStatus').textContent = 
                    `${data.status.characters} 角色 / ${data.status.lorebooks} 世界書`;

                if (data.status.lastSync) {
                    const date = new Date(data.status.lastSync);
                    dialog.getElementById('lastSyncTime').textContent = date.toLocaleString('zh-TW');
                }
            }
        } catch (error) {
            console.error('刷新狀態失敗:', error);
        }
    }

    async uploadToCloud() {
        if (!confirm('確定要上傳本地數據到雲端嗎？這將覆蓋雲端的現有數據。')) return;

        this.log('正在上傳到雲端...', 'info');
        try {
            const exportData = await window.storageManager.exportAllData();

            const response = await fetch('/api/cloud/upload', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    userId: window.storageManager.userId,
                    provider: this.selectedProvider,
                    data: exportData
                })
            });

            const result = await response.json();
            if (result.success) {
                this.log(`✓ 上傳成功！${result.results.characters} 個角色，${result.results.lorebooks} 個世界書`, 'success');
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            this.log(`✗ 上傳失敗: ${error.message}`, 'error');
        }
    }

    async downloadFromCloud() {
        if (!confirm('確定要從雲端下載數據嗎？這將覆蓋本地的現有數據。')) return;

        this.log('正在從雲端下載...', 'info');
        try {
            const response = await fetch('/api/cloud/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    userId: window.storageManager.userId,
                    provider: this.selectedProvider
                })
            });

            const result = await response.json();
            if (result.success) {
                await window.storageManager.clearAllData();
                const importResult = await window.storageManager.importData(result.data);
                this.log(`✓ 下載成功！${importResult.characters} 個角色，${importResult.lorebooks} 個世界書`, 'success');
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            this.log(`✗ 下載失敗: ${error.message}`, 'error');
        }
    }

    async autoSync() {
        this.log('正在執行智能同步...', 'info');
        // 實現智能合併邏輯
        alert('智能同步功能開發中...');
    }

    async clearCloudData() {
        if (!confirm('確定要清空雲端數據嗎？此操作無法撤銷！')) return;

        this.log('正在清空雲端數據...', 'info');
        try {
            const response = await fetch('/api/sync/clear', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    userId: window.storageManager.userId,
                    provider: this.selectedProvider
                })
            });

            const result = await response.json();
            if (result.success) {
                this.log('✓ 雲端數據已清空', 'success');
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            this.log(`✗ 清空失敗: ${error.message}`, 'error');
        }
    }

    log(message, type = 'info') {
        console.log(`[Sync] ${message}`);
        const logEl = document.getElementById('syncLog');
        if (logEl) {
            logEl.style.display = 'block';
            const time = new Date().toLocaleTimeString('zh-TW');
            const color = type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#666';
            logEl.innerHTML += `<div style="color: ${color}; margin-bottom: 5px;">[${time}] ${message}</div>`;
            logEl.scrollTop = logEl.scrollHeight;
        }
    }
}

// 初始化
if (typeof window !== 'undefined') {
    window.syncUIV2 = new SyncUIV2();
}
