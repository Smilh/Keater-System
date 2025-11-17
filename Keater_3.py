from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
import webbrowser
import threading
import time
import base64
import sys 
from datetime import datetime

# ----------------------------------------------------
# 1. 路径和配置设置
# ----------------------------------------------------

try:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))

IMAGE_SUB_FOLDER = 'attachments' 
IMAGE_FULL_PATH = os.path.join(SCRIPT_DIR, IMAGE_SUB_FOLDER)
TODO_FILE = os.path.join(SCRIPT_DIR, 'todo_list.json')

# ----------------------------------------------------

# Flask 应用初始化
app = Flask(__name__, static_folder=IMAGE_SUB_FOLDER, static_url_path='/attachments')
CORS(app) 

# ====================================================
# 2. 笔记文件和图片 API (原有逻辑)
# ====================================================

@app.route('/save_image', methods=['POST'])
def save_image():
    # ... (图片保存逻辑) ...
    data = request.json
    image_data = data.get('image_data')
    image_name = data.get('image_name')

    if not image_data or not image_name:
        return jsonify({'error': 'Invalid request'}), 400

    try:
        image_data = base64.b64decode(image_data)
        os.makedirs(IMAGE_FULL_PATH, exist_ok=True)
        image_path = os.path.join(IMAGE_FULL_PATH, image_name)
        with open(image_path, 'wb') as img_file:
            img_file.write(image_data)
        return jsonify({'status': 'success', 'message': 'Image saved successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/update_json', methods=['POST'])
def update_json():
    # ... (JSON 更新逻辑) ...
    data = request.json
    file_name = data.get('file_path')
    updated_content = data.get('updated_content')

    if not file_name or not updated_content:
        return jsonify({'error': 'Invalid request'}), 400

    try:
        absolute_file_path = os.path.join(SCRIPT_DIR, file_name)
        with open(absolute_file_path, 'w', encoding='utf-8') as f:
            json.dump(updated_content, f, ensure_ascii=False, indent=4)
        return jsonify({'status': 'success', 'message': f'File updated successfully at {absolute_file_path}'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ====================================================
# 3. To-Do List 本地存储 API
# ====================================================

def load_todos():
    """从文件中加载待办事项，如果文件不存在或无效则返回空列表"""
    if os.path.exists(TODO_FILE):
        with open(TODO_FILE, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
                return data if isinstance(data, list) else [] 
            except json.JSONDecodeError:
                return []
    return []

def save_todos(todos):
    """保存待办事项到文件"""
    with open(TODO_FILE, 'w', encoding='utf-8') as f:
        json.dump(todos, f, ensure_ascii=False, indent=4)
@app.route('/api/todo', methods=['GET', 'POST', 'PUT', 'DELETE'])
def handle_todos():
    """处理待办事项的 CRUD 操作"""
    todos = load_todos()

    if request.method == 'GET':
        return jsonify(todos)
    
    elif request.method == 'POST':
        data = request.get_json()
        if 'text' not in data:
            return jsonify({"error": "Missing 'text' for new todo"}), 400
        
        new_todo = {
            "id": datetime.now().strftime("%Y%m%d%H%M%S") + str(len(todos)), 
            "text": data['text'],
            "checked": False
        }
        todos.append(new_todo)
        save_todos(todos)
        return jsonify(new_todo), 201

    elif request.method == 'PUT':
        data = request.get_json()
        todo_id = data.get('id')
        
        if not todo_id:
            return jsonify({"error": "Missing 'id' for update"}), 400

        found = False
        for todo in todos:
            if todo['id'] == todo_id:
                if 'checked' in data:
                    todo['checked'] = data['checked']
                found = True
                break
        
        if found:
            save_todos(todos)
            return jsonify({"message": "Todo updated successfully"}), 200
        else:
            return jsonify({"error": "Todo not found"}), 404



# ====================================================
# 3. To-Do List 本地存储 API
# ====================================================

# ... (load_todos 和 save_todos 函数保持不变) ...

def handle_todos():
    """处理待办事项的 CRUD 操作"""
    # 每次请求时重新加载最新的 todos 列表
    todos = load_todos()

    if request.method == 'GET':
        return jsonify(todos)
    
    elif request.method == 'POST':
        # ... (POST 逻辑保持不变) ...
        data = request.get_json()
        if 'text' not in data:
             return jsonify({"error": "Missing 'text' for new todo"}), 400
        
        new_todo = {
             # 保持你原有的 ID 生成逻辑，但请注意我在前面提到的潜在风险
             "id": datetime.now().strftime("%Y%m%d%H%M%S") + str(len(todos)), 
             "text": data['text'],
             "checked": False
        }
        todos.append(new_todo)
        save_todos(todos)
        return jsonify(new_todo), 201

    elif request.method == 'PUT':
        # ... (PUT 逻辑保持不变) ...
        data = request.get_json()
        todo_id = data.get('id')
        
        if not todo_id:
             return jsonify({"error": "Missing 'id' for update"}), 400

        found = False
        for todo in todos:
             if todo['id'] == todo_id:
                 if 'checked' in data:
                     todo['checked'] = data['checked']
                 found = True
                 break
        
        if found:
             save_todos(todos)
             return jsonify({"message": "Todo updated successfully"}), 200
        else:
             return jsonify({"error": "Todo not found"}), 404
             
    elif request.method == 'DELETE': # <--- 新增的删除逻辑
        data = request.get_json()
        todo_id = data.get('id')
        
        if not todo_id:
            return jsonify({"error": "Missing 'id' for deletion"}), 400

        initial_length = len(todos)
        
        # 使用列表推导式创建一个新的列表，排除掉 ID 匹配的待办事项
        updated_todos = [todo for todo in todos if todo['id'] != todo_id]
        
        if len(updated_todos) < initial_length:
            save_todos(updated_todos)
            return jsonify({"message": "Todo deleted successfully"}), 200
        else:
            return jsonify({"error": "Todo not found"}), 404
        

# ====================================================
# 4. 启动逻辑
# ====================================================

def run_flask():
    app.run(debug=True, use_reloader=False, port=5005, threaded=True) 

if __name__ == '__main__':
    if not os.path.exists(TODO_FILE) or not load_todos():
        print(f"To-Do List 文件 {TODO_FILE} 不存在或为空，创建空的待办清单。")
        save_todos([])

    print("--- 尝试在新线程中启动 Flask 服务器 (端口 5005) ---")
    threading.Thread(target=run_flask).start()
    
    time.sleep(1.5) 
    print("--- 服务器启动完成，开始打开浏览器 ---")

    html_path = os.path.join(SCRIPT_DIR, 'Keater_3.html')
    
    webbrowser.open(f'file:///{html_path}')