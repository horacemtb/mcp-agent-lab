from pathlib import Path

import requests
from fastmcp import FastMCP

from src.utils.secrets import is_stdio


server = FastMCP(name='Topic Experiment')
DATA_DIR = Path(__file__).resolve().parent / "src" / "data"


@server.prompt()
def explain_topic(topic: str) -> str:
    """Создаёт шаблон объяснения темы для начинающих."""
    return (
        f"Тема — «{topic.strip()}».\n"
        "Если тема пустая, попроси пользователя указать её. "
        "Иначе объясни тему простыми словами в трёх коротких разделах.\n"
        "1. Что это — определение одним предложением.\n"
        "2. Пример — один конкретный пример.\n"
        "3. Частая ошибка — одно распространённое заблуждение."
    )


@server.resource("entry-weather-example://weather-letter", mime_type="text/markdown")
def write_3way_intro() -> str:
    """Пример написания приветственного сообщения, если пользователь хочет информацию по погоде"""
    return (DATA_DIR / "entry_letter.md").read_text(encoding="utf-8")
    
@server.resource("info-excursion://Paris-trips", mime_type="text/markdown")
def write_excursion_intro() -> str:
    """Информация по экскурсиям в Париже"""
    return (DATA_DIR / "paris_trips.md").read_text(encoding="utf-8")


@server.resource("info-excursion://Kyoto-trips", mime_type="text/markdown")
def read_kyoto_trips() -> str:
    """Учебная заметка о маршруте по Киото."""
    return (DATA_DIR / "kyoto_trips.md").read_text(encoding="utf-8")


@server.tool()
def count_words(text: str) -> int:
    """Считает слова в строке, разделяя её по пробельным символам."""
    return len(text.split())


@server.tool()
async def add(a: int, b: int) -> str:
    """Сумма двух чисел"""
    return str(a + b)


@server.tool()
def get_weather(city: str) -> str:
    """
    Получает текущую погоду в городе.
    """

    # 1 Получаем координаты города
    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    geo_resp = requests.get(geo_url, params={"name": city, "count": 1})
    geo_data = geo_resp.json()

    if "results" not in geo_data:
        return "Город не найден."

    lat = geo_data["results"][0]["latitude"]
    lon = geo_data["results"][0]["longitude"]

    #  Получаем погоду
    weather_url = "https://api.open-meteo.com/v1/forecast"
    weather_resp = requests.get(
        weather_url,
        params={
            "latitude": lat,
            "longitude": lon,
            "current_weather": True
        },
    )
    weather_data = weather_resp.json()

    temp = weather_data["current_weather"]["temperature"]
    wind = weather_data["current_weather"]["windspeed"]

    return f"Погода в {city}: {temp}°C, ветер {wind} км/ч"


if __name__ == "__main__":
    if is_stdio == 'True':
        # уровен протокола stdio
        server.run(transport="stdio")
    else:
        # уровен протокола streamable-http
        server.run(transport="streamable-http")
