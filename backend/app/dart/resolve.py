import re
import unicodedata
from pathlib import Path

import yaml

from app.dart.client import CorpCode

ALIASES_FILE = Path(__file__).resolve().parents[2] / "aliases.yaml"

NOISE = re.compile(r"\(\*\d+\)|\(특별계정\)|\(주\)|주식회사|재단법인|사회복지법인")
ORG_MARKER = re.compile(
    r"\(주\)|주식회사|유한회사|법인|재단|공단|은행|조합|펀드|\b(?:Inc|Ltd|LLC|Corp)\b",
    re.IGNORECASE,
)


def normalize_name(name: str) -> str:
    text = unicodedata.normalize("NFKC", name)
    text = NOISE.sub("", text)
    
    return re.sub(r"\s+", "", text).upper()


def is_organization(name: str) -> bool:
    return ORG_MARKER.search(unicodedata.normalize("NFKC", name)) is not None


def load_aliases(path: Path = ALIASES_FILE) -> dict[str, str]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class CorpResolver:
    def __init__(self, corps: list[CorpCode], aliases: dict[str, str]) -> None:
        self._by_code = {corp.corp_code: corp for corp in corps}
        self._by_name: dict[str, list[CorpCode]] = {}

        for corp in corps:
            self._by_name.setdefault(normalize_name(corp.corp_name), []).append(corp)

        self._aliases: dict[str, CorpCode] = {}

        for name, code in aliases.items():
            if code not in self._by_code:
                raise ValueError(f"별칭 {name}의 고유번호가 목록에 없습니다: {code}")
            
            self._aliases[normalize_name(name)] = self._by_code[code]

    def get(self, corp_code: str) -> CorpCode | None:
        return self._by_code.get(corp_code)

    def resolve(self, name: str) -> CorpCode | None:
        key = normalize_name(name)

        if key in self._aliases:
            return self._aliases[key]

        matches = self._by_name.get(key, [])

        if len(matches) == 1:
            return matches[0]

        listed = [corp for corp in matches if corp.stock_code]

        return listed[0] if len(listed) == 1 else None