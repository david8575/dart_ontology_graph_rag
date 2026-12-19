import asyncio

import httpx

from app.config import get_settings
from app.dart.client import DartClient
from app.dart.parse import parse_investments, parse_shareholders
from app.dart.resolve import CorpResolver, is_organization, load_aliases
from app.dart.targets import load_targets
from app.scripts.fetch_dart import BUSINESS_YEAR


async def main() -> None:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=30.0) as http:
        client = DartClient(settings.dart_api_key.get_secret_value(), http)
        resolver = CorpResolver(await client.corp_codes(), load_aliases())

        for target in load_targets():
            shareholders = parse_shareholders(
                await client.major_shareholders(target.corp_code, BUSINESS_YEAR)
            )
            investments = parse_investments(
                await client.investments(target.corp_code, BUSINESS_YEAR)
            )
            names = [row.name for row in shareholders if is_organization(row.name)]
            names += [row.company_name for row in investments]
            missing = [name for name in names if resolver.resolve(name) is None]

            print(f"{target.name}: 회사 이름 {len(names)}개 중 {len(names) - len(missing)}개 해소")
            print("  못 찾음:", ", ".join(missing))


if __name__ == "__main__":
    asyncio.run(main())