/**
 * 存儲管理器 - 支持 IndexedDB 本地存儲 + 可選雲端同步
 * 每個用戶有唯一 ID，多人使用互不干擾
 */

class StorageManager {
    constructor() {
        this.dbName = 'SillyTavernDB';
        this.dbVersion = 1;
        this.db = null;
        this.userId = this.getUserId();
    }

    /**
     * 獲取或創建用戶唯一 ID
     */
    getUserId() {
        let userId = localStorage.getItem('userId');
        if (!userId) {
            userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('userId', userId);
        }
        return userId;
    }

    /**
     * 初始化 IndexedDB
     */
    async init() {
        return new Promise((resolve, reject) => {
            const request = indexedDB.open(this.dbName, this.dbVersion);

            request.onerror = () => reject(request.error);
            request.onsuccess = () => {
                this.db = request.result;
                resolve(this.db);
            };

            request.onupgradeneeded = (event) => {
                const db = event.target.result;

                // 創建角色卡存儲
                if (!db.objectStoreNames.contains('characters')) {
                    const characterStore = db.createObjectStore('characters', { keyPath: 'id' });
                    characterStore.createIndex('userId', 'userId', { unique: false });
                    characterStore.createIndex('name', 'name', { unique: false });
                    characterStore.createIndex('updatedAt', 'updatedAt', { unique: false });
                }

                // 創建世界書存儲
                if (!db.objectStoreNames.contains('lorebooks')) {
                    const lorebookStore = db.createObjectStore('lorebooks', { keyPath: 'id' });
                    lorebookStore.createIndex('userId', 'userId', { unique: false });
                    lorebookStore.createIndex('name', 'name', { unique: false });
                }

                // 創建正則腳本存儲
                if (!db.objectStoreNames.contains('regexScripts')) {
                    const regexStore = db.createObjectStore('regexScripts', { keyPath: 'id' });
                    regexStore.createIndex('userId', 'userId', { unique: false });
                }

                // 創建設置存儲
                if (!db.objectStoreNames.contains('settings')) {
                    db.createObjectStore('settings', { keyPath: 'key' });
                }
            };
        });
    }

    /**
     * 保存角色卡
     */
    async saveCharacter(characterData) {
        if (!this.db) await this.init();

        const character = {
            id: characterData.id || 'char_' + Date.now(),
            userId: this.userId,
            data: characterData,
            name: characterData.name || '未命名角色',
            avatar: characterData.avatar || null,
            createdAt: characterData.createdAt || Date.now(),
            updatedAt: Date.now()
        };

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['characters'], 'readwrite');
            const store = transaction.objectStore('characters');
            const request = store.put(character);

            request.onsuccess = () => resolve(character.id);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 獲取所有角色卡（當前用戶）
     */
    async getCharacters() {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['characters'], 'readonly');
            const store = transaction.objectStore('characters');
            const index = store.index('userId');
            const request = index.getAll(this.userId);

            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 獲取單個角色卡
     */
    async getCharacter(id) {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['characters'], 'readonly');
            const store = transaction.objectStore('characters');
            const request = store.get(id);

            request.onsuccess = () => {
                const character = request.result;
                // 驗證是否屬於當前用戶
                if (character && character.userId === this.userId) {
                    resolve(character);
                } else {
                    resolve(null);
                }
            };
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 刪除角色卡
     */
    async deleteCharacter(id) {
        if (!this.db) await this.init();

        // 先驗證是否屬於當前用戶
        const character = await this.getCharacter(id);
        if (!character) {
            throw new Error('角色不存在或無權限刪除');
        }

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['characters'], 'readwrite');
            const store = transaction.objectStore('characters');
            const request = store.delete(id);

            request.onsuccess = () => resolve(true);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 保存世界書
     */
    async saveLorebook(lorebookData) {
        if (!this.db) await this.init();

        const lorebook = {
            id: lorebookData.id || 'lorebook_' + Date.now(),
            userId: this.userId,
            data: lorebookData,
            name: lorebookData.name || '未命名世界書',
            updatedAt: Date.now()
        };

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['lorebooks'], 'readwrite');
            const store = transaction.objectStore('lorebooks');
            const request = store.put(lorebook);

            request.onsuccess = () => resolve(lorebook.id);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 獲取所有世界書（當前用戶）
     */
    async getLorebooks() {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['lorebooks'], 'readonly');
            const store = transaction.objectStore('lorebooks');
            const index = store.index('userId');
            const request = index.getAll(this.userId);

            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 保存設置
     */
    async saveSetting(key, value) {
        if (!this.db) await this.init();

        const setting = {
            key: `${this.userId}_${key}`,
            value: value,
            updatedAt: Date.now()
        };

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['settings'], 'readwrite');
            const store = transaction.objectStore('settings');
            const request = store.put(setting);

            request.onsuccess = () => resolve(true);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 獲取設置
     */
    async getSetting(key, defaultValue = null) {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['settings'], 'readonly');
            const store = transaction.objectStore('settings');
            const request = store.get(`${this.userId}_${key}`);

            request.onsuccess = () => {
                const result = request.result;
                resolve(result ? result.value : defaultValue);
            };
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 導出所有數據（備份）
     */
    async exportAllData() {
        const characters = await this.getCharacters();
        const lorebooks = await this.getLorebooks();

        return {
            userId: this.userId,
            exportDate: new Date().toISOString(),
            characters: characters,
            lorebooks: lorebooks
        };
    }

    /**
     * 導入數據（恢復）
     */
    async importData(data) {
        if (!data.characters && !data.lorebooks) {
            throw new Error('無效的備份數據');
        }

        const results = {
            characters: 0,
            lorebooks: 0,
            errors: []
        };

        // 導入角色卡
        if (data.characters) {
            for (const char of data.characters) {
                try {
                    await this.saveCharacter(char.data);
                    results.characters++;
                } catch (error) {
                    results.errors.push(`角色 ${char.name}: ${error.message}`);
                }
            }
        }

        // 導入世界書
        if (data.lorebooks) {
            for (const lorebook of data.lorebooks) {
                try {
                    await this.saveLorebook(lorebook.data);
                    results.lorebooks++;
                } catch (error) {
                    results.errors.push(`世界書 ${lorebook.name}: ${error.message}`);
                }
            }
        }

        return results;
    }

    /**
     * 清空當前用戶的所有數據
     */
    async clearAllData() {
        const characters = await this.getCharacters();
        const lorebooks = await this.getLorebooks();

        for (const char of characters) {
            await this.deleteCharacter(char.id);
        }

        for (const lorebook of lorebooks) {
            await this.deleteLorebook(lorebook.id);
        }

        return true;
    }

    /**
     * 刪除世界書
     */
    async deleteLorebook(id) {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(['lorebooks'], 'readwrite');
            const store = transaction.objectStore('lorebooks');
            const request = store.delete(id);

            request.onsuccess = () => resolve(true);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * 獲取存儲統計信息
     */
    async getStorageStats() {
        const characters = await this.getCharacters();
        const lorebooks = await this.getLorebooks();

        return {
            userId: this.userId,
            characters: characters.length,
            lorebooks: lorebooks.length,
            totalSize: this.estimateSize(characters) + this.estimateSize(lorebooks)
        };
    }

    /**
     * 估算數據大小（字節）
     */
    estimateSize(data) {
        return new Blob([JSON.stringify(data)]).size;
    }

    // ==================== 雲端同步功能 ====================

    /**
     * 上傳到雲端
     */
    async syncToCloud() {
        try {
            const data = await this.exportAllData();
            
            const response = await fetch('/api/sync/upload', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.error || '上傳失敗');
            }
            
            // 保存最後同步時間
            await this.saveSetting('lastCloudSync', Date.now());
            
            return result;
        } catch (error) {
            console.error('雲端上傳失敗:', error);
            throw error;
        }
    }

    /**
     * 從雲端下載
     */
    async syncFromCloud(mergeMode = 'replace') {
        try {
            const response = await fetch('/api/sync/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ userId: this.userId })
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.error || '下載失敗');
            }
            
            // 根據合併模式處理數據
            if (mergeMode === 'replace') {
                // 清空本地數據
                await this.clearAllData();
            }
            
            // 導入雲端數據
            const importResult = await this.importData(result.data);
            
            // 保存最後同步時間
            await this.saveSetting('lastCloudSync', Date.now());
            
            return {
                ...result,
                importResult
            };
        } catch (error) {
            console.error('雲端下載失敗:', error);
            throw error;
        }
    }

    /**
     * 獲取雲端同步狀態
     */
    async getCloudSyncStatus() {
        try {
            const response = await fetch('/api/sync/status', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ userId: this.userId })
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.error || '獲取狀態失敗');
            }
            
            // 獲取本地最後同步時間
            const lastSync = await this.getSetting('lastCloudSync');
            
            return {
                cloud: result.status,
                local: await this.getStorageStats(),
                lastSync: lastSync
            };
        } catch (error) {
            console.error('獲取同步狀態失敗:', error);
            throw error;
        }
    }

    /**
     * 清空雲端數據
     */
    async clearCloudData() {
        try {
            const response = await fetch('/api/sync/clear', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ userId: this.userId })
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.error || '清空失敗');
            }
            
            return result;
        } catch (error) {
            console.error('清空雲端數據失敗:', error);
            throw error;
        }
    }

    /**
     * 自動同步（智能合併）
     */
    async autoSync() {
        try {
            const status = await this.getCloudSyncStatus();
            
            // 如果雲端有數據且本地沒有，下載
            if (status.cloud.characters > 0 && status.local.characters === 0) {
                return await this.syncFromCloud('replace');
            }
            
            // 如果本地有數據且雲端沒有，上傳
            if (status.local.characters > 0 && status.cloud.characters === 0) {
                return await this.syncToCloud();
            }
            
            // 如果都有數據，比較時間戳決定方向
            const localData = await this.getCharacters();
            const cloudResponse = await fetch('/api/sync/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ userId: this.userId })
            });
            const cloudResult = await cloudResponse.json();
            const cloudData = cloudResult.data.characters;
            
            // 智能合併：保留最新的版本
            const merged = this.mergeData(localData, cloudData);
            
            // 先上傳合併後的數據
            await this.clearAllData();
            for (const char of merged) {
                await this.saveCharacter(char.data);
            }
            
            // 再同步到雲端
            return await this.syncToCloud();
        } catch (error) {
            console.error('自動同步失敗:', error);
            throw error;
        }
    }

    /**
     * 合併本地和雲端數據（保留最新）
     */
    mergeData(localData, cloudData) {
        const merged = new Map();
        
        // 添加本地數據
        for (const item of localData) {
            merged.set(item.id, item);
        }
        
        // 合併雲端數據（如果更新）
        for (const item of cloudData) {
            const existing = merged.get(item.id);
            if (!existing || item.updatedAt > existing.updatedAt) {
                merged.set(item.id, item);
            }
        }
        
        return Array.from(merged.values());
    }
}

// 創建全局實例
window.storageManager = new StorageManager();

// 自動初始化
window.storageManager.init().catch(console.error);
