import pytest

from app.dart.client import CorpCode
from app.dart.parse import ExecutiveRow, InvestmentRow, ShareholderRow
from app.dart.resolve import CorpResolver
from app.graph.build import CompanyReport, build_graph

RESOLVER = CorpResolver(
    [
        CorpCode(corp_code="00000001", corp_name="가전자", stock_code="000001"),
        CorpCode(corp_code="00000002", corp_name="나생명", stock_code="000002"),
        CorpCode(corp_code="00000003", corp_name="다소재", stock_code=None),
    ],
    {},
)


def executive(name: str, birth_ym: str | None) -> ExecutiveRow:
    return ExecutiveRow(
        name=name, birth_ym=birth_ym, position="이사", exec_type="사내이사", registered=True
    )


def shareholder(name: str, ratio: float | None) -> ShareholderRow:
    return ShareholderRow(name=name, relation="최대주주", share_ratio=ratio)


def report(code: str = "00000001", **rows) -> CompanyReport:
    defaults = {"executives": [], "shareholders": [], "investments": []}
    return CompanyReport(corp_code=code, **(defaults | rows))


def test_person_shareholder_gets_birth_from_executives():
    graph = build_graph(
        [
            report(
                executives=[executive("홍길동", "1970-01")],
                shareholders=[shareholder("홍길동", 1.5), shareholder("김철수", 0.5)],
            )
        ],
        RESOLVER,
        2025,
    )

    assert [row["birth_ym"] for row in graph.person_shareholder_of] == ["1970-01", "unknown"]
    assert len(graph.persons) == 2


def test_same_name_executives_are_not_guessed():
    graph = build_graph(
        [
            report(
                executives=[executive("홍길동", "1970-01"), executive("홍길동", "1980-02")],
                shareholders=[shareholder("홍길동", 1.5)],
            )
        ],
        RESOLVER,
        2025,
    )

    assert graph.person_shareholder_of[0]["birth_ym"] == "unknown"


def test_rows_of_same_holder_are_summed():
    graph = build_graph(
        [report(shareholders=[shareholder("나생명㈜", 8.51), shareholder("나생명㈜ (특별계정)", 0.07)])],
        RESOLVER,
        2025,
    )

    assert len(graph.company_shareholder_of) == 1
    assert graph.company_shareholder_of[0]["holder_code"] == "00000002"
    assert graph.company_shareholder_of[0]["share_ratio"] == 8.58


def test_unresolved_company_is_skipped_and_reported():
    investments = [InvestmentRow(company_name="Unknown Inc.", share_ratio=100.0, book_value=1)]

    graph = build_graph([report(investments=investments)], RESOLVER, 2025)

    assert graph.invests_in == []
    assert graph.unresolved == ["Unknown Inc."]


def test_company_node_is_created_once():
    investments = [InvestmentRow(company_name="(주)다소재", share_ratio=5.0, book_value=10)]

    graph = build_graph(
        [report("00000001", investments=investments), report("00000003")], RESOLVER, 2025
    )

    assert [row["corp_code"] for row in graph.companies] == ["00000001", "00000003"]


def test_unknown_target_raises():
    with pytest.raises(ValueError, match="99999999"):
        build_graph([report("99999999")], RESOLVER, 2025)