#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
雲端同步模塊 - 支持多種雲端存儲方案
"""

import json
import os
from datetime import datetime
from abc import ABC, abstractmethod

class CloudSyncProvider(ABC):
    """雲端同步提供者基類"""
    
    @abstractmethod
    def upload(self, user_id, data):
        """上傳數據"""
        pass
    
    @abstractmethod
    def download(self, user_id):
        """下載數據"""
        pass
    
    @abstractmethod
    def get_status(self, user_id):
        """獲取同步狀態"""
        pass
    
    @abstractmethod
    def clear(self, user_id):
        """清空數據"""
        pass


class GoogleCloudStorageProvider(CloudSyncProvider):
    """Google Cloud Storage 提供者"""
    
    def __init__(self, credentials_path=None, bucket_name=None):
        self.credentials_path = credentials_path
        self.bucket_name = bucket_name
        self.client = None
        self.bucket = None
        
        if credentials_path and bucket_name:
            self._init_client()
    
    def _init_client(self):
        """初始化 GCS 客戶端"""
        try:
            from google.cloud import storage
            
            if self.credentials_path and os.path.exists(self.credentials_path):
                self.client = storage.Client.from_service_account_json(self.credentials_path)
            else:
                self.client = storage.Client()
            
            self.bucket = self.client.bucket(self.bucket_name)
        except Exception as e:
            print(f"GCS 初始化失敗: {e}")
            raise
    
    def upload(self, user_id, data):
        """上傳數據到 GCS"""
        if not self.bucket:
            raise Exception("GCS 未初始化")
        
        try:
            # 創建文件名
            filename = f"users/{user_id}/data.json"
            blob = self.bucket.blob(filename)
            
            # 上傳 JSON 數據
            json_data = json.dumps(data, ensure_ascii=False, indent=2)
            blob.upload_from_string(
                json_data,
                content_type='application/json'
            )
            
            return {
                'success': True,
                'characters': len(data.get('characters', [])),
                'lorebooks': len(data.get('lorebooks', [])),
                'timestamp': int(datetime.now().timestamp() * 1000)
            }
        except Exception as e:
            raise Exception(f"上傳失敗: {str(e)}")
    
    def download(self, user_id):
        """從 GCS 下載數據"""
        if not self.bucket:
            raise Exception("GCS 未初始化")
        
        try:
            filename = f"users/{user_id}/data.json"
            blob = self.bucket.blob(filename)
            
            if not blob.exists():
                return {
                    'userId': user_id,
                    'characters': [],
                    'lorebooks': [],
                    'syncTime': int(datetime.now().timestamp() * 1000)
                }
            
            json_data = blob.download_as_text()
            data = json.loads(json_data)
            
            return data
        except Exception as e:
            raise Exception(f"下載失敗: {str(e)}")
    
    def get_status(self, user_id):
        """獲取同步狀態"""
        if not self.bucket:
            raise Exception("GCS 未初始化")
        
        try:
            filename = f"users/{user_id}/data.json"
            blob = self.bucket.blob(filename)
            
            if not blob.exists():
                return {
                    'characters': 0,
                    'lorebooks': 0,
                    'lastSync': None
                }
            
            blob.reload()
            json_data = blob.download_as_text()
            data = json.loads(json_data)
            
            return {
                'characters': len(data.get('characters', [])),
                'lorebooks': len(data.get('lorebooks', [])),
                'lastSync': int(blob.updated.timestamp() * 1000)
            }
        except Exception as e:
            raise Exception(f"獲取狀態失敗: {str(e)}")
    
    def clear(self, user_id):
        """清空數據"""
        if not self.bucket:
            raise Exception("GCS 未初始化")
        
        try:
            filename = f"users/{user_id}/data.json"
            blob = self.bucket.blob(filename)
            
            if blob.exists():
                blob.delete()
            
            return {'success': True}
        except Exception as e:
            raise Exception(f"清空失敗: {str(e)}")


class FirestoreProvider(CloudSyncProvider):
    """Google Firestore 提供者"""
    
    def __init__(self, credentials_path=None):
        self.credentials_path = credentials_path
        self.db = None
        
        if credentials_path:
            self._init_client()
    
    def _init_client(self):
        """初始化 Firestore 客戶端"""
        try:
            from google.cloud import firestore
            
            if self.credentials_path and os.path.exists(self.credentials_path):
                self.db = firestore.Client.from_service_account_json(self.credentials_path)
            else:
                self.db = firestore.Client()
        except Exception as e:
            print(f"Firestore 初始化失敗: {e}")
            raise
    
    def upload(self, user_id, data):
        """上傳數據到 Firestore"""
        if not self.db:
            raise Exception("Firestore 未初始化")
        
        try:
            user_ref = self.db.collection('users').document(user_id)
            
            # 上傳角色卡
            characters_uploaded = 0
            if 'characters' in data:
                for char in data['characters']:
                    char_ref = user_ref.collection('characters').document(char['id'])
                    char_ref.set(char)
                    characters_uploaded += 1
            
            # 上傳世界書
            lorebooks_uploaded = 0
            if 'lorebooks' in data:
                for lorebook in data['lorebooks']:
                    lb_ref = user_ref.collection('lorebooks').document(lorebook['id'])
                    lb_ref.set(lorebook)
                    lorebooks_uploaded += 1
            
            # 更新用戶元數據
            user_ref.set({
                'lastSync': firestore.SERVER_TIMESTAMP,
                'characterCount': characters_uploaded,
                'lorebookCount': lorebooks_uploaded
            }, merge=True)
            
            return {
                'success': True,
                'characters': characters_uploaded,
                'lorebooks': lorebooks_uploaded,
                'timestamp': int(datetime.now().timestamp() * 1000)
            }
        except Exception as e:
            raise Exception(f"上傳失敗: {str(e)}")
    
    def download(self, user_id):
        """從 Firestore 下載數據"""
        if not self.db:
            raise Exception("Firestore 未初始化")
        
        try:
            user_ref = self.db.collection('users').document(user_id)
            
            # 下載角色卡
            characters = []
            char_docs = user_ref.collection('characters').stream()
            for doc in char_docs:
                characters.append(doc.to_dict())
            
            # 下載世界書
            lorebooks = []
            lb_docs = user_ref.collection('lorebooks').stream()
            for doc in lb_docs:
                lorebooks.append(doc.to_dict())
            
            return {
                'userId': user_id,
                'characters': characters,
                'lorebooks': lorebooks,
                'syncTime': int(datetime.now().timestamp() * 1000)
            }
        except Exception as e:
            raise Exception(f"下載失敗: {str(e)}")
    
    def get_status(self, user_id):
        """獲取同步狀態"""
        if not self.db:
            raise Exception("Firestore 未初始化")
        
        try:
            user_ref = self.db.collection('users').document(user_id)
            user_doc = user_ref.get()
            
            if not user_doc.exists:
                return {
                    'characters': 0,
                    'lorebooks': 0,
                    'lastSync': None
                }
            
            user_data = user_doc.to_dict()
            last_sync = user_data.get('lastSync')
            
            return {
                'characters': user_data.get('characterCount', 0),
                'lorebooks': user_data.get('lorebookCount', 0),
                'lastSync': int(last_sync.timestamp() * 1000) if last_sync else None
            }
        except Exception as e:
            raise Exception(f"獲取狀態失敗: {str(e)}")
    
    def clear(self, user_id):
        """清空數據"""
        if not self.db:
            raise Exception("Firestore 未初始化")
        
        try:
            user_ref = self.db.collection('users').document(user_id)
            
            # 刪除角色卡
            char_docs = user_ref.collection('characters').stream()
            for doc in char_docs:
                doc.reference.delete()
            
            # 刪除世界書
            lb_docs = user_ref.collection('lorebooks').stream()
            for doc in lb_docs:
                doc.reference.delete()
            
            # 刪除用戶文檔
            user_ref.delete()
            
            return {'success': True}
        except Exception as e:
            raise Exception(f"清空失敗: {str(e)}")


class CloudSyncManager:
    """雲端同步管理器"""
    
    def __init__(self):
        self.providers = {}
        self.config = self._load_config()
        self._init_providers()
    
    def _load_config(self):
        """加載配置"""
        config_path = 'cloud_config.json'
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _init_providers(self):
        """初始化提供者"""
        # Google Cloud Storage
        if 'gcs' in self.config:
            try:
                gcs_config = self.config['gcs']
                self.providers['gcs'] = GoogleCloudStorageProvider(
                    credentials_path=gcs_config.get('credentials_path'),
                    bucket_name=gcs_config.get('bucket_name')
                )
            except Exception as e:
                print(f"GCS 初始化失敗: {e}")
        
        # Firestore
        if 'firestore' in self.config:
            try:
                fs_config = self.config['firestore']
                self.providers['firestore'] = FirestoreProvider(
                    credentials_path=fs_config.get('credentials_path')
                )
            except Exception as e:
                print(f"Firestore 初始化失敗: {e}")
    
    def get_provider(self, provider_type):
        """獲取提供者"""
        return self.providers.get(provider_type)
    
    def list_providers(self):
        """列出可用的提供者"""
        return list(self.providers.keys())
