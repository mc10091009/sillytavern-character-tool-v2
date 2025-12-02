#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SillyTavern 角色卡編輯器 - Flask Web 應用
支援多用戶獨立會話
"""

from flask import Flask, render_template, request, jsonify, send_file, session
from flask_session import Session
import json
import base64
from PIL import Image
from PIL.PngImagePlugin import PngInfo
import io
import os
import secrets
import struct
import zlib
from database import Database
from cloud_sync import CloudSyncManager

app = Flask(__name__)
db = Database()
cloud_manager = CloudSyncManager()

# 配置
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = './flask_session'
app.config['SESSION_PERMANENT'] = False
app.config['SESSION_USE_SIGNER'] = True
app.config['SESSION_FILE_THRESHOLD'] = 100  # 最多 100 個 Session 文件
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 24 小時過期（秒）

# 初始化 Session
Session(app)

# 確保 session 目錄存在
os.makedirs('./flask_session', exist_ok=True)

def get_default_character():
    """獲取默認角色數據結構"""
    return {
        'name': '',
        'description': '',
        'personality': '',
        'scenario': '',
        'first_mes': '',
        'mes_example': '',
        'creator_notes': '',
        'system_prompt': '',
        'post_history_instructions': '',
        'alternate_greetings': [],
        'tags': [],
        'creator': '',
        'character_version': '',
        'character_book': {
            'name': '',
            'entries': []
        },
        'extensions': {
            'regex_scripts': [],
            'TavernHelper_scripts': []
        }
    }

@app.route('/')
def index():
    """主頁 - 工具導航"""
    return render_template('home.html')

@app.route('/character-editor')
def character_editor():
    """角色卡編輯器（數據存儲在瀏覽器）"""
    return render_template('index.html')

@app.route('/lorebook')
def lorebook():
    """世界書編輯器"""
    return render_template('lorebook.html')

@app.route('/regex')
def regex_editor():
    """正則腳本編輯器"""
    return render_template('regex.html')

@app.route('/test-png')
def test_png():
    """PNG 測試工具"""
    return render_template('test-png.html')

@app.route('/compare-format')
def compare_format():
    """格式對比工具"""
    return render_template('compare-format.html')

@app.route('/api/character', methods=['GET'])
def get_character():
    """獲取角色數據（純前端存儲，此 API 僅用於兼容）"""
    return jsonify({
        'success': True,
        'character': get_default_character(),
        'avatar': None,
        'message': '數據存儲在瀏覽器 localStorage 中'
    })

@app.route('/api/character', methods=['POST'])
def save_character():
    """保存角色數據（純前端存儲，此 API 僅用於兼容）"""
    return jsonify({
        'success': True,
        'message': '數據已保存到瀏覽器 localStorage'
    })

@app.route('/api/avatar', methods=['POST'])
def upload_avatar():
    """上傳頭像（轉換為 base64 返回給前端存儲）"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': '沒有上傳文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '文件名為空'}), 400
        
        # 讀取圖片並轉換為 base64
        image_data = file.read()
        base64_data = base64.b64encode(image_data).decode('utf-8')
        
        # 檢測圖片類型
        img = Image.open(io.BytesIO(image_data))
        img_format = img.format.lower()
        
        data_url = f"data:image/{img_format};base64,{base64_data}"
        
        return jsonify({
            'success': True,
            'avatar': data_url,
            'message': '頭像已轉換，請保存到瀏覽器'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/parse', methods=['POST'])
def parse_character():
    """解析角色卡 PNG"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': '沒有上傳文件'}), 400
        
        file = request.files['file']
        img_data = file.read()
        
        # 提取角色數據
        character_card = extract_chara_data(img_data)
        
        if not character_card:
            return jsonify({'error': '無法找到角色數據'}), 400
        
        # 兼容 V1/V2/V3 格式
        if character_card.get('spec') in ['chara_card_v2', 'chara_card_v3']:
            data = character_card['data']
        else:
            data = character_card
        
        # 保存到 session
        session['character_data'] = data
        
        # 保存頭像
        base64_data = base64.b64encode(img_data).decode('utf-8')
        session['avatar_data'] = f"data:image/png;base64,{base64_data}"
        session.modified = True
        
        return jsonify({
            'success': True,
            'data': data,
            'avatar': session['avatar_data']
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/export-png', methods=['POST'])
def export_png():
    """導出為 PNG"""
    try:
        data = request.json
        character = data.get('character')
        image_b64 = data.get('image')
        
        if not character:
            return jsonify({'error': '缺少角色數據'}), 400
        
        # 準備圖片
        if image_b64:
            if ',' in image_b64:
                image_b64 = image_b64.split(',')[1]
            image_data = base64.b64decode(image_b64)
            img = Image.open(io.BytesIO(image_data))
        else:
            # 創建默認圖片
            img = Image.new('RGB', (400, 600), color=(73, 109, 137))
        
        # 創建 V2 格式角色卡
        character_card = {
            'spec': 'chara_card_v2',
            'spec_version': '2.0',
            'data': character
        }
        
        # 嵌入數據到 PNG
        png_with_metadata = embed_chara_data(img, character_card)
        
        # 返回文件
        output = io.BytesIO(png_with_metadata)
        output.seek(0)
        
        filename = f"{character.get('name', 'character')}.png"
        
        return send_file(
            output,
            mimetype='image/png',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/export-json', methods=['POST'])
def export_json():
    """導出為 JSON"""
    try:
        data = request.json
        character = data.get('character')
        
        if not character:
            return jsonify({'error': '缺少角色數據'}), 400
        
        # 創建 V2 格式角色卡
        character_card = {
            'spec': 'chara_card_v2',
            'spec_version': '2.0',
            'data': character
        }
        
        # 返回 JSON
        json_str = json.dumps(character_card, ensure_ascii=False, indent=2)
        output = io.BytesIO(json_str.encode('utf-8'))
        output.seek(0)
        
        filename = f"{character.get('name', 'character')}.json"
        
        return send_file(
            output,
            mimetype='application/json',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clear', methods=['POST'])
def clear_session():
    """清空數據（純前端操作）"""
    return jsonify({
        'success': True,
        'message': '請在前端清空 localStorage'
    })

# ==================== 雲端同步 API ====================

@app.route('/api/sync/upload', methods=['POST'])
def sync_upload():
    """上傳數據到雲端"""
    try:
        data = request.json
        user_id = data.get('userId')
        
        if not user_id:
            return jsonify({'error': '缺少用戶 ID'}), 400
        
        results = db.sync_upload(user_id, data)
        
        return jsonify({
            'success': True,
            'results': results,
            'message': f"上傳成功：{results['characters']} 個角色，{results['lorebooks']} 個世界書"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sync/download', methods=['POST'])
def sync_download():
    """從雲端下載數據"""
    try:
        data = request.json
        user_id = data.get('userId')
        
        if not user_id:
            return jsonify({'error': '缺少用戶 ID'}), 400
        
        sync_data = db.sync_download(user_id)
        
        return jsonify({
            'success': True,
            'data': sync_data,
            'message': f"下載成功：{len(sync_data['characters'])} 個角色，{len(sync_data['lorebooks'])} 個世界書"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sync/status', methods=['POST'])
def sync_status():
    """獲取同步狀態"""
    try:
        data = request.json
        user_id = data.get('userId')
        
        if not user_id:
            return jsonify({'error': '缺少用戶 ID'}), 400
        
        status = db.get_sync_status(user_id)
        
        if status:
            return jsonify({
                'success': True,
                'status': status
            })
        else:
            return jsonify({
                'success': True,
                'status': {
                    'characters': 0,
                    'lorebooks': 0,
                    'lastSync': None
                }
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sync/clear', methods=['POST'])
def sync_clear():
    """清空雲端數據"""
    try:
        data = request.json
        user_id = data.get('userId')
        provider_type = data.get('provider', 'local')
        
        if not user_id:
            return jsonify({'error': '缺少用戶 ID'}), 400
        
        if provider_type == 'local':
            db.clear_user_data(user_id)
        else:
            provider = cloud_manager.get_provider(provider_type)
            if not provider:
                return jsonify({'error': f'不支持的提供者: {provider_type}'}), 400
            provider.clear(user_id)
        
        return jsonify({
            'success': True,
            'message': '雲端數據已清空'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cloud/providers', methods=['GET'])
def get_cloud_providers():
    """獲取可用的雲端提供者"""
    try:
        providers = [
            {
                'id': 'local',
                'name': '本地同步',
                'description': '數據存儲在服務器本地 SQLite 數據庫',
                'icon': '💾',
                'enabled': True
            }
        ]
        
        # 檢查 GCS
        if 'gcs' in cloud_manager.providers:
            providers.append({
                'id': 'gcs',
                'name': 'Google Cloud Storage',
                'description': '使用 Google Cloud Storage 存儲文件',
                'icon': '☁️',
                'enabled': True
            })
        
        # 檢查 Firestore
        if 'firestore' in cloud_manager.providers:
            providers.append({
                'id': 'firestore',
                'name': 'Google Firestore',
                'description': '使用 Google Firestore 實時數據庫',
                'icon': '🔥',
                'enabled': True
            })
        
        return jsonify({
            'success': True,
            'providers': providers
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cloud/upload', methods=['POST'])
def cloud_upload():
    """上傳到指定雲端提供者"""
    try:
        data = request.json
        user_id = data.get('userId')
        provider_type = data.get('provider', 'local')
        sync_data = data.get('data')
        
        if not user_id or not sync_data:
            return jsonify({'error': '缺少必要參數'}), 400
        
        if provider_type == 'local':
            results = db.sync_upload(user_id, sync_data)
        else:
            provider = cloud_manager.get_provider(provider_type)
            if not provider:
                return jsonify({'error': f'不支持的提供者: {provider_type}'}), 400
            results = provider.upload(user_id, sync_data)
        
        return jsonify({
            'success': True,
            'results': results
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cloud/download', methods=['POST'])
def cloud_download():
    """從指定雲端提供者下載"""
    try:
        data = request.json
        user_id = data.get('userId')
        provider_type = data.get('provider', 'local')
        
        if not user_id:
            return jsonify({'error': '缺少用戶 ID'}), 400
        
        if provider_type == 'local':
            sync_data = db.sync_download(user_id)
        else:
            provider = cloud_manager.get_provider(provider_type)
            if not provider:
                return jsonify({'error': f'不支持的提供者: {provider_type}'}), 400
            sync_data = provider.download(user_id)
        
        return jsonify({
            'success': True,
            'data': sync_data
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cloud/status', methods=['POST'])
def cloud_status():
    """獲取指定雲端提供者的狀態"""
    try:
        data = request.json
        user_id = data.get('userId')
        provider_type = data.get('provider', 'local')
        
        if not user_id:
            return jsonify({'error': '缺少用戶 ID'}), 400
        
        if provider_type == 'local':
            status = db.get_sync_status(user_id)
        else:
            provider = cloud_manager.get_provider(provider_type)
            if not provider:
                return jsonify({'error': f'不支持的提供者: {provider_type}'}), 400
            status = provider.get_status(user_id)
        
        return jsonify({
            'success': True,
            'status': status or {
                'characters': 0,
                'lorebooks': 0,
                'lastSync': None
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def extract_chara_data(png_data):
    """從 PNG 提取角色數據"""
    try:
        # 驗證 PNG 簽名
        png_signature = bytes([137, 80, 78, 71, 13, 10, 26, 10])
        if png_data[:8] != png_signature:
            return None
        
        # 查找 tEXt chunks
        i = 8
        while i < len(png_data) - 12:
            # 讀取 chunk 長度
            chunk_length = struct.unpack('>I', png_data[i:i+4])[0]
            
            # 讀取 chunk 類型
            chunk_type = png_data[i+4:i+8].decode('ascii', errors='ignore')
            
            if chunk_type == 'tEXt':
                # 讀取 chunk 數據
                chunk_data = png_data[i+8:i+8+chunk_length]
                
                # 查找 null 分隔符
                null_index = chunk_data.find(b'\x00')
                if null_index == -1:
                    i += 12 + chunk_length
                    continue
                
                # 提取 keyword
                keyword = chunk_data[:null_index].decode('latin-1')
                
                if keyword == 'chara':
                    # 提取數據
                    data_bytes = chunk_data[null_index+1:]
                    data_str = data_bytes.decode('latin-1')
                    
                    # 嘗試 base64 解碼
                    try:
                        decoded = base64.b64decode(data_str)
                        json_str = decoded.decode('utf-8')
                        return json.loads(json_str)
                    except:
                        # 嘗試直接解析
                        try:
                            return json.loads(data_str)
                        except:
                            pass
            
            if chunk_type == 'IEND':
                break
            
            i += 12 + chunk_length
        
        return None
    except Exception as e:
        print(f"Extract data error: {e}")
        return None

def embed_chara_data(img, character_card):
    """將角色數據嵌入 PNG"""
    try:
        # 轉換圖片為 PNG 格式
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # 保存為 PNG 到內存
        img_buffer = io.BytesIO()
        img.save(img_buffer, format='PNG')
        png_data = bytearray(img_buffer.getvalue())
        
        # 準備 chara 數據
        json_str = json.dumps(character_card, ensure_ascii=False)
        json_bytes = json_str.encode('utf-8')
        base64_data = base64.b64encode(json_bytes).decode('ascii')
        
        # 創建 tEXt chunk
        keyword = b'chara'
        text_data = base64_data.encode('latin-1')
        chunk_data = keyword + b'\x00' + text_data
        
        # 計算 CRC
        chunk_type = b'tEXt'
        crc_data = chunk_type + chunk_data
        crc = zlib.crc32(crc_data) & 0xffffffff
        
        # 構建完整 chunk
        chunk_length = len(chunk_data)
        chunk = struct.pack('>I', chunk_length) + chunk_type + chunk_data + struct.pack('>I', crc)
        
        # 查找 IEND chunk 位置
        iend_index = png_data.find(b'IEND')
        if iend_index == -1:
            return bytes(png_data)
        
        # 插入 tEXt chunk 在 IEND 之前
        iend_index -= 4  # 回退到長度字段
        result = png_data[:iend_index] + chunk + png_data[iend_index:]
        
        return bytes(result)
    except Exception as e:
        print(f"Embed data error: {e}")
        raise

if __name__ == '__main__':
    print("=" * 60)
    print("SillyTavern Character Tool")
    print("=" * 60)
    print("Server starting...")
    print("Visit: http://localhost:5000")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
