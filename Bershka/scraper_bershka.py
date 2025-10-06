import asyncio
import aiohttp
import json
from pprint import pprint

# === CONFIG ===
STORE_ID = "44009506"
SITE_ID = "40259534"
LOCALE = "en_US"
CAROUSEL_JSON_URL = "https://static.bershka.net/4/static/itxwebstandard/config/grid_carousel.json?t=20251005015202"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "application/json, text/plain, */*",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://www.bershka.com/",
    "Origin": "https://www.bershka.com",
}

async def fetch_json(session, url):
    try:
        async with session.get(url, headers=HEADERS) as resp:
            if resp.status == 200:
                return await resp.json()
            else:
                print(f" Ошибка {resp.status} при запросе: {url}")
                return None
    except Exception as e:
        print(f"Ошибка запроса: {url} -> {e}")
        return None

async def get_live_categories(session):
    carousel_data = await fetch_json(session, CAROUSEL_JSON_URL)
    if not carousel_data:
        return []

    tipologies = []
    for item in carousel_data:
        for c in item.get("carouselItems", []):
            tipologies.append(c["tipology"])
    return tipologies

async def check_category_exists(session, category_id):
    url = f"https://www.bershka.com/itxrest/3/catalog/store/{STORE_ID}/{SITE_ID}/category/{category_id}/product?showProducts=false&showNoStock=false&appId=1&languageId=-1&locale={LOCALE}"
    data = await fetch_json(session, url)
    if data and "gridElements" in data:
        return category_id, data
    return None, None

async def fetch_products_for_category(session, category_id):
    _, category_data = await check_category_exists(session, category_id)
    if not category_data:
        return []

    ccids = []
    for block in category_data.get("gridElements", []):
        ccids.extend(block.get("ccIds", []))

    if not ccids:
        return []

    product_ids = ",".join(str(i) for i in ccids)
    products_url = (
        f"https://www.bershka.com/itxrest/3/catalog/store/{STORE_ID}/{SITE_ID}/productsArray"
        f"?categoryId={category_id}&productIds={product_ids}&appId=1&languageId=-1&locale={LOCALE}"
    )

    products_data = await fetch_json(session, products_url)
    if not products_data:
        return []

    results = []
    for p in products_data.get("products", []):
        pid = p.get("id")
        name = p.get("name", "")
        price = None
        image = None

        # цена
        try:
            price = p["bundleProductSummaries"][0]["detail"]["colors"][0]["sizes"][0]["price"]
        except Exception:
            price = "N/A"

        # картинка
        try:
            image = p["xmedia"][0]["xmediaItems"][0]["medias"][0]["url"]
        except Exception:
            try:
                image = p["bundleProductSummaries"][0]["detail"]["colors"][0]["image"]["url"]
            except Exception:
                image = "N/A"

        results.append({
            "id": pid,
            "name": name,
            "price": price,
            "image": image,
            "bundleProductSummaries": p.get("bundleProductSummaries", [])
        })
    return results

async def main():
    async with aiohttp.ClientSession() as session:
        print("🔹 Получаем все tipology из carousel...")
        tipologies = await get_live_categories(session)
        print(f"Найдено tipology: {len(tipologies)}")

        all_products = []

        # Асинхронно обрабатываем все категории
        tasks = [fetch_products_for_category(session, t) for t in tipologies]
        results_list = await asyncio.gather(*tasks)

        for r in results_list:
            all_products.extend(r)

        print(f"\nВсего товаров собрано: {len(all_products)}")

        # Сохраняем JSON
        with open("bershka_full_products.json", "w", encoding="utf-8") as f:
            json.dump(all_products, f, ensure_ascii=False, indent=2)

        print("Данные сохранены в bershka_full_products.json")
        pprint(all_products[:5])  # первые 5 для проверки

# Запуск
if __name__ == "__main__":
    asyncio.run(main())
