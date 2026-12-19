import pytest

from app.dart.client import CorpCode
from app.dart.resolve import CorpResolver, is_organization, load_aliases, normalize_name


def corp(code: str, name: str, stock: str | None = None) -> CorpCode:
    return CorpCode(corp_code=code, corp_name=name, stock_code=stock)


CORPS = [
    corp("00000001", "동진쎄미켐", "005290"),
    corp("00000002", "삼성물산", "000830"),
    corp("00000003", "삼성물산", "028260"),
    corp("00000004", "케이씨텍", "281820"),
    corp("00000005", "케이씨텍"),
    corp("00000006", "스테코"),
    corp("00000007", "스테코"),
]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("㈜동진쎄미켐", "동진쎄미켐"),
        ("삼성생명보험㈜ (특별계정)", "삼성생명보험"),
        ("(주)볼빅 (*3)", "볼빅"),
        ("재단법인 동진장학연구재단", "동진장학연구재단"),
        ("동진전자재료(계동)유한공사", "동진전자재료(계동)유한공사"),
        ("SiFive, Inc.", "SIFIVE,INC."),
    ],
)
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("삼성물산㈜", True),
        ("삼성복지재단", True),
        ("HANMI Taiwan Co.,Ltd.", True),
        ("이재용", False),
        ("안현", False),
    ],
)
def test_is_organization(name, expected):
    assert is_organization(name) is expected


@pytest.mark.parametrize(
    ("name", "expected_code"),
    [
        ("㈜동진쎄미켐", "00000001"),
        ("㈜케이씨텍", "00000004"),
        ("삼성물산㈜", None),
        ("스테코㈜", None),
        ("SK hynix Japan Inc.", None),
    ],
)
def test_resolve(name, expected_code):
    found = CorpResolver(CORPS, {}).resolve(name)

    assert (found.corp_code if found else None) == expected_code


def test_alias_takes_priority():
    found = CorpResolver(CORPS, {"삼성물산": "00000003"}).resolve("삼성물산㈜")

    assert found is not None
    assert found.stock_code == "028260"


def test_alias_with_unknown_code_raises():
    with pytest.raises(ValueError, match="99999999"):
        CorpResolver(CORPS, {"없는회사": "99999999"})


def test_real_aliases_are_eight_digit_strings():
    for code in load_aliases().values():
        assert isinstance(code, str)
        assert len(code) == 8