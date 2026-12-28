import asyncio

from ingestion.geometry import download_geography, load_geo_to_db


async def main():
    await download_geography()
    load_geo_to_db()


if __name__ == "__main__":
    asyncio.run(main())
