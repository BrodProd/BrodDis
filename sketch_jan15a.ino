#include <TFT_eSPI.h>
#include <SPI.h>

TFT_eSPI tft = TFT_eSPI();

// ============ РАБОЧАЯ ФОРМУЛА КОРРЕКЦИИ ============
uint16_t FIX_YOUR_DISPLAY(uint16_t rgb565) {
    uint16_t color = rgb565;
    
    // 1. Инверсия ДО преобразования
    color = ~color;
    
    // 2. Извлекаем компоненты RGB565
    uint8_t r = (color >> 11) & 0x1F;  // 5 бит красного
    uint8_t g = (color >> 5) & 0x3F;   // 6 бит зеленого
    uint8_t b = color & 0x1F;          // 5 бит синего
    
    // 3. РЕЖИМ 6: Инверсия каждого канала отдельно
    uint8_t new_r = 31 - r;    // Инвертируем красный
    uint8_t new_g = 63 - g;    // Инвертируем зеленый
    uint8_t new_b = 31 - b;    // Инвертируем синий
    
    // 4. Собираем обратно в RGB565
    uint16_t result = (new_r << 11) | (new_g << 5) | new_b;
    
    // 5. Инверсия ПОСЛЕ преобразования
    result = ~result;
    
    return result;
}

// Глобальные переменные
uint8_t displayRotation = 3;  // Текущий поворот (0, 1, 2, 3)
bool gifMode = false;

// УМЕНЬШЕННЫЙ БУФЕР - только для одной строки (240 пикселей)
uint16_t lineBuffer[240];

void setup() {
    Serial.begin(2000000);  // Высокая скорость для быстрых GIF
    
    // Инициализация дисплея
    tft.init();
    tft.setRotation(displayRotation);
    tft.setSwapBytes(true);
    tft.fillScreen(TFT_BLACK);
    
    delay(500);
    
    Serial.println("READY");
    Serial.println("Display: Mode 6 fix - Optimized for GIF");
    Serial.println("Baud: 2000000");
    Serial.println("Commands: CLEAR, TEST, COLOR, ROTATION, IMAGE_RAW, GIF_FAST");
}

void loop() {
    if (Serial.available()) {
        String cmd = Serial.readStringUntil('\n');
        cmd.trim();
        
        if (cmd == "CLEAR") {
            tft.fillScreen(FIX_YOUR_DISPLAY(tft.color565(0, 0, 0)));
            Serial.println("OK");
        }
        else if (cmd == "TEST") {
            quickColorTest();
        }
        else if (cmd.startsWith("COLOR")) {
            // Тест цвета: COLOR 255 0 0
            int firstSpace = cmd.indexOf(' ');
            int secondSpace = cmd.indexOf(' ', firstSpace + 1);
            int thirdSpace = cmd.indexOf(' ', secondSpace + 1);
            
            if (thirdSpace > 0) {
                int r = cmd.substring(firstSpace + 1, secondSpace).toInt();
                int g = cmd.substring(secondSpace + 1, thirdSpace).toInt();
                int b = cmd.substring(thirdSpace + 1).toInt();
                
                uint16_t color = tft.color565(r, g, b);
                uint16_t fixed = FIX_YOUR_DISPLAY(color);
                tft.fillScreen(fixed);
                
                Serial.print("OK (");
                Serial.print(r);
                Serial.print(",");
                Serial.print(g);
                Serial.print(",");
                Serial.print(b);
                Serial.println(")");
            }
        }
        else if (cmd.startsWith("ROTATION")) {
            // Изменить поворот: ROTATION 0, ROTATION 1, ROTATION 2, ROTATION 3
            int spaceIdx = cmd.indexOf(' ');
            if (spaceIdx > 0) {
                uint8_t newRotation = cmd.substring(spaceIdx + 1).toInt();
                if (newRotation <= 3) {
                    displayRotation = newRotation;
                    tft.setRotation(displayRotation);
                    tft.fillScreen(FIX_YOUR_DISPLAY(tft.color565(0, 0, 0)));
                    
                    Serial.print("Rotation set to: ");
                    Serial.println(displayRotation);
                }
            }
        }
        else if (cmd == "IMAGE_RAW") {
            receiveImage();
        }
        else if (cmd == "GIF_FAST") {
            gifMode = true;
            receiveFastGif();
            gifMode = false;
        }
        else if (cmd == "GIF_STOP") {
            // Просто выходим из GIF режима
            gifMode = false;
            Serial.println("GIF_STOPPED");
        }
        else if (cmd == "HELP") {
            Serial.println("=== AVAILABLE COMMANDS ===");
            Serial.println("CLEAR                    - Clear screen");
            Serial.println("TEST                     - Quick color test");
            Serial.println("COLOR r g b             - Fill with color");
            Serial.println("ROTATION n              - Set rotation (0-3)");
            Serial.println("IMAGE_RAW               - Send image (normal)");
            Serial.println("GIF_FAST                - Send GIF (FAST mode)");
        }
        else {
            Serial.println("ERROR: Unknown command");
        }
    }
}

void quickColorTest() {
    Serial.println("=== QUICK TEST ===");
    
    // Быстрый тест 4 основных цветов
    tft.fillScreen(FIX_YOUR_DISPLAY(tft.color565(255, 0, 0)));   // Красный
    delay(500);
    tft.fillScreen(FIX_YOUR_DISPLAY(tft.color565(0, 255, 0)));   // Зеленый
    delay(500);
    tft.fillScreen(FIX_YOUR_DISPLAY(tft.color565(0, 0, 255)));   // Синий
    delay(500);
    tft.fillScreen(FIX_YOUR_DISPLAY(tft.color565(255, 255, 255))); // Белый
    delay(500);
    tft.fillScreen(FIX_YOUR_DISPLAY(tft.color565(0, 0, 0)));     // Черный
    
    Serial.println("=== TEST COMPLETE ===");
}

void receiveImage() {
    Serial.println("READY_FOR_IMAGE");
    
    // Ждем команду SEND_IMAGE
    if (!waitForCommand("SEND_IMAGE", 3000)) {
        Serial.println("TIMEOUT");
        return;
    }
    
    Serial.println("START_TRANSFER");
    
    for (int y = 0; y < 320; y++) {
        // Читаем строку (240 пикселей * 2 байта)
        int bytesRead = 0;
        while (bytesRead < 480) {
            if (Serial.available()) {
                bytesRead += Serial.readBytes(
                    ((uint8_t*)lineBuffer) + bytesRead,
                    480 - bytesRead
                );
            }
            delay(1);
        }
        
        // Применяем коррекцию к каждому пикселю
        for (int x = 0; x < 240; x++) {
            lineBuffer[x] = FIX_YOUR_DISPLAY(lineBuffer[x]);
        }
        
        // Отображаем строку
        tft.pushImage(0, y, 240, 1, lineBuffer);
        
        if (y % 64 == 0) {
            Serial.print("PROGRESS:");
            Serial.println(y);
        }
    }
    
    Serial.println("IMAGE_COMPLETE");
}

// ============ БЫСТРЫЙ РЕЖИМ ДЛЯ GIF ============
void receiveFastGif() {
    Serial.println("GIF_FAST_READY");
    
    while (gifMode) {
        // Ждем команду начала кадра
        if (Serial.available()) {
            String cmd = Serial.readStringUntil('\n');
            cmd.trim();
            
            if (cmd == "SEND_FRAME") {
                // Принимаем и отображаем кадр построчно
                unsigned long frameStart = millis();
                
                for (int y = 0; y < 320; y++) {
                    // Быстро читаем строку
                    int bytesRead = 0;
                    unsigned long lineStart = millis();
                    
                    while (bytesRead < 480 && (millis() - lineStart < 100)) {
                        if (Serial.available()) {
                            bytesRead += Serial.readBytes(
                                ((uint8_t*)lineBuffer) + bytesRead,
                                480 - bytesRead
                            );
                        }
                    }
                    
                    if (bytesRead == 480) {
                        // Быстро преобразуем цвета
                        for (int x = 0; x < 240; x++) {
                            lineBuffer[x] = FIX_YOUR_DISPLAY(lineBuffer[x]);
                        }
                        
                        // Быстро отображаем строку
                        tft.pushImage(0, y, 240, 1, lineBuffer);
                    }
                }
                
                unsigned long frameTime = millis() - frameStart;
                Serial.print("FRAME_OK ");
                Serial.println(frameTime);
                
            }
            else if (cmd == "GIF_STOP") {
                Serial.println("GIF_STOPPED");
                gifMode = false;
                break;
            }
            else if (cmd.length() > 0) {
                // Другая команда - выходим из режима GIF
                Serial.println("EXITING_GIF_MODE");
                gifMode = false;
                break;
            }
        }
        
        // Короткая задержка для уменьшения нагрузки на процессор
        delay(1);
    }
    
    // Выходим из GIF режима
    gifMode = false;
    Serial.println("GIF_MODE_EXITED");
}

bool waitForCommand(const char* expectedCmd, unsigned long timeout) {
    unsigned long startTime = millis();
    
    while (millis() - startTime < timeout) {
        if (Serial.available()) {
            String response = Serial.readStringUntil('\n');
            response.trim();
            
            if (response == expectedCmd) {
                return true;
            }
        }
        delay(10);
    }
    
    return false;
}
