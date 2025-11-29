#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
數據庫管理模塊 - SQLite
支持雲端數據同步
"""

import sqlite3
import json
import os
from datetime import datetime
from contextlib import contextmanager

class Database:
    def __init__(self, db_path='data/cloud_storage.db'):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """獲取數據庫連接（上下文管理器）"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def init_database(self):
        """初始化數據庫表"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 用戶表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    created_at INTEGER NOT NULL,
                    last_sync INTEGER NOT NULL
                )
            ''')
            
            # 角色卡表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS characters (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    data TEXT NOT NULL,
                    avatar TEXT,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')
            
            # 世界書表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS lorebooks (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    data TEXT NOT NULL,
                    updated_at INTEGER NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')
            
            # 正則腳本表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS regex_scripts (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    data TEXT NOT NULL,
                    updated_at INTEGER NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')
            
            # 設置表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    user_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    updated_at INTEGER NOT NULL,
                    PRIMARY KEY (user_id, key),
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')
            
            # 創建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_characters_user ON characters(user_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_lorebooks_user ON lorebooks(user_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_regex_user ON regex_scripts(user_id)')
    
    def ensure_user(self, user_id):
        """確保用戶存在"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
            if not cursor.fetchone():
                now = int(datetime.now().timestamp() * 1000)
                cursor.execute(
                    'INSERT INTO users (user_id, created_at, last_sync) VALUES (?, ?, ?)',
                    (user_id, now, now)
                )
    
    def update_last_sync(self, user_id):
        """更新最後同步時間"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            now = int(datetime.now().timestamp() * 1000)
            cursor.execute(
                'UPDATE users SET last_sync = ? WHERE user_id = ?',
                (now, user_id)
            )
    
    # ==================== 角色卡操作 ====================
    
    def save_character(self, user_id, character):
        """保存角色卡"""
        self.ensure_user(user_id)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO characters 
                (id, user_id, name, data, avatar, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                character['id'],
                user_id,
                character.get('name', '未命名'),
                json.dumps(character['data'], ensure_ascii=False),
                character.get('avatar'),
                character.get('createdAt', int(datetime.now().timestamp() * 1000)),
                character['updatedAt']
            ))
    
    def get_characters(self, user_id):
        """獲取用戶的所有角色卡"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, name, data, avatar, created_at, updated_at
                FROM characters WHERE user_id = ?
                ORDER BY updated_at DESC
            ''', (user_id,))
            
            characters = []
            for row in cursor.fetchall():
                characters.append({
                    'id': row['id'],
                    'name': row['name'],
                    'data': json.loads(row['data']),
                    'avatar': row['avatar'],
                    'createdAt': row['created_at'],
                    'updatedAt': row['updated_at']
                })
            return characters
    
    def delete_character(self, user_id, character_id):
        """刪除角色卡"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'DELETE FROM characters WHERE id = ? AND user_id = ?',
                (character_id, user_id)
            )
            return cursor.rowcount > 0
    
    # ==================== 世界書操作 ====================
    
    def save_lorebook(self, user_id, lorebook):
        """保存世界書"""
        self.ensure_user(user_id)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO lorebooks 
                (id, user_id, name, data, updated_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                lorebook['id'],
                user_id,
                lorebook.get('name', '未命名'),
                json.dumps(lorebook['data'], ensure_ascii=False),
                lorebook['updatedAt']
            ))
    
    def get_lorebooks(self, user_id):
        """獲取用戶的所有世界書"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, name, data, updated_at
                FROM lorebooks WHERE user_id = ?
                ORDER BY updated_at DESC
            ''', (user_id,))
            
            lorebooks = []
            for row in cursor.fetchall():
                lorebooks.append({
                    'id': row['id'],
                    'name': row['name'],
                    'data': json.loads(row['data']),
                    'updatedAt': row['updated_at']
                })
            return lorebooks
    
    # ==================== 同步操作 ====================
    
    def sync_upload(self, user_id, data):
        """上傳數據到雲端"""
        self.ensure_user(user_id)
        
        results = {
            'characters': 0,
            'lorebooks': 0,
            'errors': []
        }
        
        # 上傳角色卡
        if 'characters' in data:
            for char in data['characters']:
                try:
                    self.save_character(user_id, char)
                    results['characters'] += 1
                except Exception as e:
                    results['errors'].append(f"角色 {char.get('name')}: {str(e)}")
        
        # 上傳世界書
        if 'lorebooks' in data:
            for lorebook in data['lorebooks']:
                try:
                    self.save_lorebook(user_id, lorebook)
                    results['lorebooks'] += 1
                except Exception as e:
                    results['errors'].append(f"世界書 {lorebook.get('name')}: {str(e)}")
        
        self.update_last_sync(user_id)
        return results
    
    def sync_download(self, user_id):
        """從雲端下載數據"""
        return {
            'userId': user_id,
            'characters': self.get_characters(user_id),
            'lorebooks': self.get_lorebooks(user_id),
            'syncTime': int(datetime.now().timestamp() * 1000)
        }
    
    def get_sync_status(self, user_id):
        """獲取同步狀態"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    (SELECT COUNT(*) FROM characters WHERE user_id = ?) as char_count,
                    (SELECT COUNT(*) FROM lorebooks WHERE user_id = ?) as lorebook_count,
                    last_sync
                FROM users WHERE user_id = ?
            ''', (user_id, user_id, user_id))
            
            row = cursor.fetchone()
            if row:
                return {
                    'characters': row['char_count'],
                    'lorebooks': row['lorebook_count'],
                    'lastSync': row['last_sync']
                }
            return None
    
    def clear_user_data(self, user_id):
        """清空用戶數據"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM characters WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM lorebooks WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM regex_scripts WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM settings WHERE user_id = ?', (user_id,))
            return True
