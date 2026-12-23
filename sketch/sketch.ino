
#include <Arduino_LED_Matrix.h>
#include <Arduino_RouterBridge.h>

// ==========================================
// AI 智慧熱量分析器
// Arduino UNO Q LED Matrix
// 8 x 13，一次顯示完整熱量
// ==========================================

Arduino_LED_Matrix matrix;

uint8_t frame[104] = {0};

int currentCalories = 0;

// 3 x 5 數字字型
// 每個數字 5 列、每列 3 個 LED
const uint8_t font[10][5][3] = {
    {
        {1,1,1},
        {1,0,1},
        {1,0,1},
        {1,0,1},
        {1,1,1}
    },
    {
        {0,1,0},
        {1,1,0},
        {0,1,0},
        {0,1,0},
        {1,1,1}
    },
    {
        {1,1,1},
        {0,0,1},
        {1,1,1},
        {1,0,0},
        {1,1,1}
    },
    {
        {1,1,1},
        {0,0,1},
        {1,1,1},
        {0,0,1},
        {1,1,1}
    },
    {
        {1,0,1},
        {1,0,1},
        {1,1,1},
        {0,0,1},
        {0,0,1}
    },
    {
        {1,1,1},
        {1,0,0},
        {1,1,1},
        {0,0,1},
        {1,1,1}
    },
    {
        {1,1,1},
        {1,0,0},
        {1,1,1},
        {1,0,1},
        {1,1,1}
    },
    {
        {1,1,1},
        {0,0,1},
        {0,1,0},
        {0,1,0},
        {0,1,0}
    },
    {
        {1,1,1},
        {1,0,1},
        {1,1,1},
        {1,0,1},
        {1,1,1}
    },
    {
        {1,1,1},
        {1,0,1},
        {1,1,1},
        {0,0,1},
        {1,1,1}
    }
};


// ==========================================
// 將數字畫到 LED 點陣
// ==========================================

void displayCalories(int calories) {

    if (calories < 0) {
        calories = 0;
    }

    if (calories > 999) {
        Serial.println("熱量超過999 kcal，點陣以999顯示");
        calories = 999;
    }

    currentCalories = calories;

    // 清空畫面
    memset(frame, 0, sizeof(frame));

    // 將熱量轉成文字
    char number[5];

    snprintf(number, sizeof(number), "%d", calories);

    int digitCount = strlen(number);

    // 每個數字寬3格，數字間隔1格
    int totalWidth = digitCount * 3 + (digitCount - 1);

    // 水平置中
    int startCol = (13 - totalWidth) / 2;

    // 垂直置中
    int startRow = 1;

    // 同時繪製所有數字
    for (int d = 0; d < digitCount; d++) {

        int digit = number[d] - '0';

        int digitStartCol = startCol + d * 4;

        for (int row = 0; row < 5; row++) {

            for (int col = 0; col < 3; col++) {

                if (font[digit][row][col] == 1) {

                    int x = digitStartCol + col;
                    int y = startRow + row;

                    frame[y * 13 + x] = 1;
                }
            }
        }
    }

    // 一次更新整個點陣
    matrix.draw(frame);

    Serial.print("目前顯示熱量：");
    Serial.print(currentCalories);
    Serial.println(" kcal");
}


// ==========================================
// 接收 Python 傳送的熱量
// ==========================================

void receiveCalories(int calories) {

    displayCalories(calories);

}


// ==========================================
// 初始化
// ==========================================

void setup() {

    Serial.begin(115200);

    // 啟動 LED Matrix
    matrix.begin();

    matrix.setGrayscaleBits(1);

    // 啟動 Bridge
    Bridge.begin();

    // 註冊 Python 呼叫函式
    Bridge.provide_safe(
        "display_calories",
        receiveCalories
    );

    // 開機初始畫面
    displayCalories(0);

    Serial.println("==============================");
    Serial.println("AI 智慧熱量分析器啟動完成");
    Serial.println("LED Matrix：8 x 13");
    Serial.println("顯示模式：完整數字、固定畫面");
    Serial.println("等待 Gemini 分析結果...");
    Serial.println("==============================");
}


// ==========================================
// 主迴圈
// 不進行輪播，維持最後一次顯示結果
// ==========================================

void loop() {

    // 等待 Python 傳送新的熱量
}
