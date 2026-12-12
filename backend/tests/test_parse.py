import pytest

from app.dart.parse import (
    clean_text,
    parse_birth_ym,
    parse_executives,
    parse_investments,
    parse_shareholders,
    to_float,
    to_int,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("대표이사\n회장", "대표이사 회장"), ("  곽동신 ", "곽동신"), ("-", None), ("", None), (None, None)],
)
def test_clean_text(raw, expected):
    assert clean_text(raw) == expected


def test_numbers():
    assert to_int("1,381,481,000") == 1381481000
    assert to_float("33.51") == 33.51
    assert to_int("-") is None
    assert to_float(None) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1974년 12월", "1974-12"), ("1968년 1월", "1968-01"), ("모름", None), ("-", None)],
)
def test_parse_birth_ym(raw, expected):
    assert parse_birth_ym(raw) == expected


def test_parse_executives():
    rows = [
        {"nm": "곽동신", "birth_ym": "1974년 12월", "ofcps": "대표이사\n회장", "rgist_exctv_at": "사내이사"},
        {"nm": "홍길동", "birth_ym": "1970년 05월", "ofcps": "상무", "rgist_exctv_at": "미등기"},
    ]

    result = parse_executives(rows)

    assert result[0].name == "곽동신"
    assert result[0].birth_ym == "1974-12"
    assert result[0].position == "대표이사 회장"
    assert result[0].registered is True
    assert result[1].exec_type == "미등기"
    assert result[1].registered is False


def test_parse_shareholders_keeps_common_stock_only():
    rows = [
        {"nm": "이재용", "relate": "최대주주의 특수관계인", "stock_knd": "보통주",
         "trmend_posesn_stock_qota_rt": "1.65"},
        {"nm": "이재용", "relate": "최대주주의 특수관계인", "stock_knd": "우선주",
         "trmend_posesn_stock_qota_rt": "0.02"},
        {"nm": "SK스퀘어(주)", "relate": "최대주주", "stock_knd": "의결권 있는 주식",
         "trmend_posesn_stock_qota_rt": "20.07"},
        {"nm": "계", "stock_knd": "보통주", "trmend_posesn_stock_qota_rt": "19.84"},
    ]

    result = parse_shareholders(rows)

    assert [r.name for r in result] == ["이재용", "SK스퀘어(주)"]
    assert result[0].share_ratio == 1.65
    assert result[1].relation == "최대주주"


def test_parse_investments_removes_only_exact_total():
    rows = [
        {"inv_prm": "동진전자재료(계동)유한공사", "trmend_blce_qota_rt": "100.00",
         "trmend_blce_acntbk_amount": "1,000"},
        {"inv_prm": "합계", "trmend_blce_qota_rt": "-", "trmend_blce_acntbk_amount": "9,999"},
    ]

    result = parse_investments(rows)

    assert len(result) == 1
    assert result[0].company_name == "동진전자재료(계동)유한공사"
    assert result[0].book_value == 1000