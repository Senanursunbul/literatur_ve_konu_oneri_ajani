from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

# Çapraz dilli (Türkçe -> İngilizce) sık kullanılan akademik teknik terim eşlemeleri
TR_EN_TERIM_SOZLUGU: dict[str, str] = {
    "kötü hava": "adverse weather",
    "kotu hava": "adverse weather",
    "şerit tespiti": "lane detection",
    "serit tespiti": "lane detection",
    "şerit takibi": "lane detection",
    "otonom araç": "autonomous driving",
    "otonom arac": "autonomous driving",
    "otonom sürüş": "autonomous driving",
    "derin öğrenme": "deep learning",
    "yapay zeka": "artificial intelligence",
    "tıbbi görüntü": "medical imaging",
    "tümör tespiti": "tumor detection",
    "nesne tespiti": "object detection",
    "enerji verimliliği": "energy efficiency",
    "kestirimci bakım": "predictive maintenance",
    "doğal dil işleme": "natural language processing",
    "görüntü işleme": "computer vision",
    "siber güvenlik": "cybersecurity",
    "anomali tespiti": "anomaly detection",
}

# Makale özetlerinden otomatik taranacak yaygın akademik veri setleri
BILINEN_VERI_SETLERI: list[str] = [
    "CULane", "TuSimple", "BDD100K", "LLAMAS", "CurveLanes", "VIL-100",
    "KITTI", "nuScenes", "Waymo", "Argoverse", "Cityscapes", "ACDC", "DAWN",
    "COCO", "ImageNet", "Pascal VOC", "ADE20K", "CIFAR-10", "CIFAR-100",
    "BraTS", "CheXpert", "MIMIC-III", "MIMIC-IV", "ISIC", "LUNA16",
    "GLUE", "MMLU", "GSM8K", "SQuAD", "HumanEval", "SWE-bench",
]

# Makale özetlerinden taranacak yaygın başarı metrikleri
BILINEN_METRIKLER: list[tuple[str, str]] = [
    ("F1", r"\bf1[\-\s]?(score)?\b"),
    ("mAP", r"\bmap(@\d+)?\b"),
    ("IoU", r"\b(m)?iou\b"),
    ("Accuracy", r"\baccuracy\b|\bacc\b"),
    ("Precision", r"\bprecision\b"),
    ("Recall", r"\brecall\b"),
    ("FPS", r"\bfps\b|\bframes per second\b"),
    ("Latency", r"\blatency\b|\binference time\b|\bms\b"),
    ("AUC", r"\b(roc[\-\s]?)?auc\b"),
    ("Dice", r"\bdice\b"),
    ("RMSE", r"\brmse\b"),
]

# Makale özetlerinden taranacak yöntem/mimari etiketleri
BILINEN_YONTEMLER: list[tuple[str, list[str]]] = [
    ("Transformer / Attention", ["transformer", "self-attention", "cross-attention", "vit", "swin"]),
    ("CNN / Anchor-Based", ["cnn", "resnet", "convnext", "anchor", "fpn", "u-net", "unet"]),
    ("Diffusion / Generative", ["diffusion", "gan", "generative", "synthetic weather"]),
    ("Multi-Modal (LiDAR/Radar/Camera)", ["lidar", "radar", "multi-modal", "multimodal", "sensor fusion"]),
    ("Domain Adaptation / Generalization", ["domain adaptation", "domain generalization", "zero-shot", "unsupervised"]),
    ("Lightweight / Edge / Real-Time", ["lightweight", "real-time", "edge", "distillation", "pruning", "quantization"]),
    ("3D / BEV Representation", ["3d lane", "bird's-eye", "bev", "depth"]),
]

# Çevrimdışı çalışma ve deterministik testler için referans örnek havuzu
# Konu: "Adverse weather lane detection"
ORNEK_ARXIV_MAKALELERI: list[dict[str, Any]] = [
    {
        "kimlik": "arXiv:2503.11204v1",
        "baslik": "WeatherLaneFormer: Cross-Attention Transformer for Adverse Weather Lane Detection",
        "yazarlar": ["L. Zhang", "M. Chen", "K. Patel"],
        "yayin_tarihi": "2025-03-18",
        "ozet": (
            "We propose WeatherLaneFormer, a vision transformer with weather-aware cross-attention "
            "for lane detection under rain, fog, and night glare. Evaluated on CULane and BDD100K "
            "achieving 81.4 F1 score and 74.2 mIoU, though inference latency remains 42 ms on desktop GPUs."
        ),
        "baglanti": "https://arxiv.org/abs/2503.11204v1",
        "doi": "10.48550/arXiv.2503.11204",
        "kaynak": "arxiv",
        "kategoriler": ["cs.CV"],
        "koken": "yerel_ornek",
    },
    {
        "kimlik": "arXiv:2508.04912v2",
        "baslik": "DiffRainLane: Diffusion-Guided Image Restoration for Rainy and Snowy Lane Detection",
        "yazarlar": ["S. Kim", "J. Park"],
        "yayin_tarihi": "2025-08-11",
        "ozet": (
            "DiffRainLane combines a diffusion restoration front-end with a ResNet anchor detector "
            "on CULane, TuSimple, and ACDC. It improves night and snow F1 and Accuracy by 3.1%, "
            "but relies purely on RGB camera input without radar or LiDAR fusion."
        ),
        "baglanti": "https://arxiv.org/abs/2508.04912v2",
        "doi": None,
        "kaynak": "arxiv",
        "kategoriler": ["cs.CV"],
        "koken": "yerel_ornek",
    },
    {
        "kimlik": "arXiv:2601.07821v1",
        "baslik": "BEV-RadarLane: Multi-Modal Radar and Camera Fusion for Heavy Fog 3D Lane Detection",
        "yazarlar": ["A. Rossi", "E. Weber", "T. Demir"],
        "yayin_tarihi": "2026-01-22",
        "ozet": (
            "This study introduces a bird's-eye-view (BEV) sensor fusion network combining 4D radar "
            "and monocular camera features for 3D lane detection in heavy fog and rain. Tested on "
            "nuScenes and DAWN with strong F1 and Precision, while embedded edge deployment is left for future work."
        ),
        "baglanti": "https://arxiv.org/abs/2601.07821v1",
        "doi": None,
        "kaynak": "arxiv",
        "kategoriler": ["cs.CV", "cs.RO"],
        "koken": "yerel_ornek",
    },
]

ORNEK_OPENALEX_MAKALELERI: list[dict[str, Any]] = [
    {
        "kimlik": "W4409812301",
        "baslik": "Unsupervised Domain Adaptation for All-Weather Lane Detection in Autonomous Vehicles",
        "yazarlar": ["H. Wang", "R. Gupta"],
        "yayin_tarihi": "2025-05-09",
        "ozet": (
            "Published in IEEE Transactions on Intelligent Transportation Systems. Proposes "
            "unsupervised domain adaptation from clear daytime scenes to foggy and rainy highways "
            "using BDD100K and CULane, reporting F1, Recall, and FPS metrics."
        ),
        "baglanti": "https://doi.org/10.1109/TITS.2025.3391002",
        "doi": "10.1109/TITS.2025.3391002",
        "kaynak": "openalex",
        "kategoriler": ["IEEE T-ITS"],
        "koken": "yerel_ornek",
    },
    {
        "kimlik": "W4412004519",
        "baslik": "WeatherLaneFormer: Cross-Attention Transformer for Adverse Weather Lane Detection",
        "yazarlar": ["L. Zhang", "M. Chen"],
        "yayin_tarihi": "2025-04-02",
        "ozet": "OpenAlex duplicate record with identical DOI for testing cross-source deduplication.",
        "baglanti": "https://doi.org/10.48550/arXiv.2503.11204",
        "doi": "https://doi.org/10.48550/arXiv.2503.11204",
        "kaynak": "openalex",
        "kategoriler": ["Computer Vision"],
        "koken": "yerel_ornek",
    },
    {
        "kimlik": "W4415660092",
        "baslik": "Lightweight Knowledge Distillation for Real-Time Nighttime Lane Detection on Edge Devices",
        "yazarlar": ["D. Yılmaz", "C. Kaya"],
        "yayin_tarihi": "2026-04-14",
        "ozet": (
            "Presents a lightweight CNN with knowledge distillation achieving 68 FPS and low latency "
            "on Jetson Orin for nighttime lane detection on TuSimple and CurveLanes. "
            "Heavy snow and glare benchmarks are not yet evaluated."
        ),
        "baglanti": "https://doi.org/10.1016/j.eswa.2026.124011",
        "doi": "10.1016/j.eswa.2026.124011",
        "kaynak": "openalex",
        "kategoriler": ["Expert Systems with Applications"],
        "koken": "yerel_ornek",
    },
]

ORNEK_GITHUB_REPOLARI: list[dict[str, Any]] = [
    {
        "tam_ad": "vision-lab/WeatherLaneFormer",
        "baglanti": "https://github.com/vision-lab/WeatherLaneFormer",
        "aciklama": "Official PyTorch implementation of WeatherLaneFormer for adverse weather lane detection.",
        "yildiz": 412,
        "dil": "Python",
        "son_guncelleme": "2026-10-15",
        "guncellik_durumu": "aktif",
        "koken": "yerel_ornek",
    },
    {
        "tam_ad": "old-adas/RainLaneNet-Legacy",
        "baglanti": "https://github.com/old-adas/RainLaneNet-Legacy",
        "aciklama": "PyTorch 1.8 implementation of RainLaneNet (archived, no longer maintained).",
        "yildiz": 185,
        "dil": "Python",
        "son_guncelleme": "2023-02-10",
        "guncellik_durumu": "eski",
        "koken": "yerel_ornek",
    },
    {
        "tam_ad": "edge-drive/FastNightLane",
        "baglanti": "https://github.com/edge-drive/FastNightLane",
        "aciklama": "TensorRT and PyTorch distillation toolkit for real-time lane detection.",
        "yildiz": 94,
        "dil": "Python",
        "son_guncelleme": "2026-03-04",
        "guncellik_durumu": "durgun",
        "koken": "yerel_ornek",
    },
]


def konu_dilini_tespit_et(konu: str) -> str:
    """Kullanıcının konu metninin dilini tespit eder ('tr' veya 'en')."""
    if re.search(r"[çğıöşüÇĞİÖŞÜ]", konu):
        return "tr"
    kelimeler = set(re.findall(r"[a-zA-Z0-9]+", konu.lower()))
    tr_ipuclari = {
        "ve", "ile", "icin", "tespiti", "tahmini", "analizi", "onerisi",
        "yontemleri", "arastirma", "makale", "derin", "ogrenme", "otonom", "hava",
    }
    en_ipuclari = {
        "for", "with", "and", "the", "in", "detection", "learning", "weather",
        "lane", "driving", "neural", "segmentation", "classification", "survey",
    }
    return "en" if len(kelimeler & en_ipuclari) > len(kelimeler & tr_ipuclari) else "tr"


def uluslararasi_arama_sorgusu_hazirla(konu: str) -> str:
    """Türkçe teknik ifadeleri uluslararası arXiv/OpenAlex/GitHub araması için İngilizceye genişletir."""
    sorgu = konu.strip()
    kucuk = sorgu.lower()
    bulunan_en: list[str] = []
    for tr_ifade, en_karsilik in TR_EN_TERIM_SOZLUGU.items():
        if tr_ifade in kucuk and en_karsilik not in bulunan_en:
            bulunan_en.append(en_karsilik)
    if bulunan_en:
        return " ".join(bulunan_en)
    return sorgu


def _doi_normalize(doi: str | None) -> str | None:
    if not doi:
        return None
    temiz = doi.strip().lower()
    temiz = re.sub(r"^https?://(dx\.)?doi\.org/", "", temiz)
    return temiz or None


def _baslik_anahtari(baslik: str) -> str:
    return re.sub(r"[^a-z0-9çğıöşü]+", "", baslik.lower())


def makaleleri_tekillestir_ve_filtrele(
    makaleler: list[dict[str, Any]],
    son_yil: int = 2,
    referans_yil: int | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """
    arXiv ve OpenAlex'ten gelen makaleleri DOI ve başlık bazlı tekilleştirir;
    son_yil > 0 ise belirtilen yıl aralığındaki güncel makaleleri tutar.
    """
    simdiki_yil = referans_yil or datetime.now(timezone.utc).year
    en_eski_yil = (simdiki_yil - son_yil) if son_yil > 0 else 0

    gorulen_doi: set[str] = set()
    gorulen_baslik: set[str] = set()
    temiz_liste: list[dict[str, Any]] = []
    elenen_tekrar = 0
    elenen_eski = 0

    for ham in makaleler:
        makale = dict(ham)
        norm_doi = _doi_normalize(makale.get("doi"))
        makale["doi"] = norm_doi
        baslik_k = _baslik_anahtari(makale.get("baslik", ""))

        if (norm_doi and norm_doi in gorulen_doi) or (baslik_k and baslik_k in gorulen_baslik):
            elenen_tekrar += 1
            continue

        tarih_str = str(makale.get("yayin_tarihi", ""))
        yil_eslesme = re.match(r"(\d{4})", tarih_str)
        if en_eski_yil > 0 and yil_eslesme:
            yayin_yili = int(yil_eslesme.group(1))
            if yayin_yili < en_eski_yil:
                elenen_eski += 1
                continue

        if norm_doi:
            gorulen_doi.add(norm_doi)
        if baslik_k:
            gorulen_baslik.add(baslik_k)
        temiz_liste.append(makale)

    temiz_liste.sort(key=lambda m: str(m.get("yayin_tarihi", "")), reverse=True)
    return temiz_liste, {
        "girdi": len(makaleler),
        "cikti": len(temiz_liste),
        "elenen_tekrar": elenen_tekrar,
        "elenen_eski": elenen_eski,
    }


def veri_seti_ve_metrik_cikar(makaleler: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """2. Ajan aracı: Her makaleden kullanılan veri setlerini, metrikleri ve yöntemleri çıkarır."""
    tablo: list[dict[str, Any]] = []
    for m in makaleler:
        metin = f"{m.get('baslik', '')} {m.get('ozet', '')}"
        metin_kucuk = metin.lower()

        veri_setleri = [
            vs for vs in BILINEN_VERI_SETLERI if vs.lower() in metin_kucuk
        ]
        metrikler = [
            ad for ad, desen in BILINEN_METRIKLER if re.search(desen, metin_kucuk)
        ]
        yontemler = [
            etiket
            for etiket, ipuclari in BILINEN_YONTEMLER
            if any(ipucu in metin_kucuk for ipucu in ipuclari)
        ]

        tablo.append(
            {
                "makale_kimligi": m.get("kimlik", ""),
                "baslik": m.get("baslik", ""),
                "yayin_tarihi": m.get("yayin_tarihi", ""),
                "veri_setleri": veri_setleri or ["Belirtilmedi"],
                "metrikler": metrikler or ["Belirtilmedi"],
                "yontem_etiketleri": yontemler or ["Genel Yaklaşım"],
            }
        )
    return tablo


def github_guncellik_siniflandir(
    son_guncelleme: str, bugun: datetime | None = None
) -> str:
    """Son güncelleme tarihine göre GitHub reposunu aktif / durgun / eski olarak etiketler."""
    referans = bugun or datetime.now(timezone.utc)
    try:
        temiz = son_guncelleme.strip()[:10]
        tarih = datetime.strptime(temiz, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        gun_farki = (referans - tarih).days
        if gun_farki <= 180:
            return "aktif"
        if gun_farki <= 540:
            return "durgun"
        return "eski"
    except Exception:  # noqa: BLE001
        return "durgun"


def deterministik_konu_onerileri_uret(
    konu: str,
    makaleler: list[dict[str, Any]],
    tablo: list[dict[str, Any]],
    repolar: list[dict[str, Any]],
    dil: str = "tr",
) -> list[dict[str, Any]]:
    """
    Toplanan gerçek makale, veri seti/metrik tablosu ve GitHub güncelliğine dayanarak
    3 somut literatür eksikliği ve 3 özgün makale/proje başlığı önerir.
    """
    dayanaklar = [m["kimlik"] for m in makaleler[:3]]
    tum_yontemler = {y for s in tablo for y in s.get("yontem_etiketleri", [])}
    tum_metrikler = {mt for s in tablo for mt in s.get("metrikler", [])}
    aktif_repo_sayisi = sum(1 for r in repolar if r.get("guncellik_durumu") == "aktif")
    eski_repo_sayisi = sum(1 for r in repolar if r.get("guncellik_durumu") == "eski")

    if dil == "en":
        return [
            {
                "sira": 1,
                "eksik_nokta": (
                    "Edge latency vs. accuracy trade-off is under-reported across recent benchmarks "
                    f"(metrics observed: {', '.join(sorted(tum_metrikler)[:4])})."
                ),
                "onerilen_baslik": f"Latency-Aware Lightweight Distillation for Real-Time {konu} on Embedded Hardware",
                "neden_ozgun": (
                    "Bridges high-accuracy heavy models and real-time embedded constraints with unified FPS/latency evaluation."
                ),
                "dayanak_makaleler": dayanaklar,
            },
            {
                "sira": 2,
                "eksik_nokta": (
                    "Limited cross-dataset domain generalization and multi-modal robustness under unseen conditions "
                    f"(methods surveyed: {', '.join(sorted(tum_yontemler)[:3])})."
                ),
                "onerilen_baslik": f"Cross-Domain Multi-Modal Robustness Benchmark and Adaptation Framework for {konu}",
                "neden_ozgun": (
                    "Evaluates zero-shot transfer across multiple public benchmarks instead of single-dataset tuning."
                ),
                "dayanak_makaleler": dayanaklar,
            },
            {
                "sira": 3,
                "eksik_nokta": (
                    f"Open-source reproducibility gap ({aktif_repo_sayisi} active vs. {eski_repo_sayisi} outdated repos found on GitHub)."
                ),
                "onerilen_baslik": f"Reproducible Open-Source Benchmark Suite and Unified Evaluation Protocol for {konu}",
                "neden_ozgun": (
                    "Provides modern, maintained PyTorch code and standardized dataset/metric scripts missing in older repositories."
                ),
                "dayanak_makaleler": dayanaklar,
            },
        ]

    return [
        {
            "sira": 1,
            "eksik_nokta": (
                "Güncel çalışmaların çoğunda yüksek doğruluk raporlanırken gömülü/gerçek zamanlı gecikme "
                f"(FPS/Latency) kıyaslaması eksik kalmaktadır (gözlenen metrikler: {', '.join(sorted(tum_metrikler)[:4])})."
            ),
            "onerilen_baslik": f"{konu} İçin Gömülü Sistemlerde Gerçek Zamanlı ve Hafif Bilgi Damıtma Mimarisi",
            "neden_ozgun": (
                "Büyük modellerin başarımını korurken gerçek zamanlı donanım kısıtlarını aynı deney protokolünde ölçerek doğrudan uygulanabilir katkı sunar."
            ),
            "dayanak_makaleler": dayanaklar,
        },
        {
            "sira": 2,
            "eksik_nokta": (
                "Farklı veri setleri arası genelleme (cross-domain) ve çoklu sensör/modalite dayanıklılığı "
                f"sınırlı sayıda çalışmada test edilmiştir (incelenen yöntemler: {', '.join(sorted(tum_yontemler)[:3])})."
            ),
            "onerilen_baslik": f"{konu} Probleminde Çoklu Veri Seti Genellemesi ve Uyarlanabilir Alan Aktarımı",
            "neden_ozgun": (
                "Tek bir veri setine ezberleyen yaklaşımlar yerine farklı koşullar arasında sıfır-atış/az-örnekli genelleme başarımını sistematik karşılaştırır."
            ),
            "dayanak_makaleler": dayanaklar,
        },
        {
            "sira": 3,
            "eksik_nokta": (
                f"Açık kaynak tekrarlanabilirlik açığı: GitHub taramasında {aktif_repo_sayisi} aktif repoya karşılık "
                f"{eski_repo_sayisi} eski/güncellenmeyen kod tabanı tespit edildi."
            ),
            "onerilen_baslik": f"{konu} Alanında Tekrarlanabilir Açık Kaynak Kıyaslama (Benchmark) Çerçevesi ve Analizi",
            "neden_ozgun": (
                "Eski bağımlılıklarda kalmış kodları güncel kütüphanelerle tek bir standart kıyaslama çatısında birleştirerek literatürde doğrudan referans alınabilir bir kaynak oluşturur."
            ),
            "dayanak_makaleler": dayanaklar,
        },
    ]
