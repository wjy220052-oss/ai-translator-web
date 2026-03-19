from flask import Flask, render_template, request, jsonify
import requests
import json
import os
from datetime import datetime

app = Flask(__name__)

API_KEY = "921880b8d2e04f35a9d3c2fbc55076f2.gegtdEknOYaBB0cb"
API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

HISTORY_FILE = "history.json"

LANGUAGE_MAP = {
    "zh": "中文",
    "en": "英文",
    "ja": "日文",
    "ko": "韩文",
    "fr": "法文",
    "de": "德文",
    "es": "西班牙文"
}


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def call_ai_translate(text, target_language):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = f"""
你是一个翻译助手。

请先自动判断用户输入内容的语言，再把它翻译成{target_language}。
只返回翻译结果，不要解释，不要加引号，不要补充说明。

用户输入：
{text}
"""

    data = {
        "model": "glm-4-flash",
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.2
    }

    response = requests.post(API_URL, headers=headers, json=data, timeout=30)

    if response.status_code != 200:
        return None, f"接口请求失败：{response.text}"

    result = response.json()

    try:
        answer = result["choices"][0]["message"]["content"].strip()
        return answer, None
    except Exception:
        return None, f"返回数据解析失败：{result}"

## 进入页面后可以看到的内容
@app.route("/")
def index():
    history = load_history()
    history = list(reversed(history))
    return render_template("index.html", history=history, languages=LANGUAGE_MAP)


@app.route("/translate", methods=["POST"])
def translate():
    data = request.get_json()

    text = data.get("text", "").strip()
    target_lang_code = data.get("target_lang", "zh")

    if not text:
        return jsonify({"success": False, "error": "请输入要翻译的内容"})

    target_language = LANGUAGE_MAP.get(target_lang_code, "中文")

    translated_text, error = call_ai_translate(text, target_language)

    if error:
        return jsonify({"success": False, "error": error})

    history = load_history()

    record = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_text": text,
        "target_language": target_language,
        "translated_text": translated_text
    }

    history.append(record)
    save_history(history)

    return jsonify({
        "success": True,
        "translated_text": translated_text,
        "record": record
    })


@app.route("/history", methods=["GET"])
def get_history():
    history = load_history()
    return jsonify(list(reversed(history)))


@app.route("/clear_history", methods=["POST"])
def clear_history():
    save_history([])
    return jsonify({"success": True})


if __name__ == "__main__":
    if not os.path.exists(HISTORY_FILE):
        save_history([])
    app.run(debug=True)