import asyncio

import httpx

from app.config import get_settings
from app.dart.client import DartClient
from app.dart.parse import parse_executives, parse_investments, parse_shareholders
from app.dart.resolve import CorpResolver, load_aliases
from app.dart.targets import load_targets
from app.graph.build import CompanyReport, GraphData, build_graph
from app.scripts.fetch_dart import BUSINESS_YEAR


async def collect() -> GraphData:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=30.0) as http:
        client = DartClient(settings.dart_api_key.get_secret_value(), http)
        resolver = CorpResolver(await client.corp_codes(), load_aliases())

        reports: list[CompanyReport] = []
        for target in load_targets():
            code = target.corp_code
            reports.append(
                CompanyReport(
                    corp_code=code,
                    executives=parse_executives(await client.executives(code, BUSINESS_YEAR)),
                    shareholders=parse_shareholders(
                        await client.major_shareholders(code, BUSINESS_YEAR)
                    ),
                    investments=parse_investments(await client.investments(code, BUSINESS_YEAR)),
                )
            )
    return build_graph(reports, resolver, BUSINESS_YEAR)


def main() -> None:
    graph = asyncio.run(collect())
    print(f"Company {len(graph.companies)}, Person {len(graph.persons)}")
    print(f"EXECUTIVE_OF {len(graph.executive_of)}")
    print(f"SHAREHOLDER_OF 사람 {len(graph.person_shareholder_of)}")
    print(f"SHAREHOLDER_OF 회사 {len(graph.company_shareholder_of)}")
    print(f"INVESTS_IN {len(graph.invests_in)}")
    print(f"건너뛴 회사 이름 {len(graph.unresolved)}")


if __name__ == "__main__":
    main()