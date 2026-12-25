"""Desktop GUI + Global Hotkeys for Roblox Server Hopper."""

from __future__ import annotations

import datetime
import threading
import time
import webbrowser
from typing import Optional

import customtkinter as ctk
import keyboard

from roblox_api import (
    DEFAULT_PLACE_ID,
    RobloxApiError,
    ServerInfo,
    build_server_queue,
    close_roblox_client,
    fetch_public_servers,
    launch_roblox_server,
    parse_place_id,
)
from storage import load_config, save_config

MODE_LABELS = {
    "lowest": "Lowest Players",
    "random": "Random",
    "range": "Player Range",
}
LABEL_TO_MODE = {v: k for k, v in MODE_LABELS.items()}

FETCH_LIMIT_OPTIONS = ["10", "25", "50", "100"]


class ServerHopperApp(ctk.CTk):
    """Main desktop application window for Roblox Server Hopper."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Roblox Server Hopper")
        self.geometry("620x850")
        self.minsize(560, 770)

        self.config_data = load_config()
        self.game_presets: list[dict[str, str]] = list(
            self.config_data.get("game_presets", [])
        )

        self._action_lock = threading.Lock()
        self._is_busy = False
        self._auto_hop_active = False
        self._next_hop_at: Optional[float] = None
        self._hotkeys_registered = False

        # Cached server list & per-list hopped markers (reset on Refresh Server List)
        self._raw_servers: list[ServerInfo] = []
        self._ordered_servers: list[ServerInfo] = []
        self._hopped_ids: set[str] = set()
        self._loaded_place_id: Optional[str] = None
        self._session_hops: int = 0
        self._last_refresh_at: float = 0.0

        self._build_ui()
        self._load_values_to_ui()
        self._register_hotkeys()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._tick_timer()

        self._log("Ready! Loading server list for the selected Place ID...")
        self._log("Global hotkeys active: F8 = Hop Now | F9 = Start/Stop Auto-Hop.")
        # Auto-load server list immediately on startup (1 lightweight API request)
        self.after(250, lambda: self.refresh_server_list(silent_cooldown=True))

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)
        self.grid_rowconfigure(5, weight=1)

        # Header
        header = ctk.CTkFrame(self, corner_radius=12)
        header.grid(row=0, column=0, padx=16, pady=(14, 6), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Roblox Server Hopper",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).grid(row=0, column=0, padx=16, pady=(10, 2), sticky="w")

        self.status_badge = ctk.CTkLabel(
            header,
            text="● Standby",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#4ADE80",
        )
        self.status_badge.grid(row=0, column=1, padx=16, pady=(10, 2), sticky="e")

        ctk.CTkLabel(
            header,
            text="Pre-loaded Server List (Instant Hop & Anti Rate-Limit 429)",
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
        ).grid(row=1, column=0, columnspan=2, padx=16, pady=(0, 10), sticky="w")

        # Section 1: Game Presets + Place ID + Refresh
        game_frame = ctk.CTkFrame(self, corner_radius=12)
        game_frame.grid(row=1, column=0, padx=16, pady=5, sticky="ew")
        game_frame.grid_columnconfigure(0, weight=1)

        preset_row = ctk.CTkFrame(game_frame, fg_color="transparent")
        preset_row.grid(
            row=0, column=0, columnspan=2, padx=14, pady=(10, 6), sticky="ew"
        )
        preset_row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            preset_row,
            text="Game Preset:",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=0, padx=(0, 8), sticky="w")

        self.preset_menu = ctk.CTkOptionMenu(
            preset_row,
            values=["(No presets saved)"],
            command=self._on_preset_selected,
            height=30,
        )
        self.preset_menu.grid(row=0, column=1, padx=(0, 8), sticky="ew")

        ctk.CTkButton(
            preset_row,
            text="+ Save",
            width=76,
            height=30,
            fg_color="#059669",
            hover_color="#047857",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._save_current_as_preset,
        ).grid(row=0, column=2, padx=(0, 6))

        ctk.CTkButton(
            preset_row,
            text="Delete",
            width=66,
            height=30,
            fg_color="#7F1D1D",
            hover_color="#991B1B",
            font=ctk.CTkFont(size=12),
            command=self._delete_selected_preset,
        ).grid(row=0, column=3)

        ctk.CTkLabel(
            game_frame,
            text="Roblox Place ID or Game URL",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#D1D5DB",
        ).grid(row=1, column=0, columnspan=2, padx=14, pady=(2, 4), sticky="w")

        self.place_entry = ctk.CTkEntry(
            game_frame,
            placeholder_text="Enter Place ID or paste roblox.com/games/... URL",
            height=34,
        )
        self.place_entry.grid(row=2, column=0, padx=(14, 8), pady=(0, 10), sticky="ew")

        self.refresh_btn = ctk.CTkButton(
            game_frame,
            text="↻ Refresh Server List",
            width=165,
            height=34,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.refresh_server_list,
        )
        self.refresh_btn.grid(row=2, column=1, padx=(0, 14), pady=(0, 10))

        # Section 2: Filter, Mode & Fetch Limit
        filter_frame = ctk.CTkFrame(self, corner_radius=12)
        filter_frame.grid(row=2, column=0, padx=16, pady=5, sticky="ew")
        filter_frame.grid_columnconfigure(0, weight=1)

        top_filter = ctk.CTkFrame(filter_frame, fg_color="transparent")
        top_filter.grid(row=0, column=0, padx=14, pady=(10, 6), sticky="ew")

        ctk.CTkLabel(
            top_filter,
            text="Server Selection Strategy",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left")

        # Pack dropdown first on the right so "Load Count:" sits cleanly to its left
        self.limit_menu = ctk.CTkOptionMenu(
            top_filter,
            values=FETCH_LIMIT_OPTIONS,
            width=72,
            height=26,
        )
        self.limit_menu.pack(side="right")

        ctk.CTkLabel(
            top_filter,
            text="Load Count:",
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
        ).pack(side="right", padx=(8, 6))

        self.mode_selector = ctk.CTkSegmentedButton(
            filter_frame,
            values=list(MODE_LABELS.values()),
            command=self._on_mode_change,
            height=32,
        )
        self.mode_selector.grid(row=1, column=0, padx=14, pady=(0, 8), sticky="ew")

        range_row = ctk.CTkFrame(filter_frame, fg_color="transparent")
        range_row.grid(row=2, column=0, padx=14, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(range_row, text="Min Players:").pack(side="left", padx=(0, 6))
        self.min_entry = ctk.CTkEntry(range_row, width=60, height=28)
        self.min_entry.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(range_row, text="Max Players:").pack(side="left", padx=(0, 6))
        self.max_entry = ctk.CTkEntry(range_row, width=60, height=28)
        self.max_entry.pack(side="left", padx=(0, 10))

        self.apply_range_btn = ctk.CTkButton(
            range_row,
            text="Apply",
            width=76,
            height=28,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self._rebuild_local_order,
        )
        self.apply_range_btn.pack(side="left")

        # Section 3: Auto-Hop, Countdown Counter & Action Buttons
        ctrl_frame = ctk.CTkFrame(self, corner_radius=12)
        ctrl_frame.grid(row=3, column=0, padx=16, pady=5, sticky="ew")
        ctrl_frame.grid_columnconfigure((0, 1), weight=1)

        interval_row = ctk.CTkFrame(ctrl_frame, fg_color="transparent")
        interval_row.grid(
            row=0, column=0, columnspan=2, padx=14, pady=(10, 4), sticky="ew"
        )

        ctk.CTkLabel(
            interval_row,
            text="Auto-Hop Interval:",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left", padx=(0, 8))

        self.interval_entry = ctk.CTkEntry(interval_row, width=68, height=30)
        self.interval_entry.pack(side="left", padx=(0, 8))

        self.unit_menu = ctk.CTkOptionMenu(
            interval_row,
            values=["Seconds", "Minutes"],
            width=96,
            height=30,
        )
        self.unit_menu.pack(side="left", padx=(0, 12))

        self.auto_close_var = ctk.BooleanVar(value=True)
        self.auto_close_cb = ctk.CTkCheckBox(
            ctrl_frame,
            text="Auto-close existing Roblox client before joining a new server (recommended)",
            variable=self.auto_close_var,
            font=ctk.CTkFont(size=12),
        )
        self.auto_close_cb.grid(
            row=1, column=0, columnspan=2, padx=14, pady=(4, 8), sticky="w"
        )

        # Dedicated Countdown & Queue Counter Panel
        counter_panel = ctk.CTkFrame(
            ctrl_frame, corner_radius=10, fg_color="#111827"
        )
        counter_panel.grid(
            row=2, column=0, columnspan=2, padx=14, pady=(0, 10), sticky="ew"
        )
        counter_panel.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkLabel(
            counter_panel,
            text="COUNTDOWN",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="#9CA3AF",
        ).grid(row=0, column=0, padx=10, pady=(8, 0))
        self.countdown_label = ctk.CTkLabel(
            counter_panel,
            text="00:00",
            font=ctk.CTkFont(family="Consolas", size=26, weight="bold"),
            text_color="#60A5FA",
        )
        self.countdown_label.grid(row=1, column=0, padx=10, pady=(0, 8))

        ctk.CTkLabel(
            counter_panel,
            text="HOPPED",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="#9CA3AF",
        ).grid(row=0, column=1, padx=10, pady=(8, 0))
        self.queue_label = ctk.CTkLabel(
            counter_panel,
            text="0 / 0",
            font=ctk.CTkFont(family="Consolas", size=22, weight="bold"),
            text_color="#34D399",
        )
        self.queue_label.grid(row=1, column=1, padx=10, pady=(0, 8))

        ctk.CTkLabel(
            counter_panel,
            text="SESSION HOPS",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="#9CA3AF",
        ).grid(row=0, column=2, padx=10, pady=(8, 0))
        self.session_hop_label = ctk.CTkLabel(
            counter_panel,
            text="0",
            font=ctk.CTkFont(family="Consolas", size=22, weight="bold"),
            text_color="#FBBF24",
        )
        self.session_hop_label.grid(row=1, column=2, padx=10, pady=(0, 8))

        self.hop_btn = ctk.CTkButton(
            ctrl_frame,
            text="Hop Now  (F8)",
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.trigger_manual_hop,
        )
        self.hop_btn.grid(row=3, column=0, padx=(14, 6), pady=(0, 12), sticky="ew")

        self.auto_hop_btn = ctk.CTkButton(
            ctrl_frame,
            text="Start Auto-Hop  (F9)",
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#059669",
            hover_color="#047857",
            command=self.toggle_auto_hop,
        )
        self.auto_hop_btn.grid(row=3, column=1, padx=(6, 14), pady=(0, 12), sticky="ew")

        # Section 4: Loaded Server List (shows hopped vs ready status)
        list_frame = ctk.CTkFrame(self, corner_radius=12)
        list_frame.grid(row=4, column=0, padx=16, pady=5, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(1, weight=1)

        list_header = ctk.CTkFrame(list_frame, fg_color="transparent")
        list_header.grid(row=0, column=0, padx=14, pady=(8, 2), sticky="ew")

        self.list_title_label = ctk.CTkLabel(
            list_header,
            text="Active Server List (0 servers)",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.list_title_label.pack(side="left")

        ctk.CTkLabel(
            list_header,
            text="✓ markers reset on Refresh Server List",
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF",
        ).pack(side="right")

        self.server_list_box = ctk.CTkTextbox(
            list_frame,
            font=ctk.CTkFont(family="Consolas", size=12),
            state="disabled",
            height=135,
            wrap="none",
        )
        self.server_list_box.grid(row=1, column=0, padx=14, pady=(2, 10), sticky="nsew")

        # Section 5: Activity Log
        log_frame = ctk.CTkFrame(self, corner_radius=12)
        log_frame.grid(row=5, column=0, padx=16, pady=(5, 4), sticky="nsew")
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            log_frame,
            text="Activity Log",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=0, padx=14, pady=(8, 2), sticky="w")

        self.log_box = ctk.CTkTextbox(
            log_frame,
            font=ctk.CTkFont(family="Consolas", size=11),
            state="disabled",
            height=105,
            wrap="word",
        )
        self.log_box.grid(row=1, column=0, padx=14, pady=(2, 10), sticky="nsew")

        # Footer / Credit
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=6, column=0, padx=16, pady=(2, 10), sticky="ew")

        credit_wrap = ctk.CTkFrame(footer, fg_color="transparent")
        credit_wrap.pack(anchor="center")

        ctk.CTkLabel(
            credit_wrap,
            text="Created by ",
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF",
        ).pack(side="left")

        ig_link = ctk.CTkLabel(
            credit_wrap,
            text="@Refgiufi",
            font=ctk.CTkFont(size=11, weight="bold", underline=True),
            text_color="#60A5FA",
            cursor="hand2",
        )
        ig_link.pack(side="left")
        ig_link.bind(
            "<Button-1>",
            lambda _e: webbrowser.open("https://www.instagram.com/refgiufi/"),
        )
        ig_link.bind("<Enter>", lambda _e: ig_link.configure(text_color="#93C5FD"))
        ig_link.bind("<Leave>", lambda _e: ig_link.configure(text_color="#60A5FA"))

        ctk.CTkLabel(
            credit_wrap,
            text="  •  Instagram",
            font=ctk.CTkFont(size=11),
            text_color="#6B7280",
        ).pack(side="left")

    # ------------------------------------------------------------------
    # State & Config Helpers
    # ------------------------------------------------------------------
    def _load_values_to_ui(self) -> None:
        self.place_entry.delete(0, "end")
        current_pid = str(self.config_data.get("place_id", DEFAULT_PLACE_ID))
        self.place_entry.insert(0, current_pid)
        self._refresh_preset_dropdown(select_place_id=current_pid)

        saved_limit = str(self.config_data.get("fetch_limit", 10))
        self.limit_menu.set(
            saved_limit if saved_limit in FETCH_LIMIT_OPTIONS else "10"
        )

        saved_mode = self.config_data.get("mode", "lowest")
        mode_label = MODE_LABELS.get(saved_mode, MODE_LABELS["lowest"])
        self.mode_selector.set(mode_label)

        self.min_entry.delete(0, "end")
        self.min_entry.insert(0, str(self.config_data.get("min_players", 1)))

        self.max_entry.delete(0, "end")
        self.max_entry.insert(0, str(self.config_data.get("max_players", 5)))

        self._update_range_inputs_state(mode_label)

        self.interval_entry.delete(0, "end")
        self.interval_entry.insert(0, str(self.config_data.get("interval_value", 60)))

        unit = self.config_data.get("interval_unit", "Seconds")
        self.unit_menu.set(unit if unit in ("Seconds", "Minutes") else "Seconds")

        self.auto_close_var.set(bool(self.config_data.get("auto_close_roblox", True)))
        self._update_counters_ui()

    def _collect_and_save_config(self) -> None:
        try:
            place_id = parse_place_id(self.place_entry.get())
        except ValueError:
            place_id = self.config_data.get("place_id", DEFAULT_PLACE_ID)

        mode = LABEL_TO_MODE.get(self.mode_selector.get(), "lowest")

        self.config_data = {
            "place_id": place_id,
            "mode": mode,
            "min_players": self._parse_int(self.min_entry.get(), 1, minimum=0),
            "max_players": self._parse_int(self.max_entry.get(), 5, minimum=1),
            "fetch_limit": self._parse_int(self.limit_menu.get(), 10, minimum=10),
            "interval_value": self._parse_int(self.interval_entry.get(), 60, minimum=5),
            "interval_unit": self.unit_menu.get(),
            "auto_close_roblox": bool(self.auto_close_var.get()),
            "visited_servers": list(self._hopped_ids),
            "game_presets": list(self.game_presets),
        }
        save_config(self.config_data)

    @staticmethod
    def _parse_int(raw: str, default: int, minimum: int = 0) -> int:
        try:
            value = int(raw.strip())
            return max(minimum, value)
        except (ValueError, AttributeError):
            return default

    def _get_interval_seconds(self) -> int:
        val = self._parse_int(self.interval_entry.get(), 60, minimum=1)
        if self.unit_menu.get() == "Minutes":
            return max(10, val * 60)
        return max(10, val)

    @staticmethod
    def _format_preset_label(preset: dict[str, str]) -> str:
        return f"{preset['name']} ({preset['place_id']})"

    def _refresh_preset_dropdown(
        self, select_place_id: Optional[str] = None
    ) -> None:
        if not self.game_presets:
            self.preset_menu.configure(values=["(No presets saved)"])
            self.preset_menu.set("(No presets saved)")
            return

        labels = [self._format_preset_label(p) for p in self.game_presets]
        self.preset_menu.configure(values=labels)

        if select_place_id:
            for p, lbl in zip(self.game_presets, labels):
                if p["place_id"] == select_place_id:
                    self.preset_menu.set(lbl)
                    return

        self.preset_menu.set(labels[0])

    def _on_preset_selected(self, selected_label: str) -> None:
        for preset in self.game_presets:
            if self._format_preset_label(preset) == selected_label:
                self.place_entry.delete(0, "end")
                self.place_entry.insert(0, preset["place_id"])
                self._collect_and_save_config()
                self._log(
                    f"Switched game to preset '{preset['name']}' (Place ID: {preset['place_id']})."
                )
                if not self._is_busy:
                    self.refresh_server_list(silent_cooldown=False)
                return

    def _save_current_as_preset(self) -> None:
        try:
            place_id = parse_place_id(self.place_entry.get())
        except ValueError as exc:
            self._log(f"Error: {exc}")
            return

        dialog = ctk.CTkInputDialog(
            text=f"Enter a game name for Place ID {place_id}:",
            title="Save Game Preset",
        )
        name = dialog.get_input()
        if not name or not name.strip():
            return
        clean_name = name.strip()

        updated = False
        for preset in self.game_presets:
            if preset["place_id"] == place_id:
                preset["name"] = clean_name
                updated = True
                break
        if not updated:
            self.game_presets.append({"name": clean_name, "place_id": place_id})

        self._refresh_preset_dropdown(select_place_id=place_id)
        self._collect_and_save_config()
        self._log(f"Saved game preset '{clean_name}' ({place_id}).")

    def _delete_selected_preset(self) -> None:
        if not self.game_presets:
            self._log("No presets available to delete.")
            return

        selected = self.preset_menu.get()
        removed = None
        for idx, preset in enumerate(self.game_presets):
            if self._format_preset_label(preset) == selected:
                removed = self.game_presets.pop(idx)
                break

        if removed is None:
            self._log("Select a preset to delete first.")
            return

        self._refresh_preset_dropdown()
        self._collect_and_save_config()
        self._log(
            f"Deleted game preset '{removed['name']}' ({removed['place_id']})."
        )

    def _update_range_inputs_state(self, selected_label: str) -> None:
        is_range = LABEL_TO_MODE.get(selected_label) == "range"
        state = "normal" if is_range else "disabled"
        self.min_entry.configure(state=state)
        self.max_entry.configure(state=state)
        self.apply_range_btn.configure(state=state)

    def _on_mode_change(self, selected_label: str) -> None:
        self._update_range_inputs_state(selected_label)
        self._rebuild_local_order()

    def _rebuild_local_order(self) -> None:
        """Re-filter and re-order the already-loaded server list locally (zero API call)."""
        if not self._raw_servers:
            return
        mode = LABEL_TO_MODE.get(self.mode_selector.get(), "lowest")
        min_p = self._parse_int(self.min_entry.get(), 1, minimum=0)
        max_p = self._parse_int(self.max_entry.get(), 5, minimum=1)

        self._ordered_servers = build_server_queue(
            servers=self._raw_servers,
            mode=mode,
            visited_ids=set(),
            min_players=min_p,
            max_players=max_p,
        )
        self._render_server_list()
        self._update_counters_ui()

    def _render_server_list(self) -> None:
        total = len(self._ordered_servers)
        hopped_in_list = sum(
            1 for s in self._ordered_servers if s.id in self._hopped_ids
        )
        self.list_title_label.configure(
            text=f"Active Server List ({total} servers • {hopped_in_list} hopped)"
        )

        lines: list[str] = []
        if not self._ordered_servers:
            lines.append("  No servers loaded yet. Click 'Refresh Server List'.")
        else:
            for idx, srv in enumerate(self._ordered_servers, start=1):
                is_hopped = srv.id in self._hopped_ids
                status = "[✓ HOPPED]" if is_hopped else "[• READY ]"
                ping_str = f"{srv.ping:>3}ms" if srv.ping is not None else "  N/A"
                players_str = f"{srv.playing:>2}/{srv.max_players:<2}"
                lines.append(
                    f" {idx:>2}. {status}  ID: {srv.id[:8]}...  |  Players: {players_str}  |  Ping: {ping_str}"
                )

        self.server_list_box.configure(state="normal")
        self.server_list_box.delete("1.0", "end")
        self.server_list_box.insert("1.0", "\n".join(lines))
        self.server_list_box.configure(state="disabled")

    def _update_counters_ui(self) -> None:
        total = len(self._ordered_servers)
        hopped_in_list = sum(
            1 for s in self._ordered_servers if s.id in self._hopped_ids
        )
        self.queue_label.configure(text=f"{hopped_in_list} / {total}")
        self.session_hop_label.configure(text=str(self._session_hops))

    @staticmethod
    def _format_countdown(seconds: int) -> str:
        seconds = max(0, seconds)
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"

    def _set_status(self, text: str, color: str) -> None:
        self.status_badge.configure(text=text, text_color=color)

    def _log(self, message: str) -> None:
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {message}\n"

        def _append() -> None:
            self.log_box.configure(state="normal")
            self.log_box.insert("end", line)
            self.log_box.see("end")
            self.log_box.configure(state="disabled")

        if threading.current_thread() is threading.main_thread():
            _append()
        else:
            self.after(0, _append)

    # ------------------------------------------------------------------
    # Global Hotkeys
    # ------------------------------------------------------------------
    def _register_hotkeys(self) -> None:
        try:
            keyboard.add_hotkey("f8", lambda: self.after(0, self.trigger_manual_hop))
            keyboard.add_hotkey("f9", lambda: self.after(0, self.toggle_auto_hop))
            self._hotkeys_registered = True
        except Exception as exc:
            self._log(f"Warning: Global hotkeys could not be registered ({exc}).")

    # ------------------------------------------------------------------
    # Refresh Server List (1 single lightweight API request)
    # ------------------------------------------------------------------
    def refresh_server_list(
        self, silent_cooldown: bool = False, auto_hop_after: bool = False
    ) -> None:
        if not silent_cooldown:
            elapsed = time.monotonic() - self._last_refresh_at
            if elapsed < 3.0:
                wait_left = int(round(3.0 - elapsed))
                self._log(
                    f"Please wait {max(1, wait_left)}s before refreshing again to avoid HTTP 429 rate-limits."
                )
                return

        if not self._action_lock.acquire(blocking=False):
            self._log("Another operation is currently in progress, please wait...")
            return

        try:
            place_id = parse_place_id(self.place_entry.get())
        except ValueError as exc:
            self._log(f"Error: {exc}")
            self._action_lock.release()
            return

        self._is_busy = True
        self.refresh_btn.configure(state="disabled", text="Loading...")
        self.hop_btn.configure(state="disabled")
        self._set_status("● Loading Servers...", "#FBBF24")

        mode = LABEL_TO_MODE.get(self.mode_selector.get(), "lowest")
        min_p = self._parse_int(self.min_entry.get(), 1, minimum=0)
        max_p = self._parse_int(self.max_entry.get(), 5, minimum=1)
        limit = self._parse_int(self.limit_menu.get(), 10, minimum=10)

        self._collect_and_save_config()

        worker = threading.Thread(
            target=self._refresh_worker,
            args=(place_id, mode, min_p, max_p, limit, auto_hop_after),
            daemon=True,
        )
        worker.start()

    def _refresh_worker(
        self,
        place_id: str,
        mode: str,
        min_players: int,
        max_players: int,
        limit: int,
        auto_hop_after: bool,
    ) -> None:
        success = False
        try:
            sort_order = "Asc" if mode == "lowest" else "Desc"
            self._log(
                f"Fetching {limit} public servers (Place ID: {place_id}, 1 request)..."
            )
            servers = fetch_public_servers(
                place_id=place_id,
                sort_order=sort_order,
                limit=limit,
                max_pages=1,
                exclude_full=True,
            )
            self._last_refresh_at = time.monotonic()

            if not servers:
                self._log("No available public servers found at the moment.")
                return

            # Reset hopped markers when server list is refreshed
            self._raw_servers = servers
            self._hopped_ids.clear()
            self._loaded_place_id = place_id
            self._ordered_servers = build_server_queue(
                servers=servers,
                mode=mode,
                visited_ids=set(),
                min_players=min_players,
                max_players=max_players,
            )

            self.after(0, self._render_server_list)
            self.after(0, self._update_counters_ui)
            self.after(0, self._collect_and_save_config)

            self._log(
                f"Loaded {len(self._ordered_servers)} servers ready to hop! "
                "All ✓ markers have been reset."
            )
            success = True
        except RobloxApiError as exc:
            self._log(f"API Error: {exc}")
        except Exception as exc:
            self._log(f"Unexpected error while refreshing: {exc}")
        finally:
            self.after(0, lambda: self._finish_refresh(success, auto_hop_after))

    def _finish_refresh(self, success: bool, auto_hop_after: bool) -> None:
        self._is_busy = False
        self.refresh_btn.configure(state="normal", text="↻ Refresh Server List")
        self.hop_btn.configure(state="normal")
        if self._action_lock.locked():
            self._action_lock.release()

        if self._auto_hop_active:
            self._set_status("● Auto-Hop Active", "#60A5FA")
            if auto_hop_after and success:
                self._start_hop_from_cache()
            elif auto_hop_after and not success:
                self._next_hop_at = time.monotonic() + self._get_interval_seconds()
        else:
            self._set_status("● Standby", "#4ADE80")

    # ------------------------------------------------------------------
    # Instant Hop Logic (Uses Pre-Loaded Server List — Zero API Delay!)
    # ------------------------------------------------------------------
    def _get_next_unhopped_server(self) -> Optional[ServerInfo]:
        for srv in self._ordered_servers:
            if srv.id not in self._hopped_ids:
                return srv
        return None

    def trigger_manual_hop(self) -> None:
        if self._is_busy:
            self._log("Another operation is currently in progress, please wait...")
            return

        try:
            current_pid = parse_place_id(self.place_entry.get())
        except ValueError as exc:
            self._log(f"Error: {exc}")
            return

        if not self._ordered_servers or self._loaded_place_id != current_pid:
            self._log("Server list not loaded for this Place ID yet. Refreshing first...")
            self.refresh_server_list(silent_cooldown=True, auto_hop_after=False)
            return

        target = self._get_next_unhopped_server()
        if target is None:
            self._log(
                "All servers in the list are marked ✓ HOPPED! "
                "Click 'Refresh Server List' to fetch a fresh batch."
            )
            return

        self._start_hop_from_cache()

    def toggle_auto_hop(self) -> None:
        if self._auto_hop_active:
            self._auto_hop_active = False
            self._next_hop_at = None
            self.auto_hop_btn.configure(
                text="Start Auto-Hop  (F9)",
                fg_color="#059669",
                hover_color="#047857",
            )
            self.countdown_label.configure(text="00:00", text_color="#60A5FA")
            self._set_status("● Standby", "#4ADE80")
            self._log("Auto-Hop stopped.")
            return

        try:
            current_pid = parse_place_id(self.place_entry.get())
        except ValueError as exc:
            self._log(f"Error: {exc}")
            return

        interval_sec = self._get_interval_seconds()
        self._auto_hop_active = True
        self._next_hop_at = None
        self.auto_hop_btn.configure(
            text="Stop Auto-Hop  (F9)",
            fg_color="#DC2626",
            hover_color="#B91C1C",
        )
        self._set_status("● Auto-Hop Active", "#60A5FA")
        self._log(
            f"Auto-Hop started (every {interval_sec}s). Hopping 1-by-1 from loaded list..."
        )

        if (
            self._loaded_place_id == current_pid
            and self._get_next_unhopped_server() is not None
        ):
            self._start_hop_from_cache()
        else:
            self.refresh_server_list(silent_cooldown=True, auto_hop_after=True)

    def _tick_timer(self) -> None:
        if self._auto_hop_active:
            if self._is_busy:
                self.countdown_label.configure(text="HOP...", text_color="#FBBF24")
            elif self._next_hop_at is not None:
                remaining = int(round(self._next_hop_at - time.monotonic()))
                if remaining <= 0:
                    self._next_hop_at = None
                    self.countdown_label.configure(text="HOP...", text_color="#FBBF24")
                    if self._get_next_unhopped_server() is not None:
                        self._start_hop_from_cache()
                    else:
                        self._log(
                            "All servers in the list have been hopped. Auto-refreshing fresh list..."
                        )
                        self.refresh_server_list(
                            silent_cooldown=True, auto_hop_after=True
                        )
                else:
                    color = "#F87171" if remaining <= 5 else "#60A5FA"
                    self.countdown_label.configure(
                        text=self._format_countdown(remaining), text_color=color
                    )
        else:
            if self._is_busy:
                self.countdown_label.configure(text="...", text_color="#FBBF24")
            else:
                self.countdown_label.configure(text="00:00", text_color="#60A5FA")

        self.after(250, self._tick_timer)

    def _start_hop_from_cache(self) -> None:
        if not self._action_lock.acquire(blocking=False):
            return

        target = self._get_next_unhopped_server()
        if target is None:
            self._action_lock.release()
            return

        place_id = self._loaded_place_id or DEFAULT_PLACE_ID
        auto_close = bool(self.auto_close_var.get())

        self._is_busy = True
        self.hop_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self._set_status("● Joining Server...", "#FBBF24")

        worker = threading.Thread(
            target=self._hop_worker,
            args=(place_id, target, auto_close),
            daemon=True,
        )
        worker.start()

    def _hop_worker(
        self, place_id: str, target: ServerInfo, auto_close: bool
    ) -> None:
        try:
            if auto_close:
                closed = close_roblox_client()
                if closed > 0:
                    self._log(f"Closed {closed} existing Roblox process(es)...")
                    time.sleep(1.0)

            launch_roblox_server(place_id, target.id)
            self._hopped_ids.add(target.id)
            self._session_hops += 1

            self.after(0, self._render_server_list)
            self.after(0, self._update_counters_ui)
            self.after(0, self._collect_and_save_config)

            ping_str = f"{target.ping}ms" if target.ping is not None else "N/A"
            hopped_count = sum(
                1 for s in self._ordered_servers if s.id in self._hopped_ids
            )
            self._log(
                f"✓ Joined server {target.id[:8]}... [{hopped_count}/{len(self._ordered_servers)}] "
                f"| Players: {target.playing}/{target.max_players} | Ping: {ping_str}"
            )
        except Exception as exc:
            self._log(f"Failed to launch server: {exc}")
        finally:
            self.after(0, self._finish_hop)

    def _finish_hop(self) -> None:
        self._is_busy = False
        self.hop_btn.configure(state="normal")
        self.refresh_btn.configure(state="normal")
        if self._auto_hop_active:
            self._next_hop_at = time.monotonic() + self._get_interval_seconds()
            self._set_status("● Auto-Hop Active", "#60A5FA")
        else:
            self._next_hop_at = None
            self._set_status("● Standby", "#4ADE80")
        if self._action_lock.locked():
            self._action_lock.release()

    def _on_close(self) -> None:
        self._auto_hop_active = False
        self._collect_and_save_config()
        if self._hotkeys_registered:
            try:
                keyboard.unhook_all_hotkeys()
            except Exception:
                pass
        self.destroy()


def main() -> None:
    app = ServerHopperApp()
    app.mainloop()


if __name__ == "__main__":
    main()
