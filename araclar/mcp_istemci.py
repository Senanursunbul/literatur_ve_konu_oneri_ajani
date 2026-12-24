from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJE_KOKU = Path(__file__).resolve().parent.parent


class LiteraturMCPIstemcisi:
    """araclar/mcp_sunucu.py sunucusuna gerçek MCP stdio aktarımı ile bağlanan zaman aşımı korumalı istemci."""

    def __init__(self, zaman_asimi_saniye: float | None = None) -> None:
        self.zaman_asimi_saniye = zaman_asimi_saniye or float(
            os.getenv("MCP_TIMEOUT_SECONDS", "20")
        )

    async def arac_cagir(
        self, arac_adi: str, argumanlar: dict[str, Any]
    ) -> dict[str, Any]:
        sunucu_parametreleri = StdioServerParameters(
            command=sys.executable,
            args=["-m", "araclar.mcp_sunucu"],
            cwd=str(PROJE_KOKU),
            env=os.environ.copy(),
        )

        async def _calistir() -> dict[str, Any]:
            async with stdio_client(sunucu_parametreleri) as (okuma_akisi, yazma_akisi):
                async with ClientSession(okuma_akisi, yazma_akisi) as oturum:
                    await oturum.initialize()
                    sonuc = await oturum.call_tool(arac_adi, argumanlar)
                    parcalar = [
                        getattr(blok, "text", "")
                        for blok in getattr(sonuc, "content", [])
                        if getattr(blok, "text", None)
                    ]
                    ham_metin = "\n".join(parcalar).strip()
                    if not ham_metin:
                        return {"arac": arac_adi, "uyari": "Boş MCP yanıtı"}
                    return json.loads(ham_metin)

        return await asyncio.wait_for(_calistir(), timeout=self.zaman_asimi_saniye)

    async def araclari_listele(self) -> list[str]:
        sunucu_parametreleri = StdioServerParameters(
            command=sys.executable,
            args=["-m", "araclar.mcp_sunucu"],
            cwd=str(PROJE_KOKU),
            env=os.environ.copy(),
        )

        async def _listele() -> list[str]:
            async with stdio_client(sunucu_parametreleri) as (okuma_akisi, yazma_akisi):
                async with ClientSession(okuma_akisi, yazma_akisi) as oturum:
                    await oturum.initialize()
                    yanit = await oturum.list_tools()
                    return [a.name for a in yanit.tools]

        return await asyncio.wait_for(_listele(), timeout=self.zaman_asimi_saniye)
