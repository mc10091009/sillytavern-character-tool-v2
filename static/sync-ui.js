/**
 * 雲端同步 UI 組件 - 支持多種雲端提供者
 */

class SyncUI {
    constructor() {
        this.isOpen = false;
        this.providers = [];
        this.selectedProvider = localStorage.getItem('selectedProvider') || 'local';
        this.init();
    }

    async init() {
        await this.loadProviders();
        this.createSyncButton();
        this.createSyncModal();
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
            this.providers = [{
                id: 'local',
                name: '本地同步',
                description: '數據存儲在服務器本地',
                icon: '💾',
                enabled: true
            }];
        }
    }

    createSyncButton() {
        // 在導航欄添加同步按鈕
        const syncNavBtn = document.getElementById('syncNavBtn');
        if (syncNavBtn) {
            syncNavBtn.addEventListener('click', (e) => {
                e.preventDefault();
                this.openModal();
            });
        }
    }

    createSyncModal() {
        const modal = document.createElement('div');
        modal.id = 'syncModal';
        modal.className = 'modal';
        modal.innerHTML = `
            <div class="modal-content" style="max-width: 700px;">
                <span class="close">&times;</span>
                <h2><i class="fas fa-cloud"></i> 雲端同步</h2>
                
                <!-- 提供者選擇 -->
                <div class="provider-selection" style="margin-bottom: 25px;">
                    <h3 style="margin-bottom: 15px; font-size: 16px;">選擇同步方式</h3>
                    <div id="providerList" class="provider-list"></div>
                </div>
                
                <div id="syncStatus" class="sync-status">
                    <div class="status-item">
                        <strong>本地數據：</strong>
                        <span id="localCount">載入中...</span>
                    </div>
                    <div class="status-item">
                        <strong>雲端數據：</strong>
                        <span id="cloudCount">載入中...</span>
                    </div>
                    <div class="status-item">
                        <strong>最後同步：</strong>
                        <span id="lastSync">從未同步</span>
                    </div>
                </div>

                <div class="sync-actions">
                    <button id="uploadBtn" class="btn btn-primary">
                        <i class="fas fa-upload"></i> 上傳到雲端
                    </button>
                    <button id="downloadBtn" class="btn btn-success">
                        <i class="fas fa-download"></i> 從雲端下載
                    </button>
                    <button id="autoSyncBtn" class="btn btn-info">
                        <i class="fas fa-sync"></i> 智能同步
                    </button>
                    <button id="clearCloudBtn" class="btn btn-danger">
                        <i class="fas fa-trash"></i> 清空雲端
                    </button>
                </div>

                <div id="syncLog" class="sync-log"></div>
            </div>
        `;
        document.body.appendChild(modal);

        // 綁定事件
        modal.querySelector('.close').addEventListener('click', () => this.closeModal());
        document.getElementById('uploadBtn').addEventListener('click', () => this.upload());
        document.getElementById('downloadBtn').addEventListener('click', () => this.download());
        document.getElementById('autoSyncBtn').addEventListener('click', () => this.autoSync());
        document.getElementById('clearCloudBtn').addEventListener('click', () => this.clearCloud());

        // 點擊外部關閉
        window.addEventListener('click', (e) => {
            if (e.target === modal) this.closeModal();
        });
    }

    async openModal() {
        document.getElementById('syncModal').style.display = 'block';
        this.isOpen = true;
        await this.refreshStatus();
    }

    closeModal() {
        document.getElementById('syncModal').style.display = 'none';
        this.isOpen = false;
    }

    async refreshStatus() {
        try {
            const status = await storageManager.getCloudSyncStatus();
            
            document.getElementById('localCount').textContent = 
                `${status.local.characters} 個角色，${status.local.lorebooks} 個世界書`;
            
            document.getElementById('cloudCount').textContent = 
                `${status.cloud.characters} 個角色，${status.cloud.lorebooks} 個世界書`;
            
            if (status.lastSync) {
                const date = new Date(status.lastSync);
                document.getElementById('lastSync').textContent = date.toLocaleString('zh-TW');
            }
        } catch (error) {
            this.log('獲取狀態失敗: ' + error.message, 'error');
        }
    }

    async upload() {
        if (!confirm('確定要上傳本地數據到雲端嗎？這將覆蓋雲端的現有數據。')) return;
        
        this.log('正在上傳...', 'info');
        try {
            const result = await storageManager.syncToCloud();
            this.log(result.message, 'success');
            await this.refreshStatus();
        } catch (error) {
            this.log('上傳失敗: ' + error.message, 'error');
        }
    }

    async download() {
        if (!confirm('確定要從雲端下載數據嗎？這將覆蓋本地的現有數據。')) return;
        
        this.log('正在下載...', 'info');
        try {
            const result = await storageManager.syncFromCloud('replace');
            this.log(result.message, 'success');
            await this.refreshStatus();
        } catch (error) {
            this.log('下載失敗: ' + error.message, 'error');
        }
    }

    async autoSync() {
        this.log('正在智能同步...', 'info');
        try {
            const result = await storageManager.autoSync();
            this.log('同步成功！', 'success');
            await this.refreshStatus();
        } catch (error) {
            this.log('同步失敗: ' + error.message, 'error');
        }
    }

    async clearCloud() {
        if (!confirm('確定要清空雲端數據嗎？此操作不可恢復！')) return;
        
        this.log('正在清空雲端...', 'info');
        try {
            const result = await storageManager.clearCloudData();
            this.log(result.message, 'success');
            await this.refreshStatus();
        } catch (error) {
            this.log('清空失敗: ' + error.message, 'error');
        }
    }

    log(message, type = 'info') {
        const logDiv = document.getElementById('syncLog');
        const time = new Date().toLocaleTimeString('zh-TW');
        const icon = {
            'info': 'fa-info-circle',
            'success': 'fa-check-circle',
            'error': 'fa-exclamation-circle'
        }[type] || 'fa-info-circle';
        
        const entry = document.createElement('div');
        entry.className = `log-entry log-${type}`;
        entry.innerHTML = `<i class="fas ${icon}"></i> [${time}] ${message}`;
        logDiv.appendChild(entry);
        logDiv.scrollTop = logDiv.scrollHeight;
    }
}

// 初始化
window.addEventListener('load', () => {
    window.syncUI = new SyncUI();
});
