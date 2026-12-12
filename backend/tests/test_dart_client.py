import asyncio

import httpx
import pytest

from app.dart.client import DartClient, DartError

SAMSUNG = {
    "status": "000",
    "message": "정상",
    "corp_code": "00126380",
    "corp_name": "삼성전자",
    "stock_code": "005930",
    "corp_cls": "Y",
    "induty_code": "264",
}


def fetch_company(handler, cache_dir):
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = DartClient("test-key", http, cache_dir=cache_dir)
            return await client.company("00126380")

    return asyncio.run(run())


def test_company_parses_response(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=SAMSUNG)

    info = fetch_company(handler, tmp_path)

    assert info.corp_name == "삼성전자"
    assert info.corp_cls == "Y"


def test_request_contains_key_and_params(tmp_path):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=SAMSUNG)

    fetch_company(handler, tmp_path)

    assert seen[0].url.path == "/api/company.json"
    assert seen[0].url.params["crtfc_key"] == "test-key"
    assert seen[0].url.params["corp_code"] == "00126380"


def test_second_call_uses_cache(tmp_path):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json=SAMSUNG)

    fetch_company(handler, tmp_path)
    fetch_company(handler, tmp_path)

    assert calls == 1
    assert (tmp_path / "company" / "00126380.json").exists()


def test_dart_error_status_raises_and_is_not_cached(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "020", "message": "요청 제한을 초과하였습니다."})

    with pytest.raises(DartError) as exc_info:
        fetch_company(handler, tmp_path)

    assert exc_info.value.status == "020"
    assert not (tmp_path / "company" / "00126380.json").exists()


def test_http_error_does_not_leak_key(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    with pytest.raises(DartError) as exc_info:
        fetch_company(handler, tmp_path)

    assert "test-key" not in str(exc_info.value)

def fetch_executives(handler, cache_dir):
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = DartClient("test-key", http, cache_dir=cache_dir)
            return await client.executives("00126380", 2025)

    return asyncio.run(run())


def test_report_list_returns_list_and_sends_year(tmp_path):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"status": "000", "message": "정상", "list": [{"nm": "홍길동"}]})

    rows = fetch_executives(handler, tmp_path)

    assert rows == [{"nm": "홍길동"}]
    assert seen[0].url.path == "/api/exctvSttus.json"
    assert seen[0].url.params["bsns_year"] == "2025"
    assert seen[0].url.params["reprt_code"] == "11011"
    assert (tmp_path / "exctvSttus" / "00126380_2025.json").exists()


def test_report_list_no_data_returns_empty(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "013", "message": "조회된 데이타가 없습니다."})

    assert fetch_executives(handler, tmp_path) == []