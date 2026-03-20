from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import json
import os

app = FastAPI(title="Туристическое агентство", description="API для управления турами")

DATA_FILE = "tours.json"


# Модель тура
class Tour(BaseModel):
    id: int
    country: str
    city: str
    price: float
    duration: int  # длительность в днях
    hotel: str


# Модель для создания/обновления тура (без id)
class TourCreate(BaseModel):
    country: str
    city: str
    price: float
    duration: int
    hotel: str


# Функции для работы с JSON файлом
def read_tours():
    """Чтение туров из файла"""
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def write_tours(tours):
    """Запись туров в файл"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(tours, f, indent=4, ensure_ascii=False)


# Корневой эндпоинт
@app.get("/")
async def root():
    return {"message": "Добро пожаловать в API туристического агентства!", "docs": "/docs"}


# GET все туры с сортировкой и фильтрацией
@app.get("/tours", response_model=List[Tour])
async def get_tours(
        sorting: Optional[str] = Query(None, description="Сортировка: asc - по возрастанию, desc - по убыванию"),
        country: Optional[str] = Query(None, description="Фильтрация по стране")
):
    tours = read_tours()

    # Фильтрация по стране
    if country:
        tours = [tour for tour in tours if tour['country'].lower() == country.lower()]

    # Сортировка по названию страны
    if sorting == "asc":
        tours = sorted(tours, key=lambda x: x['country'])
    elif sorting == "desc":
        tours = sorted(tours, key=lambda x: x['country'], reverse=True)

    return tours


# GET тур по ID
@app.get("/tours/{tour_id}", response_model=Tour)
async def get_tour(tour_id: int):
    tours = read_tours()
    for tour in tours:
        if tour['id'] == tour_id:
            return tour
    raise HTTPException(status_code=404, detail="Тур не найден")


# POST создание нового тура
@app.post("/tours", response_model=Tour, status_code=201)
async def create_tour(tour: TourCreate):
    tours = read_tours()

    # Генерация нового ID
    new_id = max([t['id'] for t in tours], default=0) + 1

    new_tour = Tour(
        id=new_id,
        country=tour.country,
        city=tour.city,
        price=tour.price,
        duration=tour.duration,
        hotel=tour.hotel
    )

    tours.append(new_tour.dict())
    write_tours(tours)
    return new_tour


# PUT обновление тура
@app.put("/tours/{tour_id}", response_model=Tour)
async def update_tour(tour_id: int, updated_tour: TourCreate):
    tours = read_tours()

    for i, tour in enumerate(tours):
        if tour['id'] == tour_id:
            tours[i] = {
                "id": tour_id,
                "country": updated_tour.country,
                "city": updated_tour.city,
                "price": updated_tour.price,
                "duration": updated_tour.duration,
                "hotel": updated_tour.hotel
            }
            write_tours(tours)
            return tours[i]

    raise HTTPException(status_code=404, detail="Тур не найден")


# DELETE удаление тура
@app.delete("/tours/{tour_id}")
async def delete_tour(tour_id: int):
    tours = read_tours()

    for i, tour in enumerate(tours):
        if tour['id'] == tour_id:
            deleted_tour = tours.pop(i)
            write_tours(tours)
            return {"message": f"Тур в {deleted_tour['country']} успешно удален"}

    raise HTTPException(status_code=404, detail="Тур не найден")


# Дополнительный эндпоинт: получить все доступные страны
@app.get("/countries")
async def get_countries():
    tours = read_tours()
    countries = list(set([tour['country'] for tour in tours]))
    return {"countries": sorted(countries)}


# Дополнительный эндпоинт: фильтрация по цене
@app.get("/tours/filter/price")
async def filter_by_price(
        min_price: float = Query(0, description="Минимальная цена"),
        max_price: float = Query(float('inf'), description="Максимальная цена")
):
    tours = read_tours()
    filtered = [tour for tour in tours if min_price <= tour['price'] <= max_price]
    return filtered

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)