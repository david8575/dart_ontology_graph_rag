from pydantic import BaseModel, Field

from app.dart.client import CorpCode
from app.dart.parse import ExecutiveRow, InvestmentRow, ShareholderRow
from app.dart.resolve import CorpResolver, is_organization

UNKNOWN_BIRTH = "unknown"


class CompanyReport(BaseModel):
    corp_code: str
    executives: list[ExecutiveRow]
    shareholders: list[ShareholderRow]
    investments: list[InvestmentRow]


class GraphData(BaseModel):
    companies: list[dict] = Field(default_factory=list)
    persons: list[dict] = Field(default_factory=list)
    executive_of: list[dict] = Field(default_factory=list)
    person_shareholder_of: list[dict] = Field(default_factory=list)
    company_shareholder_of: list[dict] = Field(default_factory=list)
    invests_in: list[dict] = Field(default_factory=list)
    unresolved: list[str] = Field(default_factory=list)


def company_node(corp: CorpCode) -> dict:
    return {"corp_code": corp.corp_code, "name": corp.corp_name, "stock_code": corp.stock_code}


def find_birth_ym(name: str, executives: list[ExecutiveRow]) -> str:
    found = {row.birth_ym for row in executives if row.name == name}

    if len(found) != 1:
        return UNKNOWN_BIRTH
    
    return found.pop() or UNKNOWN_BIRTH


def add_ratio(a: float | None, b: float | None) -> float | None:
    if a is None:
        return b
    
    if b is None:
        return a
    
    return round(a + b, 2)


def build_graph(reports: list[CompanyReport], resolver: CorpResolver, year: int) -> GraphData:
    graph = GraphData()
    companies: dict[str, dict] = {}
    persons: dict[tuple[str, str], dict] = {}
    holdings: dict[tuple[str, str], dict] = {}

    for report in reports:
        company = resolver.get(report.corp_code)

        if company is None:
            raise ValueError(f"고유번호 목록에 없는 대상 기업입니다: {report.corp_code}")
        
        code = company.corp_code
        companies[code] = company_node(company)

        for row in report.executives:
            birth_ym = row.birth_ym or UNKNOWN_BIRTH
            persons[(row.name, birth_ym)] = {"name": row.name, "birth_ym": birth_ym}
            graph.executive_of.append(
                {
                    "name": row.name,
                    "birth_ym": birth_ym,
                    "corp_code": code,
                    "year": year,
                    "position": row.position,
                    "exec_type": row.exec_type,
                    "registered": row.registered,
                }
            )

        for row in report.shareholders:
            if not is_organization(row.name):
                birth_ym = find_birth_ym(row.name, report.executives)
                persons[(row.name, birth_ym)] = {"name": row.name, "birth_ym": birth_ym}
                graph.person_shareholder_of.append(
                    {
                        "name": row.name,
                        "birth_ym": birth_ym,
                        "corp_code": code,
                        "year": year,
                        "share_ratio": row.share_ratio,
                        "relation": row.relation,
                    }
                )
                continue

            holder = resolver.resolve(row.name)

            if holder is None:
                graph.unresolved.append(row.name)
                continue

            companies[holder.corp_code] = company_node(holder)
            key = (holder.corp_code, code)

            if key in holdings:
                holdings[key]["share_ratio"] = add_ratio(
                    holdings[key]["share_ratio"], row.share_ratio
                )
            else:
                holdings[key] = {
                    "holder_code": holder.corp_code,
                    "corp_code": code,
                    "year": year,
                    "share_ratio": row.share_ratio,
                    "relation": row.relation,
                }

        for row in report.investments:
            investee = resolver.resolve(row.company_name)

            if investee is None:
                graph.unresolved.append(row.company_name)
                continue

            companies[investee.corp_code] = company_node(investee)
            graph.invests_in.append(
                {
                    "investor_code": code,
                    "corp_code": investee.corp_code,
                    "year": year,
                    "share_ratio": row.share_ratio,
                    "book_value": row.book_value,
                }
            )

    graph.companies = list(companies.values())
    graph.persons = list(persons.values())
    graph.company_shareholder_of = list(holdings.values())
    
    return graph