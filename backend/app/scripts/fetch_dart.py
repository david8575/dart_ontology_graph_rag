import asyncio

import httpx

from app.config import get_settings
from app.dart.client import DartClient
from app.dart.targets import load_targets

BUSINESS_YEAR = 2025

async def main() -> None:
    settings = get_settings()
    targets = load_targets()

    async with httpx.AsyncClient(timeout=30.0) as http:
        client = DartClient(settings.dart_api_key.get_secret_value(), http)

        for target in targets:
            info = await client.company(target.corp_code)
            executives = await client.executives(target.corp_code, BUSINESS_YEAR)
            shareholders = await client.major_shareholders(target.corp_code, BUSINESS_YEAR)
            investments = await client.investments(target.corp_code, BUSINESS_YEAR)
            print(f"{info.corp_name}: 임원 {len(executives)}, 최대주주 {len(shareholders)}, 출자 {len(investments)}")


if __name__ == "__main__":
    asyncio.run(main())
