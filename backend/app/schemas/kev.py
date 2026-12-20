"""CISA KEV akışının doğrulama modelleri.

Zorunlu alanlar var, dolu ve doğru tipte olmalı. Bilinmeyen alanlar kabul edilir
ve ham kayıtta saklanır; CISA yeni alan eklediğinde senkron bozulmaz.
"""
import re
from collections import Counter
from datetime import date
from typing import Annotated

from pydantic import (AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field,
                      StringConstraints, model_validator)


def _iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("YYYY-MM-DD biçiminde metin olmalı")
    return value


def _optional_text(value):
    """İsteğe bağlı alan beklenmedik tipteyse None sayılır; ham kayıtta korunur."""
    return value if isinstance(value, str) else None


def _text_list(value):
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


RequiredText = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]
CveId = Annotated[str, StringConstraints(strict=True, pattern=r"^CVE-\d{4}-\d{4,19}$")]
IsoDate = Annotated[date, BeforeValidator(_iso_date)]
OptionalText = Annotated[str | None, BeforeValidator(_optional_text)]
TextList = Annotated[list[str], BeforeValidator(_text_list)]


class KevRecord(BaseModel):
    model_config = ConfigDict(extra="allow")

    cveID: CveId
    vendorProject: RequiredText
    product: RequiredText
    vulnerabilityName: RequiredText
    dateAdded: IsoDate
    shortDescription: RequiredText
    requiredAction: RequiredText
    dueDate: IsoDate
    knownRansomwareCampaignUse: OptionalText = None
    forensicTriage: OptionalText = None
    notes: OptionalText = None
    cwes: TextList = Field(default_factory=list)


class KevFeed(BaseModel):
    model_config = ConfigDict(extra="allow")

    catalogVersion: RequiredText
    dateReleased: AwareDatetime
    count: int = Field(strict=True, ge=1)
    vulnerabilities: list[KevRecord] = Field(min_length=1)

    @model_validator(mode="after")
    def consistent(self):
        if self.count != len(self.vulnerabilities):
            raise ValueError(f"count={self.count}, kayıt sayısı={len(self.vulnerabilities)}")
        duplicates = [c for c, n in Counter(r.cveID for r in self.vulnerabilities).items() if n > 1]
        if duplicates:
            raise ValueError(f"mükerrer CVE ID: {', '.join(duplicates[:5])}")
        return self
