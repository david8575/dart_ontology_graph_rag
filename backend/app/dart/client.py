import io
import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import httpx
from pydantic import BaseModel

BASE_URL = "https://opendart.fss.or.kr/api"
CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "dart"

OK = "000"
NO_DATA = "013"
ANNUAL_REPORT = "11011"


class DartError(Exception):
    def __init__(self, status: str, message: str) -> None:
        super().__init__(f"DART 오류 {status}: {message}")
        self.status = status


class CompanyInfo(BaseModel):
    corp_code: str
    corp_name: str
    stock_code: str
    corp_cls: str
    induty_code: str


class CorpCode(BaseModel):
    corp_code: str
    corp_name: str
    stock_code: str | None


class DartClient:
    def __init__(self, api_key: str, http: httpx.AsyncClient, cache_dir: Path = CACHE_DIR) -> None:
        self._api_key = api_key
        self._http = http
        self._cache_dir = cache_dir

    async def corp_codes(self) -> list[CorpCode]:
        path = self._cache_dir / "CORPCODE.xml"

        if not path.exists():
            response = await self._http.get(f"{BASE_URL}/corpCode.xml", params={"crtfc_key": self._api_key})
            response.raise_for_status()

            if not response.content.startswith(b"PK"):
                raise RuntimeError(f"not zip response: {response.text[:200]}")

            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                xml_bytes = archive.read(archive.namelist()[0])

            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(xml_bytes)

        return parse_corp_codes(path.read_bytes())

    async def company(self, corp_code: str) -> CompanyInfo:
        data = await self._get_json("company", {"corp_code": corp_code}, corp_code)

        return CompanyInfo.model_validate(data)

    async def executives(self, corp_code: str, year: int) -> list[dict]:
        return await self._report_list("exctvSttus", corp_code, year)

    async def major_shareholders(self, corp_code: str, year: int) -> list[dict]:
        return await self._report_list("hyslrSttus", corp_code, year)

    async def investments(self, corp_code: str, year: int) -> list[dict]:
        return await self._report_list("otrCprInvstmntSttus", corp_code, year)

    async def _report_list(self, endpoint: str, corp_code: str, year: int) -> list[dict]:
        params = {"corp_code": corp_code, "bsns_year": str(year), "reprt_code": ANNUAL_REPORT}
        data = await self._get_json(endpoint, params, f"{corp_code}_{year}")
        return data.get("list", [])

    async def _get_json(self, endpoint: str, params: dict[str, str], cache_name: str) -> dict:
        path = self._cache_dir / endpoint / f"{cache_name}.json"

        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))

        response = await self._http.get(f"{BASE_URL}/{endpoint}.json", params={"crtfc_key": self._api_key, **params})

        if response.is_error:
            raise DartError(str(response.status_code), "HTTP 오류")

        data = response.json()
        status = data.get("status", "")

        if status not in (OK, NO_DATA):
            raise DartError(status, data.get("message", ""))

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        return data


def parse_corp_codes(xml_bytes: bytes) -> list[CorpCode]:
    root = ElementTree.fromstring(xml_bytes)
    corps: list[CorpCode] = []
    for item in root.iter("list"):
        stock_code = (item.findtext("stock_code") or "").strip()
        corps.append(
            CorpCode(
                corp_code=(item.findtext("corp_code") or "").strip(),
                corp_name=(item.findtext("corp_name") or "").strip(),
                stock_code=stock_code or None,
            )
        )
    return corps
