
# ==========================================
# Arduino UNO Q
# AI 智慧熱量分析器
# Python Backend
# ==========================================

import json
import base64
import urllib.request
import urllib.error

from arduino.app_utils import App, Bridge
from arduino.app_bricks.web_ui import WebUI


# ==========================================
# 1. Gemini API 設定
# ==========================================

import os

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

GEMINI_MODEL = "gemini-2.5-flash"

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    + GEMINI_MODEL
    + ":generateContent"
)


# ==========================================
# 2. 建立 WebUI
# ==========================================

ui = WebUI()


# ==========================================
# 3. AI 分析提示詞
# ==========================================

PROMPT = """
你是一位專業的食物辨識與營養分析 AI。

請分析使用者提供的食物照片。

請完成以下工作：

1. 辨識照片中的所有食物。
2. 判斷每種食物的名稱。
3. 估算每種食物的份量，使用公克(g)。
4. 估算每種食物的熱量(kcal)。
5. 估算蛋白質、脂肪、碳水化合物。
6. 計算整份餐點的總熱量。
7. 提供簡短的營養分析。

重要規則：

- 只能分析圖片中實際看得到的食物。
- 不確定的食物必須標示為推測。
- 不可以假裝知道實際重量。
- 份量是視覺估計值。
- 熱量是估算值，不是實際檢測值。
- 如果無法辨識食物，請在 message 說明。
- 所有營養數值必須是數字。
- 請以繁體中文回答。

請嚴格按照以下 JSON 格式輸出，不要加入 Markdown：

{
    "success": true,
    "foods": [
        {
            "name": "白飯",
            "portion_g": 150,
            "calories_kcal": 210,
            "protein_g": 3.5,
            "fat_g": 0.5,
            "carbs_g": 46,
            "confidence": "高"
        }
    ],
    "total": {
        "calories_kcal": 210,
        "protein_g": 3.5,
        "fat_g": 0.5,
        "carbs_g": 46
    },
    "summary": "這份餐點以碳水化合物為主。",
    "message": "分析完成"
}
"""


# ==========================================
# 4. Gemini Vision API
# ==========================================

def analyze_with_gemini(image_base64, mime_type):

    if not GEMINI_API_KEY or "請填入" in GEMINI_API_KEY:
        raise ValueError("尚未設定 Gemini API Key")

    request_data = {

        "contents": [
            {
                "parts": [
                    {
                        "text": PROMPT
                    },
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": image_base64
                        }
                    }
                ]
            }
        ],

        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json"
        }

    }

    json_data = json.dumps(request_data).encode("utf-8")

    request = urllib.request.Request(

        GEMINI_URL,

        data=json_data,

        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY
        },

        method="POST"

    )

    print("正在連接 Gemini Vision API...")

    with urllib.request.urlopen(request, timeout=120) as response:

        response_text = response.read().decode("utf-8")

    result = json.loads(response_text)

    candidates = result.get("candidates", [])

    if not candidates:
        raise ValueError("Gemini 沒有回傳分析結果")

    parts = candidates[0].get("content", {}).get("parts", [])

    ai_text = ""

    for part in parts:

        if "text" in part:
            ai_text += part["text"]

    if not ai_text:
        raise ValueError("Gemini 回傳內容為空")

    analysis = json.loads(ai_text)

    return analysis


# ==========================================
# 5. 網頁圖片分析 API
# ==========================================

def analyze_food(payload: dict):

    try:

        print("================================")
        print("收到食物圖片")
        print("開始進行 AI 熱量分析")
        print("================================")

        # 取得 JSON Body
        image_base64 = payload.get("image_base64", "")

        mime_type = payload.get(
            "mime_type",
            "image/jpeg"
        )

        print("圖片格式：", mime_type)
        print("Base64 長度：", len(image_base64))

        # 檢查圖片
        if not image_base64:

            return {
                "success": False,
                "error": "沒有收到圖片"
            }

        # 限制圖片大小
        if len(image_base64) > 8 * 1024 * 1024:

            return {
                "success": False,
                "error": "圖片太大，請選擇較小的圖片"
            }

        # 檢查格式
        allowed_types = [
            "image/jpeg",
            "image/png",
            "image/webp"
        ]

        if mime_type not in allowed_types:

            return {
                "success": False,
                "error": "不支援的圖片格式"
            }

        # Base64 解碼檢查
        try:

            image_bytes = base64.b64decode(
                image_base64,
                validate=True
            )

        except Exception:

            return {
                "success": False,
                "error": "圖片資料格式錯誤"
            }

        if len(image_bytes) > 6 * 1024 * 1024:

            return {
                "success": False,
                "error": "圖片超過 6MB，請縮小圖片"
            }

        # ==================================
        # 呼叫 Gemini
        # ==================================

        analysis = analyze_with_gemini(
            image_base64,
            mime_type
        )

        if not analysis.get("success", False):

            raise ValueError(
                analysis.get("message", "AI 無法完成分析")
            )

        print("Gemini 分析完成")

        # ==================================
        # 取得總熱量
        # ==================================

        total = analysis.get("total", {})

        calories_value = total.get("calories_kcal")

        if calories_value is None:

            raise ValueError("Gemini 沒有提供總熱量")

        calories = int(round(float(calories_value)))

        if calories < 0:

            raise ValueError("熱量不能小於 0")

        # ==================================
        # 傳送熱量到 Arduino UNO Q
        # ==================================

        try:

            print("準備傳送熱量至 UNO Q...")

            Bridge.call(
                "display_calories",
                calories,
                timeout=10
            )

            print(
                "Arduino LED 已更新：",
                calories,
                "kcal"
            )

        except Exception as bridge_error:

            print(
                "LED 點陣傳送失敗：",
                str(bridge_error)
            )

            # Bridge 失敗不影響網頁分析結果

        # ==================================
        # 回傳網頁
        # ==================================

        print("分析流程完成")

        return analysis

    except urllib.error.HTTPError as e:

        error_detail = e.read().decode(
            "utf-8",
            errors="replace"
        )

        print("Gemini HTTP 錯誤：", e.code)

        print(error_detail)

        return {
            "success": False,
            "error": "Gemini API 錯誤，HTTP " + str(e.code),
            "detail": error_detail[:500]
        }

    except Exception as e:

        print("分析失敗：", str(e))

        return {
            "success": False,
            "error": str(e)
        }


# ==========================================
# 6. 註冊 WebUI API
# ==========================================

ui.expose_api(
    "POST",
    "/analyze",
    analyze_food
)


# ==========================================
# 7. 啟動 Arduino App
# ==========================================

if __name__ == "__main__":

    print("================================")
    print("AI 智慧熱量分析器")
    print("Arduino UNO Q")
    print("================================")

    print("Gemini Vision API 已設定")
    print("LED Matrix 固定數字顯示模式")
    print("WebUI 啟動中...")

    App.run()
