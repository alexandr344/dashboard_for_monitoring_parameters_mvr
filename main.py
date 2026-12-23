# Импортируем библиотеки
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
import uvicorn
import serial
import time
import json
import asyncio
import random

# Создаём приложение FastAPI
app = FastAPI()

# Говорим где лежат HTML-шаблоны
templates = Jinja2Templates(directory="templates")


# НАСТРОЙКА ПОРТА (измени под свой компьютер!)
# Windows: "COM3", "COM4" и т.д.
# Linux:   "/dev/ttyUSB0", "/dev/ttyACM0"
# Mac:     "/dev/cu.usbmodem14101"
SERIAL_PORT = "COM3"
BAUD_RATE = 9600  # скорость связи (должна совпадать с Arduino)

# Подключаемся к Arduino через USB
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print(f"✅ Подключено к {SERIAL_PORT}")
    time.sleep(2)  # ждём пока Arduino перезагрузится
except Exception as e:
    print(f"❌ Ошибка подключения: {e}")
    print("⚠️  Работаем в тестовом режиме (без датчика)")
    ser = None


# Функция чтения данных с датчика
def read_sensor():
    """Читает строку с Arduino и возвращает данные"""

    # Если Arduino не подключена — возвращаем тестовые данные
    if ser is None:
        return {
            "temperature": round(random.uniform(18, 35), 1),
            "flow_rate": round(random.uniform(5, 25), 1),
            "pressure": round(random.uniform(1, 6), 2),
        }

    # Читаем строку с Arduino
    try:
        line = ser.readline().decode("utf-8").strip()
        # Ожидаем формат: "25.3,12.5,3.42" (температура,расход,давление)
        parts = line.split(",")
        if len(parts) == 3:
            return {
                "temperature": float(parts[0]),
                "flow_rate": float(parts[1]),
                "pressure": float(parts[2]),
            }
    except Exception:
        pass

    # Если что-то пошло не так — возвращаем нули
    return {"temperature": 0, "flow_rate": 0, "pressure": 0}



# ГЛАВНАЯ СТРАНИЦА
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Показывает HTML-страницу дашборда"""
    # НОВЫЙ СИНТАКСИС для FastAPI 0.100+ и Starlette 0.28+
    return templates.TemplateResponse(request, "index.html")


# ПОТОК ДАННЫХ В РЕАЛЬНОМ ВРЕМЕНИ (SSE)
@app.get("/data")
async def sensor_stream():
    """Отправляет данные с датчика в браузер в реальном времени"""

    # Эта функция генерирует данные бесконечно
    async def generate():
        while True:
            # Читаем данные с датчика
            data = read_sensor()
            # Превращаем в JSON строку
            json_data = json.dumps(data)
            # Отправляем в браузер (формат SSE)
            # ВАЖНО: префикс "data: " обязателен для SSE!
            yield f"data: {json_data}\n\n"
            # Ждём 1 секунду перед следующим чтением
            await asyncio.sleep(1)

    # Возвращаем поток данных
    return StreamingResponse(generate(), media_type="text/event-stream")


# Запуск сервера
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
