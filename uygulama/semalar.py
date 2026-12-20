from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class KonuArastirmaIstegi(BaseModel):
    """POST /arastir (ve /research) uç noktası için girdi şeması."""

    konu: str = Field(
        ...,
        alias="topic",
        description="Araştırılacak akademik konu veya proje alanı (ör. 'Adverse weather lane detection').",
    )
    son_yil: int = Field(
        default=2,
        ge=0,
        le=10,
        alias="recent_years",
        description="Kaç yıllık güncel makalelerin taranacağı (varsayılan 2; 0 ise tüm yıllar).",
    )
    azami_makale: int = Field(
        default=8,
        ge=1,
        le=20,
        alias="max_papers",
        description="arXiv'den toplanacak en fazla makale sayısı.",
    )
    asenkron_mod: bool = Field(
        default=False,
        alias="async_mode",
        description="True ise arka planda çalışır ve 202 ile is_id döndürür.",
    )
    canli_kaynak_kullan: bool | None = Field(
        default=None,
        alias="use_live_sources",
        description="Canlı arXiv ve GitHub API çağrılarını açıp kapatır.",
    )

    model_config = {"populate_by_name": True}

    @field_validator("konu")
    @classmethod
    def konu_gecerli_olmali(cls, deger: str) -> str:
        temiz = deger.strip()
        if not temiz:
            raise ValueError("Konu alanı boş bırakılamaz.")
        azami_karakter = int(os.getenv("AZAMI_KONU_KARAKTERI", "400"))
        if len(temiz) > azami_karakter:
            raise ValueError(
                f"Konu en fazla {azami_karakter} karakter olabilir (girilen: {len(temiz)})."
            )
        return temiz


class MakaleKaydi(BaseModel):
    """arXiv veya OpenAlex'ten toplanan normalize edilmiş akademik makale kaydı."""

    kimlik: str
    baslik: str
    yazarlar: list[str] = Field(default_factory=list)
    yayin_tarihi: str
    ozet: str
    baglanti: str
    doi: str | None = None
    kaynak: Literal["arxiv", "openalex"] = "arxiv"
    kategoriler: list[str] = Field(default_factory=list)
    koken: Literal["canli", "yerel_ornek"] = "yerel_ornek"


class YontemKarsilastirmaSatiri(BaseModel):
    """Her makale için çıkarılan veri seti, metrik ve yöntem karşılaştırma satırı."""

    makale_kimligi: str
    baslik: str
    yayin_tarihi: str
    veri_setleri: list[str] = Field(default_factory=list)
    metrikler: list[str] = Field(default_factory=list)
    yontem_etiketleri: list[str] = Field(default_factory=list)


class GitHubRepoKaydi(BaseModel):
    """GitHub Public API'den çekilen açık kaynak kod güncelliği kaydı."""

    tam_ad: str
    baglanti: str
    aciklama: str = ""
    yildiz: int = 0
    dil: str | None = None
    son_guncelleme: str
    guncellik_durumu: Literal["aktif", "durgun", "eski"]
    koken: Literal["canli", "yerel_ornek"] = "yerel_ornek"


class KonuOnerisi(BaseModel):
    """Kanıta dayalı tek bir literatür eksikliği ve olası makale/proje başlığı önerisi."""

    sira: int = Field(..., ge=1, le=5)
    eksik_nokta: str
    onerilen_baslik: str
    neden_ozgun: str
    dayanak_makaleler: list[str] = Field(default_factory=list)


class NihaiKonuRaporu(BaseModel):
    """4 ajanlı akışın ürettiği nihai literatür ve konu önerisi raporu."""

    istek: dict[str, Any]
    dil: Literal["tr", "en"] = "tr"
    tarih_damgasi: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    durum: Literal["tamamlandi", "kismi", "engellendi"]
    mod: Literal["canli", "cevrimdisi"]
    model_saglayici: str
    makaleler: list[MakaleKaydi]
    karsilastirma_tablosu: list[YontemKarsilastirmaSatiri]
    github_repolari: list[GitHubRepoKaydi]
    konu_onerileri: list[KonuOnerisi]
    sinirlamalar: list[str]
    calisma_gunlugu: list[dict[str, Any]]
    markdown_raporu: str


class ArastirmaYaniti(BaseModel):
    """POST /arastir (ve /research) için senkron veya asenkron yanıt şeması."""

    is_id: str
    durum: Literal["sirada", "calisiyor", "tamamlandi", "hatali"]
    rapor: NihaiKonuRaporu | None = None
    hata: str | None = None


class IsDurumYaniti(BaseModel):
    """GET /jobs/{is_id} yanıt şeması."""

    is_id: str
    durum: Literal["sirada", "calisiyor", "tamamlandi", "hatali"]
    olusturulma_zamani: str
    guncellenme_zamani: str
    rapor: NihaiKonuRaporu | None = None
    hata: str | None = None
