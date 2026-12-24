from __future__ import annotations

import json
import os
import time
import xml.etree.ElementTree as ET
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

from araclar.alan_araclari import (
    ORNEK_ARXIV_MAKALELERI,
    ORNEK_GITHUB_REPOLARI,
    ORNEK_OPENALEX_MAKALELERI,
    github_guncellik_siniflandir,
)

mcp_sunucu = FastMCP("literatur-ve-konu-oneri-mcp")


def _arxiv_xml_ayristir(xml_metni: str) -> list[dict[str, Any]]:
    """arXiv Atom XML yanıtını normalize edilmiş makale kayıtlarına dönüştürür."""
    kok = ET.fromstring(xml_metni)
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    sonuclar: list[dict[str, Any]] = []

    for girdi in kok.findall("atom:entry", ns):
        ham_id = (girdi.findtext("atom:id", default="", namespaces=ns) or "").strip()
        kisa_id = ham_id.rsplit("/", 1)[-1] if ham_id else "ARXIV-BILINMIYOR"
        baslik = " ".join(
            (girdi.findtext("atom:title", default="Başlıksız arXiv Yayını", namespaces=ns) or "").split()
        )
        ozet = " ".join(
            (girdi.findtext("atom:summary", default="", namespaces=ns) or "").split()
        )
        yayin_tarihi = (girdi.findtext("atom:published", default="", namespaces=ns) or "")[:10]
        doi = girdi.findtext("arxiv:doi", default=None, namespaces=ns)
        yazarlar = [
            (y.findtext("atom:name", default="", namespaces=ns) or "").strip()
            for y in girdi.findall("atom:author", ns)
            if (y.findtext("atom:name", default="", namespaces=ns) or "").strip()
        ]
        kategoriler = [
            k.attrib.get("term", "")
            for k in girdi.findall("atom:category", ns)
            if k.attrib.get("term")
        ]

        sonuclar.append(
            {
                "kimlik": f"arXiv:{kisa_id}",
                "baslik": baslik,
                "yazarlar": yazarlar[:5],
                "yayin_tarihi": yayin_tarihi or "bilinmiyor",
                "ozet": ozet[:1200],
                "baglanti": ham_id or f"https://arxiv.org/abs/{kisa_id}",
                "doi": doi.strip() if doi else None,
                "kaynak": "arxiv",
                "kategoriler": kategoriler[:3],
                "koken": "canli",
            }
        )
    return sonuclar


def _openalex_ozet_birlestir(ters_dizin: dict[str, list[int]] | None) -> str:
    if not ters_dizin:
        return ""
    konumlar: dict[int, str] = {}
    for kelime, indeksler in ters_dizin.items():
        for i in indeksler:
            konumlar[i] = kelime
    return " ".join(konumlar[i] for i in sorted(konumlar))


def _arxiv_canli_sorgula(sorgu: str, azami_sonuc: int = 6) -> list[dict[str, Any]]:
    zaman_asimi = float(os.getenv("MCP_TIMEOUT_SECONDS", "20"))
    adres = "https://export.arxiv.org/api/query"
    parametreler = {
        "search_query": f"all:{sorgu}",
        "start": 0,
        "max_results": min(azami_sonuc, 12),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    son_hata: Exception | None = None
    for deneme in range(2):
        try:
            with httpx.Client(
                timeout=zaman_asimi,
                headers={"User-Agent": "literatur-ve-konu-oneri-ajani/0.1"},
            ) as istemci:
                yanit = istemci.get(adres, params=parametreler)
                if yanit.status_code in (429, 500, 502, 503, 504):
                    time.sleep(1.0 * (deneme + 1))
                    continue
                yanit.raise_for_status()
                return _arxiv_xml_ayristir(yanit.text)
        except Exception as hata:  # noqa: BLE001
            son_hata = hata
            time.sleep(0.5)
    raise RuntimeError(f"arXiv canlı sorgusu başarısız oldu: {son_hata}")


def _openalex_canli_sorgula(sorgu: str, azami_sonuc: int = 6) -> list[dict[str, Any]]:
    zaman_asimi = float(os.getenv("MCP_TIMEOUT_SECONDS", "20"))
    adres = "https://api.openalex.org/works"
    parametreler = {
        "search": sorgu,
        "per-page": min(azami_sonuc, 12),
        "sort": "publication_date:desc",
    }
    son_hata: Exception | None = None
    for deneme in range(2):
        try:
            with httpx.Client(
                timeout=zaman_asimi,
                headers={"User-Agent": "literatur-ve-konu-oneri-ajani/0.1"},
            ) as istemci:
                yanit = istemci.get(adres, params=parametreler)
                if yanit.status_code in (429, 500, 502, 503, 504):
                    time.sleep(1.0 * (deneme + 1))
                    continue
                yanit.raise_for_status()
                veri = yanit.json()
                sonuclar: list[dict[str, Any]] = []
                for calisma in veri.get("results", []):
                    kimlik = str(calisma.get("id", "")).rsplit("/", 1)[-1] or "OA-BILINMIYOR"
                    ozet = _openalex_ozet_birlestir(calisma.get("abstract_inverted_index"))
                    if not ozet:
                        ozet = f"OpenAlex kaydı: {calisma.get('title', 'Başlıksız')}."
                    yazarlar = [
                        a.get("author", {}).get("display_name", "")
                        for a in calisma.get("authorships", [])[:5]
                        if a.get("author", {}).get("display_name")
                    ]
                    doi = calisma.get("doi")
                    sonuclar.append(
                        {
                            "kimlik": kimlik,
                            "baslik": calisma.get("title") or "Başlıksız OpenAlex Yayını",
                            "yazarlar": yazarlar,
                            "yayin_tarihi": calisma.get("publication_date")
                            or str(calisma.get("publication_year", "bilinmiyor")),
                            "ozet": ozet[:1200],
                            "baglanti": doi or calisma.get("id") or "https://openalex.org",
                            "doi": doi,
                            "kaynak": "openalex",
                            "kategoriler": [
                                c.get("display_name", "")
                                for c in calisma.get("concepts", [])[:3]
                                if c.get("display_name")
                            ],
                            "koken": "canli",
                        }
                    )
                return sonuclar
        except Exception as hata:  # noqa: BLE001
            son_hata = hata
            time.sleep(0.5)
    raise RuntimeError(f"OpenAlex canlı sorgusu başarısız oldu: {son_hata}")


def _github_canli_sorgula(sorgu: str, azami_sonuc: int = 5) -> list[dict[str, Any]]:
    zaman_asimi = float(os.getenv("MCP_TIMEOUT_SECONDS", "20"))
    adres = "https://api.github.com/search/repositories"
    basliklar = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "literatur-ve-konu-oneri-ajani/0.1",
    }
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        basliklar["Authorization"] = f"Bearer {token}"

    parametreler = {
        "q": sorgu,
        "sort": "stars",
        "order": "desc",
        "per_page": min(azami_sonuc, 8),
    }
    with httpx.Client(timeout=zaman_asimi, headers=basliklar) as istemci:
        yanit = istemci.get(adres, params=parametreler)
        yanit.raise_for_status()
        veri = yanit.json()
        repolar: list[dict[str, Any]] = []
        for oge in veri.get("items", []):
            son_guncelleme = str(oge.get("pushed_at") or oge.get("updated_at") or "")[:10]
            repolar.append(
                {
                    "tam_ad": oge.get("full_name", "bilinmiyor"),
                    "baglanti": oge.get("html_url", "https://github.com"),
                    "aciklama": (oge.get("description") or "")[:300],
                    "yildiz": int(oge.get("stargazers_count", 0)),
                    "dil": oge.get("language"),
                    "son_guncelleme": son_guncelleme or "bilinmiyor",
                    "guncellik_durumu": github_guncellik_siniflandir(son_guncelleme),
                    "koken": "canli",
                }
            )
        return repolar


@mcp_sunucu.tool()
def arxiv_ara(sorgu: str, azami_sonuc: int = 6, canli_kullan: bool = True) -> str:
    """arXiv üzerinden güncel ön-baskı makaleleri arar; çevrimdışı modda yerel örneklere geçer."""
    canli_aktif = canli_kullan and os.getenv("ARXIV_ENABLED", "true").lower() == "true"
    uyari: str | None = None
    makaleler: list[dict[str, Any]] = []
    koken = "yerel_ornek"

    if canli_aktif:
        try:
            makaleler = _arxiv_canli_sorgula(sorgu, azami_sonuc=azami_sonuc)
            if makaleler:
                koken = "canli"
            else:
                uyari = "arXiv 0 sonuç döndürdü; yerel örnek makalelere geçildi."
        except Exception as hata:  # noqa: BLE001
            uyari = f"arXiv erişilemedi ({hata}); yerel örnek makalelere geçildi."

    if not makaleler:
        makaleler = [dict(m) for m in ORNEK_ARXIV_MAKALELERI[:azami_sonuc]]
        koken = "yerel_ornek"

    return json.dumps(
        {"arac": "arxiv_ara", "sorgu": sorgu, "koken": koken, "uyari": uyari, "makaleler": makaleler},
        ensure_ascii=False,
    )


@mcp_sunucu.tool()
def openalex_ara(sorgu: str, azami_sonuc: int = 6, canli_kullan: bool = True) -> str:
    """OpenAlex üzerinden uluslararası dergi ve konferans makalelerini (IEEE/Elsevier/Springer/PubMed) arar."""
    canli_aktif = canli_kullan and os.getenv("OPENALEX_ENABLED", "true").lower() == "true"
    uyari: str | None = None
    makaleler: list[dict[str, Any]] = []
    koken = "yerel_ornek"

    if canli_aktif:
        try:
            makaleler = _openalex_canli_sorgula(sorgu, azami_sonuc=azami_sonuc)
            if makaleler:
                koken = "canli"
            else:
                uyari = "OpenAlex 0 sonuç döndürdü; yerel örnek makalelere geçildi."
        except Exception as hata:  # noqa: BLE001
            uyari = f"OpenAlex erişilemedi ({hata}); yerel örnek makalelere geçildi."

    if not makaleler:
        makaleler = [dict(m) for m in ORNEK_OPENALEX_MAKALELERI[:azami_sonuc]]
        koken = "yerel_ornek"

    return json.dumps(
        {"arac": "openalex_ara", "sorgu": sorgu, "koken": koken, "uyari": uyari, "makaleler": makaleler},
        ensure_ascii=False,
    )


@mcp_sunucu.tool()
def github_repo_ara(sorgu: str, azami_sonuc: int = 5, canli_kullan: bool = True) -> str:
    """GitHub Public API üzerinden konuya ait açık kaynak kodların yıldız ve güncellik durumunu kontrol eder."""
    canli_aktif = canli_kullan and os.getenv("GITHUB_ENABLED", "true").lower() == "true"
    uyari: str | None = None
    repolar: list[dict[str, Any]] = []
    koken = "yerel_ornek"

    if canli_aktif:
        try:
            repolar = _github_canli_sorgula(sorgu, azami_sonuc=azami_sonuc)
            if repolar:
                koken = "canli"
            else:
                uyari = "GitHub 0 repo döndürdü; yerel örnek repolara geçildi."
        except Exception as hata:  # noqa: BLE001
            uyari = f"GitHub API erişilemedi ({hata}); yerel örnek repolara geçildi."

    if not repolar:
        repolar = [dict(r) for r in ORNEK_GITHUB_REPOLARI[:azami_sonuc]]
        koken = "yerel_ornek"

    return json.dumps(
        {"arac": "github_repo_ara", "sorgu": sorgu, "koken": koken, "uyari": uyari, "repolar": repolar},
        ensure_ascii=False,
    )


if __name__ == "__main__":
    mcp_sunucu.run(transport="stdio")
