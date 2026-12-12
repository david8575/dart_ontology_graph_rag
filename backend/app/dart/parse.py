import re

from pydantic import BaseModel

EMPTY_VALUES = {"", "-"}
COMMON_STOCK = {"보통주", "의결권 있는 주식"}
BIRTH_YM_PATTERN = re.compile(r"(\d{4})년\s*(\d{1,2})월")


class ExecutiveRow(BaseModel):
    name: str
    birth_ym: str | None
    position: str | None
    exec_type: str
    registered: bool


class ShareholderRow(BaseModel):
    name: str
    relation: str | None
    share_ratio: float | None


class InvestmentRow(BaseModel):
    company_name: str
    share_ratio: float | None
    book_value: int | None


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None

    text = " ".join(value.split())

    return None if text in EMPTY_VALUES else text


def to_int(value: str | None) -> int | None:
    text = clean_text(value)

    return None if text is None else int(text.replace(",", ""))


def to_float(value: str | None) -> float | None:
    text = clean_text(value)
    return None if text is None else float(text.replace(",", ""))


def parse_birth_ym(value: str | None) -> str | None:
    text = clean_text(value)
    if text is None:
        return None
    
    match = BIRTH_YM_PATTERN.fullmatch(text)

    if match is None:
        return None
    
    return f"{match.group(1)}-{int(match.group(2)):02d}"


def parse_executives(rows: list[dict]) -> list[ExecutiveRow]:
    result: list[ExecutiveRow] = []

    for row in rows:
        name = clean_text(row.get("nm"))

        if name is None:
            continue

        exec_type = clean_text(row.get("rgist_exctv_at")) or "미상"
        result.append(
            ExecutiveRow(
                name=name,
                birth_ym=parse_birth_ym(row.get("birth_ym")),
                position=clean_text(row.get("ofcps")),
                exec_type=exec_type,
                registered=exec_type != "미등기",
            )
        )

    return result


def parse_shareholders(rows: list[dict]) -> list[ShareholderRow]:
    result: list[ShareholderRow] = []

    for row in rows:
        name = clean_text(row.get("nm"))

        if name is None or name == "계":
            continue

        if clean_text(row.get("stock_knd")) not in COMMON_STOCK:
            continue

        result.append(
            ShareholderRow(
                name=name,
                relation=clean_text(row.get("relate")),
                share_ratio=to_float(row.get("trmend_posesn_stock_qota_rt")),
            )
        )

    return result


def parse_investments(rows: list[dict]) -> list[InvestmentRow]:
    result: list[InvestmentRow] = []

    for row in rows:
        name = clean_text(row.get("inv_prm"))

        if name is None or name == "합계":
            continue

        result.append(
            InvestmentRow(
                company_name=name,
                share_ratio=to_float(row.get("trmend_blce_qota_rt")),
                book_value=to_int(row.get("trmend_blce_acntbk_amount")),
            )
        )

    return result