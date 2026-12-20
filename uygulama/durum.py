from __future__ import annotations

from typing import Any, TypedDict


class AjanDurumu(TypedDict, total=False):
    """4 ajanlı LangGraph StateGraph düğümleri arasında paylaşılan ortak durum yapısı."""

    # Temel girdi ve dil bilgisi
    konu: str
    dil: str
    son_yil: int
    azami_makale: int
    canli_kaynak_kullan: bool

    # Ajan çıktıları
    makaleler: list[dict[str, Any]]
    karsilastirma_tablosu: list[dict[str, Any]]
    github_repolari: list[dict[str, Any]]
    konu_onerileri: list[dict[str, Any]]
    nihai_rapor: dict[str, Any]

    # Çalışma zamanı izleme ve hata kayıtları
    hatalar: list[str]
    sinirlamalar: list[str]
    calisma_gunlugu: list[dict[str, Any]]
    mod: str
    model_saglayici: str
