from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import re
from gtts import gTTS
import webbrowser
import threading
import subprocess  # 用于检查音频文件是否损坏
import time
app = Flask(__name__)
CORS(app)

# 清理文本生成文件名的函数
def clean_and_format_filename(text, max_length=100):
    print(f"Original text: '{text}'")
    # 去除文件系统不支持的特殊字符
    cleaned_text = re.sub(r'[<>:"/\\|?*]', '', text)
    cleaned_text = cleaned_text.replace('_', '')  # 去除所有下划线

    # 去除标点符号，只保留字母、数字和空格
    cleaned_text = re.sub(r'[^\w\s]', '', cleaned_text)  # 这里应使用 cleaned_text
    words = cleaned_text.split()  # 分割成单词列表
    formatted_name = "_".join(words)  # 用下划线连接单词
    # 使用正则表达式将多个相邻的下划线替换为一个
    formatted_name = re.sub(r'_+', '_', formatted_name)
    if len(formatted_name) > max_length:
        # 如果文件名长度超过 max_length，则截断
        formatted_name = formatted_name[:max_length]
    return formatted_name



def extract_non_english_letters(text):
    # 保留非英文字母的字符
    return ''.join([char for char in text if not re.match(r'[A-Za-z]', char)])
def extract_non_chinese_characters(text):
    # 移除所有中文字符
    pattern = re.compile(r'[\u4e00-\u9fff]+')
    return pattern.sub('', text)

# 检查文本中是否包含中文字符的函数
def contains_chinese(text):
    # 中文字符的Unicode范围
    return re.search(r'[\u4e00-\u9fff]', text) is not None

# 生成音频的函数，生成或返回音频文件路径
def generate_audio(content_1, language_code):
    print(f"Generating audio for language: {language_code}")
    

    # 根据语言处理文本
    if language_code in ['zh-cn', 'ja']:
        # 对于中文或日语，提取非英文字母的部分
        processed_text = extract_non_english_letters(content_1)
    else:
        # 对于其他语言，提取非中文字符的部分
        processed_text = extract_non_chinese_characters(content_1)
    
    # 检查处理后的文本是否为空
    if not processed_text.strip():
        return {'error': '处理后的文本为空，无法生成音频'}
    
    # 音频存储路径（保持原有代码）
    desktop_path = os.path.join(os.path.expanduser("~"), "MyDesktop", "外语音频")
    folder_mapping = {
        'en': "英语音频",
        'en-uk': "英式英语",
        'es': "西班牙语音频",
        'fr': "法语音频",
        'ja': "日语音频",
        'ru': "俄语音频",
        'ko': "韩语音频",
        'zh-cn': "汉语音频",
        'de': "德语音频",
        'ar': "阿拉伯语音频"  # 新增阿拉伯语

    }
    # 根据语言代码选择相应的文件夹
    audio_folder_path = os.path.join(desktop_path, folder_mapping.get(language_code, "其他音频"))

    # 如果文件夹不存在，创建文件夹
    if not os.path.exists(audio_folder_path):
        os.makedirs(audio_folder_path)

    # 生成文件名
    file_name = clean_and_format_filename(processed_text)
    file_path = os.path.join(audio_folder_path, file_name + ".mp3")
    print(f"Audio file name: {file_name}")

    # 如果音频文件已存在，则直接返回该文件
    if os.path.exists(file_path):
        return file_path
    else:
        try:
            processed_text = processed_text.replace('_', '')
            # 使用 gTTS 生成音频并保存
            tts = gTTS(processed_text, lang=language_code)

            tts.save(file_path)
            """
            # 验证音频文件是否有效
            if not validate_audio_file(file_path):
                print("生成的音频文件无效或已损坏，正在删除...")
                os.remove(file_path)  # 删除无效文件
                return {'error': '音频生成失败，生成的音频文件无效'}"""
            return file_path
        except Exception as e:
            print(f"生成音频时出错: {e}")
            return {'error': '音频生成失败，请稍后重试'}
def validate_audio_file(file_path):
    """
    使用 ffprobe 检查音频文件是否有效。
    ffprobe 是 FFmpeg 的工具，用于检查媒体文件。
    """
    try:
        # 使用 ffprobe 检查文件的元数据
        command = [
            "ffprobe",
            "-v", "error",  # 仅输出错误
            "-show_entries", "format=duration",  # 检查文件是否有时长
            "-of", "default=noprint_wrappers=1:nokey=1",
            file_path
        ]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        duration = float(result.stdout.decode().strip())
        
        # 如果时长为 0，则文件无效
        if duration > 0:
            return True
        else:
            return False
    except Exception as e:
        print(f"验证音频文件时出错: {e}")
        return False

# API：生成或返回音频文件
@app.route('/generate_audio', methods=['POST'])
def generate_audio_api():
    data = request.json
    text = data.get('text', '')
    language = data.get('language', 'en')  # 默认语言为英语

    # 验证请求中的文本和语言
    if not text or not language:
        return jsonify({'error': 'Invalid request'}), 400

    # 支持的语言列表
    supported_languages = ['en', 'es', 'fr', 'ja', 'ru', 'ko', 'zh-cn', 'de','en-uk', 'ar']
    if language not in supported_languages:
        return jsonify({'error': '不支持的语言代码'}), 400

    # 生成或获取音频文件路径
    result = generate_audio(text, language)

    # 检查生成音频的结果
    if isinstance(result, dict) and 'error' in result:
        return jsonify(result), 400  # 返回错误信息

    # 返回音频文件给前端
    return send_file(result, mimetype="audio/mpeg")


# 获取指定语言目录下的音频文件列表
@app.route('/audio_files/<language>', methods=['GET'])
def list_audio_files(language):
    # 音频文件夹的映射
    folder_mapping = {
        'en': "英语音频",
        'en-uk': "英式英语",
        'es': "西班牙语音频",
        'fr': "法语音频",
        'ja': "日语音频",
        'ru': "俄语音频",
        'de': "德语音频",  # 添加德语文件夹
        'ko': "韩语音频",
        'zh-cn': "汉语音频",
        'ar':"阿拉伯语音频"
    }
    audio_folder_path = r'D:\MyDesktop\外语音频' 
    # 检查音频文件夹是否存在
    if not os.path.exists(audio_folder_path):
        return jsonify([])  # 如果文件夹不存在，返回空列表

    # 获取该语言文件夹中的所有 mp3 文件
    files = [f for f in os.listdir(audio_folder_path) if f.endswith('.mp3')]
    return jsonify(files)

# 启动 Flask 后自动在浏览器中打开 HTML 页面
def run_flask():
    app.run(debug=True, use_reloader=False)


@app.route('/')
def hello():
    return 'Flask 已启动'

def open_browser():
    time.sleep(1)  # 等 Flask 启动完
    html_path = os.path.join(os.getcwd(), 'Kexamer_2.html')
    webbrowser.open(f'file:///{html_path}')

if __name__ == '__main__':
    threading.Thread(target=open_browser).start()
    app.run(port=5001)