"""Roblox Public Server API client and Windows launcher utilities."""

from __future__ import annotations

import os
import random
import re
import subprocess
import time
from dataclasses import dataclass
from typing import Iterable, Optional

import psutil
import requests

DEFAULT_PLACE_ID = "98664161516921"  # Catch a Monster (LDS II)
DEFAULT_GAME_NAME = "Catch a Monster"

ROBLOX_SERVERS_API = (
    "https://games.roblox.com/v1/games/{place_id}/servers/Public"
)

PLACE_ID_URL_RE = re.compile(r"roblox\.com/games/(\d+)", re.IGNORECASE)


@dataclass(frozen=True)
class ServerInfo:
    """Represents a single public Roblox game server."""

    id: str
    playing: int
    max_players: int
    ping: Optional[int] = None
    fps: Optional[float] = None

    @property
    def is_full(self) -> bool:
        return self.max_players > 0 and self.playing >= self.max_players


class RobloxApiError(RuntimeError):
    """Raised when the Roblox public servers API fails."""


def parse_place_id(raw_value: str) -> str:
    """Extract a numeric Roblox Place ID from a raw ID or Roblox game URL."""
    cleaned = raw_value.strip()
    if not cleaned:
        raise ValueError("Place ID atau link game tidak boleh kosong.")

    if cleaned.isdigit():
        return cleaned

    match = PLACE_ID_URL_RE.search(cleaned)
    if match:
        return match.group(1)

    raise ValueError(
        "Format Place ID tidak valid. Masukkan angka Place ID atau link "
        "roblox.com/games/<ID>/..."
    )


VALID_LIMITS = (10, 25, 50, 100)


def normalize_limit(limit: int) -> int:
    """Map an integer to the closest valid Roblox API page limit (10, 25, 50, 100)."""
    for val in VALID_LIMITS:
        if limit <= val:
            return val
    return 100


def fetch_public_servers(
    place_id: str,
    sort_order: str = "Asc",
    limit: int = 10,
    max_pages: int = 1,
    exclude_full: bool = True,
    timeout: float = 10.0,
) -> list[ServerInfo]:
    """Fetch public servers for a Roblox Place ID (1 request by default to avoid 429)."""
    if sort_order not in ("Asc", "Desc"):
        sort_order = "Asc"

    api_limit = normalize_limit(limit)
    servers: list[ServerInfo] = []
    seen_ids: set[str] = set()
    cursor: Optional[str] = None
    url = ROBLOX_SERVERS_API.format(place_id=place_id)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RobloxServerHopper/1.1",
        "Accept": "application/json",
    }

    for page_idx in range(max(1, max_pages)):
        if page_idx > 0:
            # Polite delay between pages if multi-page fetch is ever used
            time.sleep(1.2)

        params: dict[str, str | int] = {
            "sortOrder": sort_order,
            "limit": api_limit,
            "excludeFullGames": "true" if exclude_full else "false",
        }
        if cursor:
            params["cursor"] = cursor

        response = None
        last_error: Optional[Exception] = None

        for attempt in range(3):
            try:
                response = requests.get(
                    url, params=params, headers=headers, timeout=timeout
                )
            except requests.RequestException as exc:
                last_error = exc
                time.sleep(1.5 * (attempt + 1))
                continue

            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                wait_sec = (
                    float(retry_after)
                    if retry_after and retry_after.isdigit()
                    else 3.5 * (attempt + 1)
                )
                time.sleep(min(wait_sec, 10.0))
                continue
            break

        if response is None:
            raise RobloxApiError(f"Gagal terhubung ke API Roblox: {last_error}")

        if response.status_code == 429:
            raise RobloxApiError(
                "API Roblox sedang rate-limit (429). Tunggu beberapa detik lalu coba lagi."
            )

        if response.status_code == 400 or response.status_code == 404:
            raise RobloxApiError(
                f"Place ID {place_id} tidak ditemukan atau tidak valid (HTTP {response.status_code})."
            )

        if response.status_code != 200:
            raise RobloxApiError(
                f"API Roblox mengembalikan status HTTP {response.status_code}."
            )

        payload = response.json()
        raw_list = payload.get("data", [])

        for item in raw_list:
            job_id = item.get("id")
            if not job_id or job_id in seen_ids:
                continue
            seen_ids.add(job_id)

            playing = int(item.get("playing", 0))
            max_players = int(item.get("maxPlayers", 0))
            ping_val = item.get("ping")
            fps_val = item.get("fps")

            info = ServerInfo(
                id=str(job_id),
                playing=playing,
                max_players=max_players,
                ping=int(ping_val) if ping_val is not None else None,
                fps=float(fps_val) if fps_val is not None else None,
            )
            if exclude_full and info.is_full:
                continue
            servers.append(info)

        cursor = payload.get("nextPageCursor")
        if not cursor:
            break

    return servers


def build_server_queue(
    servers: Iterable[ServerInfo],
    mode: str = "lowest",
    visited_ids: Optional[set[str]] = None,
    min_players: int = 1,
    max_players: int = 12,
) -> list[ServerInfo]:
    """Filter and order all eligible servers into a 1-by-1 hop queue."""
    visited = visited_ids or set()
    candidates = [s for s in servers if not s.is_full and s.id not in visited]
    if not candidates:
        return []

    if mode == "range":
        low = min(min_players, max_players)
        high = max(min_players, max_players)
        in_range = [s for s in candidates if low <= s.playing <= high]
        random.shuffle(in_range)
        return in_range

    if mode == "random":
        random.shuffle(candidates)
        return candidates

    # Default: "lowest" (Paling Sepi) sorted by player count asc, then ping asc
    candidates.sort(
        key=lambda s: (s.playing, s.ping if s.ping is not None else 9999)
    )
    return candidates


def pick_server(
    servers: Iterable[ServerInfo],
    mode: str = "lowest",
    visited_ids: Optional[set[str]] = None,
    min_players: int = 1,
    max_players: int = 12,
) -> Optional[ServerInfo]:
    """Select a single target server according to mode while skipping visited servers."""
    queue = build_server_queue(
        servers=servers,
        mode=mode,
        visited_ids=visited_ids,
        min_players=min_players,
        max_players=max_players,
    )
    if not queue:
        return None

    if mode == "lowest":
        min_playing = queue[0].playing
        best_tier = [s for s in queue if s.playing == min_playing][:5]
        return random.choice(best_tier)

    return queue[0]


def close_roblox_client() -> int:
    """Terminate running standard Roblox Player processes on Windows."""
    target_names = {"robloxplayerbeta.exe", "robloxplayerlauncher.exe"}
    closed = 0

    for proc in psutil.process_iter(attrs=["pid", "name"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if name in target_names:
                proc.terminate()
                closed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if closed > 0:
        # Give processes a moment to exit gracefully before force-killing
        time.sleep(0.6)
        for proc in psutil.process_iter(attrs=["pid", "name"]):
            try:
                name = (proc.info.get("name") or "").lower()
                if name in target_names:
                    proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

    return closed


def launch_roblox_server(place_id: str, job_id: str) -> str:
    """Launch Roblox Player directly into the given Place ID and server Job ID."""
    deeplink = (
        f"roblox://experiences/start?placeId={place_id}&gameInstanceId={job_id}"
    )
    if os.name == "nt":
        os.startfile(deeplink)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", deeplink])
    return deeplink
