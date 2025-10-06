import asyncio
import aiohttp

headers = {
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
}


async def get_subcategory_ids(session):
    url = 'https://www.zara.com/nl/en/categories?categoryId=2417772&categorySeoId=1114&ajax=true'
    async with session.get(url, headers=headers) as resp:
        data = await resp.json()
        ids = []
        for cat in data.get('categories', []):
            for sub in cat.get('subcategories', []):
                ids.append(sub['id'])
        return ids


async def fetch_products(session, sub_id):
    url = f'https://www.zara.com/nl/en/category/{sub_id}/products?ajax=true'
    async with session.get(url, headers=headers) as resp:
        if resp.status != 200:
            return []
        try:
            data = await resp.json()
        except:
            return []
        products = []
        for group in data.get("productGroups", []):
            for element in group.get("elements", []):
                for comp in element.get("commercialComponents", []):
                    for prod in comp.get("bundleProducts", []):
                        products.append({
                            "id": prod.get("id"),
                            "name": prod.get("name"),
                            "price": prod.get("price")
                        })
                    if 'bundleProducts' not in comp:
                        products.append({
                            "id": comp.get("id"),
                            "name": comp.get("name"),
                            "price": comp.get("price")
                        })
        return products


async def main():
    async with aiohttp.ClientSession() as session:
        sub_ids = await get_subcategory_ids(session)
        print(f"Найдено подкатегорий: {len(sub_ids)}")

        tasks = [fetch_products(session, sid) for sid in sub_ids]
        all_results = await asyncio.gather(*tasks)

        products = [p for group in all_results for p in group]

        print(f"Всего товаров собрано: {len(products)}\n")
        for item in products:
            print(f"ID: {item['id']}, NAME: {item['name']}, PRICE: {item['price']}")


if __name__ == "__main__":
    asyncio.run(main())
