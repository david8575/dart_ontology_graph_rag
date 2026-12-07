import asyncio

import httpx

from app.config import get_settings
from app.dart.client import DartClient
from app.dart.targets import load_targets


async def main() -> None:
    settings = get_settings()
    targets = load_targets()

    async with httpx.AsyncClient(timeout=30.0) as http:
        client = DartClient(settings.dart_api_key.get_secret_value(), http)

        for target in targets:
            info = await client.company(target.corp_code)

            print(f"{info.corp_code}, {info.corp_cls}, {info.corp_name}")


if __name__ == "__main__":
    asyncio.run(main())
