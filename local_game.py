"""Single-computer, hot-seat Monopoly for two to four players."""

from __future__ import annotations

import json
import random
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from math import ceil
from pathlib import Path
from tkinter import colorchooser, messagebox, ttk

from dice_rng import roll_dice_pair


BOARD_SIZE = 720
CORNER = 90
CELL = 60
STARTING_MONEY = 1500
PLAYER_COLORS = ("#e63946", "#277da1", "#f4a261", "#6a994e")
TOKEN_ICONS = ("Top Hat", "Race Car", "Scottie Dog", "Battleship")
SAVE_VERSION = 1
SAVE_FILE = Path(__file__).with_name("monopoly_autosave.json")
GROUP_COLORS = {
    "brown": "#8b5a2b",
    "light blue": "#79c9e8",
    "pink": "#d96bb3",
    "orange": "#f39c35",
    "red": "#d33f49",
    "yellow": "#f2d64b",
    "green": "#3f9b67",
    "dark blue": "#3556a8",
}


@dataclass(frozen=True)
class Space:
    name: str
    kind: str
    price: int = 0
    rent: int = 0
    group: str = ""
    amount: int = 0
    house_cost: int = 0
    rents: tuple[int, ...] = ()


def prop(name: str, price: int, group: str, house_cost: int, rents: tuple[int, int, int, int, int, int]) -> Space:
    return Space(name, "property", price, rents[0], group, house_cost=house_cost, rents=rents)


SPACES = (
    Space("GO\nCollect $200", "go"),
    prop("Mediterranean Avenue", 60, "brown", 50, (2, 10, 30, 90, 160, 250)),
    Space("Community Chest", "chest"),
    prop("Baltic Avenue", 60, "brown", 50, (4, 20, 60, 180, 320, 450)),
    Space("Income Tax\nPay $200", "tax", amount=200),
    Space("Reading Railroad", "station", price=200, rent=25),
    prop("Oriental Avenue", 100, "light blue", 50, (6, 30, 90, 270, 400, 550)),
    Space("Chance", "chance"),
    prop("Vermont Avenue", 100, "light blue", 50, (6, 30, 90, 270, 400, 550)),
    prop("Connecticut Avenue", 120, "light blue", 50, (8, 40, 100, 300, 450, 600)),
    Space("Jail / Just Visiting", "jail"),
    prop("St. Charles Place", 140, "pink", 100, (10, 50, 150, 450, 625, 750)),
    Space("Electric Company", "utility", price=150),
    prop("States Avenue", 140, "pink", 100, (10, 50, 150, 450, 625, 750)),
    prop("Virginia Avenue", 160, "pink", 100, (12, 60, 180, 500, 700, 900)),
    Space("Pennsylvania Railroad", "station", price=200, rent=25),
    prop("St. James Place", 180, "orange", 100, (14, 70, 200, 550, 750, 950)),
    Space("Community Chest", "chest"),
    prop("Tennessee Avenue", 180, "orange", 100, (14, 70, 200, 550, 750, 950)),
    prop("New York Avenue", 200, "orange", 100, (16, 80, 220, 600, 800, 1000)),
    Space("Free Parking", "parking"),
    prop("Kentucky Avenue", 220, "red", 150, (18, 90, 250, 700, 875, 1050)),
    Space("Chance", "chance"),
    prop("Indiana Avenue", 220, "red", 150, (18, 90, 250, 700, 875, 1050)),
    prop("Illinois Avenue", 240, "red", 150, (20, 100, 300, 750, 925, 1100)),
    Space("B. & O. Railroad", "station", price=200, rent=25),
    prop("Atlantic Avenue", 260, "yellow", 150, (22, 110, 330, 800, 975, 1150)),
    prop("Ventnor Avenue", 260, "yellow", 150, (22, 110, 330, 800, 975, 1150)),
    Space("Water Works", "utility", price=150),
    prop("Marvin Gardens", 280, "yellow", 150, (24, 120, 360, 850, 1025, 1200)),
    Space("Go To Jail", "go_to_jail"),
    prop("Pacific Avenue", 300, "green", 200, (26, 130, 390, 900, 1100, 1275)),
    prop("North Carolina Avenue", 300, "green", 200, (26, 130, 390, 900, 1100, 1275)),
    Space("Community Chest", "chest"),
    prop("Pennsylvania Avenue", 320, "green", 200, (28, 150, 450, 1000, 1200, 1400)),
    Space("Short Line", "station", price=200, rent=25),
    Space("Chance", "chance"),
    prop("Park Place", 350, "dark blue", 200, (35, 175, 500, 1100, 1300, 1500)),
    Space("Luxury Tax\nPay $100", "tax", amount=100),
    prop("Boardwalk", 400, "dark blue", 200, (50, 200, 600, 1400, 1700, 2000)),
)


CHANCE_CARDS = (
    ("Advance to GO and collect $200.", "move", 0),
    ("Bank pays you a dividend of $50.", "money", 50),
    ("Pay a speeding fine of $15.", "money", -15),
    ("Go directly to Jail.", "jail", 0),
    ("Go back three spaces.", "back", 3),
    ("Your building loan matures. Collect $150.", "money", 150),
    ("Get Out of Jail Free. Keep this card until needed.", "jail_card", 0),
)

CHEST_CARDS = (
    ("Bank error in your favor. Collect $200.", "money", 200),
    ("Doctor's fee. Pay $50.", "money", -50),
    ("From sale of stock you get $50.", "money", 50),
    ("Go directly to Jail.", "jail", 0),
    ("Holiday fund matures. Collect $100.", "money", 100),
    ("School fees. Pay $50.", "money", -50),
    ("Get Out of Jail Free. Keep this card until needed.", "jail_card", 0),
)


class LocalMonopoly:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Monopoly — Local Multiplayer")
        self.root.minsize(1080, 760)
        self.root.configure(bg="#e8efe9")
        self.players: list[dict] = []
        self.owners: dict[int, int] = {}
        self.property_state: dict[int, dict[str, int | bool]] = self.new_property_state()
        self.current = 0
        self.phase = "setup"
        self.last_roll = 0
        self.last_dice = (1, 1)
        self.dice_animating = False
        self.doubles_count = 0
        self.extra_roll_pending = False
        self.pending_property: int | None = None
        self.space_centers: dict[int, tuple[float, float]] = {}
        self.log_lines: list[str] = []
        self.auction_window: tk.Toplevel | None = None
        self.manage_window: tk.Toplevel | None = None
        self.trade_window: tk.Toplevel | None = None
        self.setup_frame: ttk.Frame | None = None
        self.game_frame: ttk.Frame | None = None
        self.player_entries: list[ttk.Entry] = []
        self.player_icon_vars: list[tk.StringVar] = []
        self.player_colors: list[str] = []
        self.token_preview_canvases: list[tk.Canvas] = []
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_setup()

    @staticmethod
    def new_property_state() -> dict[int, dict[str, int | bool]]:
        return {
            position: {"mortgaged": False, "buildings": 0}
            for position, space in enumerate(SPACES)
            if space.kind in {"property", "station", "utility"}
        }

    def save_game(self) -> bool:
        if self.phase == "setup" or not self.players:
            return False
        if self.phase == "game_over":
            self.delete_autosave()
            return False
        saved_phase = "decision" if self.phase == "auction" else self.phase
        payload = {
            "version": SAVE_VERSION,
            "saved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "players": self.players,
            "owners": {str(position): owner for position, owner in self.owners.items()},
            "property_state": {str(position): state for position, state in self.property_state.items()},
            "current": self.current,
            "phase": saved_phase,
            "last_roll": self.last_roll,
            "last_dice": list(self.last_dice),
            "doubles_count": self.doubles_count,
            "extra_roll_pending": self.extra_roll_pending,
            "pending_property": self.pending_property,
            "debt_return_phase": getattr(self, "debt_return_phase", "end"),
            "log_lines": self.log_lines,
        }
        temporary = SAVE_FILE.with_suffix(".json.tmp")
        try:
            temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temporary.replace(SAVE_FILE)
            if hasattr(self, "autosave_label"):
                self.autosave_label.configure(text=f"Autosaved {datetime.now().strftime('%H:%M:%S')}")
            return True
        except OSError:
            if hasattr(self, "autosave_label"):
                self.autosave_label.configure(text="Autosave failed")
            return False

    def read_autosave(self) -> dict | None:
        try:
            raw = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            if raw.get("version") != SAVE_VERSION:
                return None
            players = raw["players"]
            if not isinstance(players, list) or not 2 <= len(players) <= 4:
                return None
            normalized_players = []
            for index, saved_player in enumerate(players):
                icon = saved_player.get("icon", TOKEN_ICONS[index])
                normalized_players.append(
                    {
                        "name": str(saved_player["name"]),
                        "color": str(saved_player.get("color", PLAYER_COLORS[index])),
                        "icon": icon if icon in TOKEN_ICONS else TOKEN_ICONS[index],
                        "money": int(saved_player.get("money", STARTING_MONEY)),
                        "position": int(saved_player.get("position", 0)) % 40,
                        "jailed": bool(saved_player.get("jailed", False)),
                        "jail_turns": min(2, max(0, int(saved_player.get("jail_turns", 0)))),
                        "jail_cards": max(0, int(saved_player.get("jail_cards", 0))),
                        "active": bool(saved_player.get("active", True)),
                    }
                )

            state = self.new_property_state()
            for raw_position, saved_state in raw.get("property_state", {}).items():
                position = int(raw_position)
                if position in state:
                    state[position] = {
                        "mortgaged": bool(saved_state.get("mortgaged", False)),
                        "buildings": min(5, max(0, int(saved_state.get("buildings", 0)))),
                    }
            owners = {}
            for raw_position, raw_owner in raw.get("owners", {}).items():
                position, owner = int(raw_position), int(raw_owner)
                if position in state and 0 <= owner < len(normalized_players):
                    owners[position] = owner

            phase = raw.get("phase", "roll")
            allowed_phases = {"roll", "extra_roll", "decision", "end", "debt"}
            if phase not in allowed_phases:
                phase = "roll"
            current = min(len(normalized_players) - 1, max(0, int(raw.get("current", 0))))
            pending = raw.get("pending_property")
            pending = int(pending) if pending is not None else None
            if phase == "decision" and (pending not in state or pending in owners):
                phase, pending = "end", None
            return {
                "saved_at": str(raw.get("saved_at", "")),
                "players": normalized_players,
                "owners": owners,
                "property_state": state,
                "current": current,
                "phase": phase,
                "last_roll": int(raw.get("last_roll", 0)),
                "last_dice": tuple(
                    min(6, max(1, int(value))) for value in raw.get("last_dice", [1, 1])[:2]
                ),
                "doubles_count": min(2, max(0, int(raw.get("doubles_count", 0)))),
                "extra_roll_pending": bool(raw.get("extra_roll_pending", False)),
                "pending_property": pending,
                "debt_return_phase": raw.get("debt_return_phase", "end"),
                "log_lines": [str(line) for line in raw.get("log_lines", [])][-80:],
            }
        except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
            return None

    def resume_saved_game(self) -> None:
        saved = self.read_autosave()
        if saved is None:
            messagebox.showerror("Save unavailable", "The autosave is missing or could not be read.")
            self.show_setup()
            return
        self.players = saved["players"]
        self.owners = saved["owners"]
        self.property_state = saved["property_state"]
        self.current = saved["current"]
        self.phase = saved["phase"]
        self.last_roll = saved["last_roll"]
        self.last_dice = saved["last_dice"] if len(saved["last_dice"]) == 2 else (1, 1)
        self.dice_animating = False
        self.doubles_count = saved["doubles_count"]
        self.extra_roll_pending = saved["extra_roll_pending"]
        self.pending_property = saved["pending_property"]
        self.debt_return_phase = saved["debt_return_phase"]
        self.log_lines = saved["log_lines"]
        self.clear_root()
        self.root.geometry("1180x780")
        self.build_game_ui()
        self.log("Autosaved game resumed.")
        self.refresh()

    @staticmethod
    def delete_autosave() -> None:
        for path in (SAVE_FILE, SAVE_FILE.with_suffix(".json.tmp")):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                pass

    def on_close(self) -> None:
        self.save_game()
        self.root.destroy()

    def clear_root(self) -> None:
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_setup(self) -> None:
        self.clear_root()
        self.player_entries = []
        self.player_icon_vars = []
        self.player_colors = []
        self.token_preview_canvases = []
        self.root.geometry("760x620")
        self.phase = "setup"
        outer = ttk.Frame(self.root, padding=36)
        outer.pack(expand=True)
        self.setup_frame = outer

        ttk.Label(outer, text="MONOPOLY", font=("Helvetica", 34, "bold")).pack(pady=(0, 6))
        ttk.Label(
            outer,
            text="Local hot-seat edition — share one keyboard and screen",
            font=("Helvetica", 13),
        ).pack(pady=(0, 28))

        count_row = ttk.Frame(outer)
        count_row.pack(fill="x", pady=8)
        ttk.Label(count_row, text="Number of players", font=("Helvetica", 12, "bold")).pack(side="left")
        self.player_count = tk.IntVar(value=2)
        count = ttk.Spinbox(
            count_row,
            from_=2,
            to=4,
            width=4,
            textvariable=self.player_count,
            command=self.rebuild_player_entries,
            state="readonly",
        )
        count.pack(side="right")
        count.bind("<<Increment>>", lambda _event: self.root.after_idle(self.rebuild_player_entries))
        count.bind("<<Decrement>>", lambda _event: self.root.after_idle(self.rebuild_player_entries))

        self.names_frame = ttk.LabelFrame(outer, text="Players", padding=18)
        self.names_frame.pack(fill="x", pady=16)
        self.rebuild_player_entries()

        ttk.Button(outer, text="Start local game", command=self.start_game).pack(fill="x", ipady=8, pady=(14, 0))
        saved = self.read_autosave()
        if saved is not None:
            names = ", ".join(player["name"] for player in saved["players"] if player["active"])
            ttk.Button(outer, text="Resume saved game", command=self.resume_saved_game).pack(
                fill="x", ipady=8, pady=(8, 0)
            )
            ttk.Label(
                outer,
                text=f"Autosave: {names}",
                justify="center",
                foreground="#52605a",
            ).pack(pady=(4, 0))
        ttk.Label(
            outer,
            text="On each turn, pass control to the named player.\nPress Space to roll and Enter to end a completed turn.",
            justify="center",
            foreground="#52605a",
        ).pack(pady=18)

    def rebuild_player_entries(self) -> None:
        if not hasattr(self, "names_frame"):
            return
        previous_names = []
        for entry in self.player_entries:
            try:
                previous_names.append(entry.get())
            except tk.TclError:
                break
        previous_icons = [variable.get() for variable in self.player_icon_vars]
        previous_colors = list(self.player_colors)
        for child in self.names_frame.winfo_children():
            child.destroy()
        self.player_entries = []
        self.player_icon_vars = []
        self.player_colors = []
        self.token_preview_canvases = []
        try:
            count = min(4, max(2, int(self.player_count.get())))
        except (ValueError, tk.TclError):
            count = 2
        for index in range(count):
            row = ttk.Frame(self.names_frame)
            row.pack(fill="x", pady=6)
            color = previous_colors[index] if index < len(previous_colors) else PLAYER_COLORS[index]
            icon = previous_icons[index] if index < len(previous_icons) else TOKEN_ICONS[index]
            preview = tk.Canvas(row, width=46, height=34, bg="#f7f8f5", highlightthickness=0)
            preview.pack(side="left", padx=(0, 8))
            ttk.Label(row, text=f"Player {index + 1}", width=8).pack(side="left")
            entry = ttk.Entry(row)
            entry.insert(0, previous_names[index] if index < len(previous_names) else f"Player {index + 1}")
            entry.pack(side="left", fill="x", expand=True)
            icon_var = tk.StringVar(value=icon)
            icon_box = ttk.Combobox(row, textvariable=icon_var, values=TOKEN_ICONS, state="readonly", width=13)
            icon_box.pack(side="left", padx=8)
            tk.Button(
                row,
                text="Color",
                command=lambda player_index=index: self.choose_player_color(player_index),
                bg=color,
                activebackground=color,
                fg=self.contrast_text_color(color),
                width=7,
                relief="raised",
            ).pack(side="left")
            self.player_entries.append(entry)
            self.player_icon_vars.append(icon_var)
            self.player_colors.append(color)
            self.token_preview_canvases.append(preview)
            icon_var.trace_add("write", lambda *_args, player_index=index: self.refresh_token_preview(player_index))
            self.refresh_token_preview(index)

    @staticmethod
    def contrast_text_color(color: str) -> str:
        try:
            red, green, blue = (int(color[offset : offset + 2], 16) for offset in (1, 3, 5))
        except (ValueError, TypeError):
            return "white"
        return "black" if red * 299 + green * 587 + blue * 114 > 150000 else "white"

    def choose_player_color(self, index: int) -> None:
        _rgb, chosen = colorchooser.askcolor(
            color=self.player_colors[index],
            title=f"Choose {self.player_entries[index].get() or f'Player {index + 1}'}'s color",
            parent=self.root,
        )
        if chosen:
            self.player_colors[index] = chosen
            self.rebuild_player_entries()

    def refresh_token_preview(self, index: int) -> None:
        if index >= len(self.token_preview_canvases):
            return
        preview = self.token_preview_canvases[index]
        preview.delete("all")
        self.draw_token_icon(
            preview,
            23,
            17,
            28,
            self.player_colors[index],
            self.player_icon_vars[index].get(),
        )

    def start_game(self) -> None:
        names = [entry.get().strip() for entry in self.player_entries]
        if any(not name for name in names):
            messagebox.showerror("Missing name", "Every player needs a name.")
            return
        if len({name.casefold() for name in names}) != len(names):
            messagebox.showerror("Duplicate names", "Please give each player a different name.")
            return
        icons = [variable.get() for variable in self.player_icon_vars]
        if len(set(icons)) != len(icons):
            messagebox.showerror("Duplicate pieces", "Each player must choose a different Monopoly piece.")
            return

        self.players = [
            {
                "name": name,
                "color": self.player_colors[index],
                "icon": icons[index],
                "money": STARTING_MONEY,
                "position": 0,
                "jailed": False,
                "jail_turns": 0,
                "jail_cards": 0,
                "active": True,
            }
            for index, name in enumerate(names)
        ]
        self.owners = {}
        self.property_state = self.new_property_state()
        self.current = 0
        self.last_roll = 0
        self.last_dice = (1, 1)
        self.dice_animating = False
        self.doubles_count = 0
        self.extra_roll_pending = False
        self.phase = "roll"
        self.pending_property = None
        self.log_lines = []
        self.clear_root()
        self.root.geometry("1180x780")
        self.build_game_ui()
        self.log(f"{names[0]} starts the game.")
        self.refresh()

    def build_game_ui(self) -> None:
        self.game_frame = ttk.Frame(self.root, padding=12)
        self.game_frame.pack(fill="both", expand=True)
        self.game_frame.columnconfigure(0, weight=0)
        self.game_frame.columnconfigure(1, weight=1)
        self.game_frame.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            self.game_frame,
            width=BOARD_SIZE,
            height=BOARD_SIZE,
            bg="#cfe5d5",
            highlightthickness=1,
            highlightbackground="#27352d",
        )
        self.canvas.grid(row=0, column=0, sticky="n")

        side = ttk.Frame(self.game_frame, padding=(18, 0, 0, 0))
        side.grid(row=0, column=1, sticky="nsew")
        side.columnconfigure(0, weight=1)
        side.rowconfigure(3, weight=1)

        self.turn_label = ttk.Label(side, font=("Helvetica", 20, "bold"), wraplength=390)
        self.turn_label.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        dice_frame = ttk.Frame(side)
        dice_frame.grid(row=1, column=0, pady=(0, 12))
        self.die_one_canvas = tk.Canvas(dice_frame, width=72, height=72, bg="#e8efe9", highlightthickness=0)
        self.die_one_canvas.pack(side="left")
        ttk.Label(dice_frame, text="+", font=("Helvetica", 20, "bold")).pack(side="left", padx=8)
        self.die_two_canvas = tk.Canvas(dice_frame, width=72, height=72, bg="#e8efe9", highlightthickness=0)
        self.die_two_canvas.pack(side="left")
        self.dice_label = ttk.Label(dice_frame, text="Roll the dice", font=("Helvetica", 13, "bold"), width=12, anchor="center")
        self.dice_label.pack(side="left", padx=(12, 0))
        self.draw_die(self.die_one_canvas, self.last_dice[0])
        self.draw_die(self.die_two_canvas, self.last_dice[1])

        controls = ttk.Frame(side)
        controls.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        for column in range(2):
            controls.columnconfigure(column, weight=1)
        self.roll_button = ttk.Button(controls, text="Roll dice", command=self.roll_dice)
        self.roll_button.grid(row=0, column=0, columnspan=2, sticky="ew", ipady=7)
        self.pay_jail_button = ttk.Button(controls, text="Pay $50 to leave jail", command=self.pay_to_leave_jail)
        self.pay_jail_button.grid(row=1, column=0, sticky="ew", pady=6, padx=(0, 3))
        self.use_jail_card_button = ttk.Button(controls, text="Use jail-free card", command=self.use_jail_card)
        self.use_jail_card_button.grid(row=1, column=1, sticky="ew", pady=6, padx=(3, 0))
        self.buy_button = ttk.Button(controls, text="Buy property", command=self.buy_property)
        self.buy_button.grid(row=2, column=0, sticky="ew", pady=(0, 6), padx=(0, 3))
        self.decline_button = ttk.Button(controls, text="Decline", command=self.decline_property)
        self.decline_button.grid(row=2, column=1, sticky="ew", pady=(0, 6), padx=(3, 0))
        self.manage_button = ttk.Button(controls, text="Manage properties", command=self.open_property_manager)
        self.manage_button.grid(row=3, column=0, sticky="ew", pady=(0, 6), padx=(0, 3))
        self.trade_button = ttk.Button(controls, text="Propose trade", command=self.open_trade_dialog)
        self.trade_button.grid(row=3, column=1, sticky="ew", pady=(0, 6), padx=(3, 0))
        self.bankruptcy_button = ttk.Button(controls, text="Declare bankruptcy", command=self.declare_bankruptcy)
        self.bankruptcy_button.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        self.end_button = ttk.Button(controls, text="End turn", command=self.end_turn)
        self.end_button.grid(row=5, column=0, columnspan=2, sticky="ew", ipady=7)

        self.status_frame = ttk.LabelFrame(side, text="Players", padding=8)
        self.status_frame.grid(row=3, column=0, sticky="nsew")
        self.status_frame.columnconfigure(0, weight=1)

        log_frame = ttk.LabelFrame(side, text="Game log", padding=8)
        log_frame.grid(row=4, column=0, sticky="ew", pady=(12, 0))
        self.log_text = tk.Text(
            log_frame,
            height=8,
            wrap="word",
            state="disabled",
            bg="#f7f8f5",
            relief="flat",
            font=("Helvetica", 10),
        )
        self.log_text.pack(fill="both", expand=True)

        bottom = ttk.Frame(side)
        bottom.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(bottom, text="New game", command=self.confirm_new_game).pack(side="left")
        ttk.Button(bottom, text="Rules", command=self.show_rules).pack(side="right")
        self.autosave_label = ttk.Label(bottom, text="Autosave on", foreground="#52605a")
        self.autosave_label.pack(side="right", padx=12)

        self.root.bind("<space>", self.keyboard_roll)
        self.root.bind("<Return>", self.keyboard_end)

    def keyboard_roll(self, _event: tk.Event) -> None:
        if self.phase in {"roll", "extra_roll"}:
            self.roll_dice()

    def keyboard_end(self, _event: tk.Event) -> None:
        if self.phase == "end":
            self.end_turn()

    def confirm_new_game(self) -> None:
        if messagebox.askyesno("New game", "Leave this game and return to player setup?"):
            self.root.unbind("<space>")
            self.root.unbind("<Return>")
            self.delete_autosave()
            self.show_setup()

    def show_rules(self) -> None:
        messagebox.showinfo(
            "Local rules",
            "Each player starts with $1,500. Passing GO pays $200. When a property is declined, "
            "every active player—including the player who declined—may bid in the auction.\n\n"
            "Own a complete color group to build. Houses and hotels must be built and sold evenly. "
            "Buildings sell for half price. A property may be mortgaged for half its purchase price "
            "only when its color group has no buildings; lifting a mortgage costs 110%.\n\n"
            "Railroads pay $25/$50/$100/$200. Utilities pay 4× the dice roll when one is owned and "
            "10× when both are owned. Mortgaged properties collect no rent.\n\n"
            "Trades may combine cash and any number of properties from either player. Improved color "
            "groups must have their buildings sold before a property can be traded.\n\n"
            "Rolling doubles grants another roll. Three consecutive doubles in one turn sends the player "
            "directly to Jail. In Jail, pay $50, use a Get Out of Jail Free card, or try to roll doubles. "
            "After three failed attempts the player leaves Jail automatically and moves by the third roll.\n\n"
            "A player who drops below $0 is bankrupt. The last player remaining wins.",
        )

    def rect_for_space(self, position: int) -> tuple[int, int, int, int]:
        if position == 0:
            return (630, 630, 720, 720)
        if 1 <= position <= 9:
            x1 = 630 - position * CELL
            return (x1, 630, x1 + CELL, 720)
        if position == 10:
            return (0, 630, 90, 720)
        if 11 <= position <= 19:
            y1 = 630 - (position - 10) * CELL
            return (0, y1, 90, y1 + CELL)
        if position == 20:
            return (0, 0, 90, 90)
        if 21 <= position <= 29:
            x1 = 90 + (position - 21) * CELL
            return (x1, 0, x1 + CELL, 90)
        if position == 30:
            return (630, 0, 720, 90)
        y1 = 90 + (position - 31) * CELL
        return (630, y1, 720, y1 + CELL)

    @staticmethod
    def draw_token_icon(
        canvas: tk.Canvas,
        center_x: float,
        center_y: float,
        size: float,
        color: str,
        icon: str,
    ) -> None:
        """Draw a small, colored playing-piece silhouette using Canvas primitives."""
        scale = size / 24
        x, y, s = center_x, center_y, scale
        outline = "#18201c"
        highlight = "#ffffff"

        if icon == "Top Hat":
            canvas.create_rectangle(x - 7 * s, y - 8 * s, x + 7 * s, y + 5 * s, fill=color, outline=outline, width=2)
            canvas.create_rectangle(x - 11 * s, y + 4 * s, x + 11 * s, y + 8 * s, fill=color, outline=outline, width=2)
            canvas.create_line(x - 5 * s, y - 6 * s, x + 5 * s, y - 6 * s, fill=highlight, width=max(1, int(s)))
        elif icon == "Race Car":
            canvas.create_polygon(
                x - 11 * s,
                y + 5 * s,
                x - 9 * s,
                y - 2 * s,
                x - 4 * s,
                y - 3 * s,
                x,
                y - 8 * s,
                x + 6 * s,
                y - 8 * s,
                x + 9 * s,
                y - 2 * s,
                x + 11 * s,
                y + 5 * s,
                fill=color,
                outline=outline,
                width=2,
            )
            canvas.create_line(x + 1 * s, y - 6 * s, x + 5 * s, y - 6 * s, fill=highlight, width=max(1, int(s)))
            canvas.create_oval(x - 8 * s, y + 3 * s, x - 3 * s, y + 9 * s, fill=outline, outline=highlight)
            canvas.create_oval(x + 4 * s, y + 3 * s, x + 9 * s, y + 9 * s, fill=outline, outline=highlight)
        elif icon == "Scottie Dog":
            canvas.create_line(x - 7 * s, y + 5 * s, x - 8 * s, y + 10 * s, fill=outline, width=max(2, int(3 * s)))
            canvas.create_line(x + 2 * s, y + 5 * s, x + 2 * s, y + 10 * s, fill=outline, width=max(2, int(3 * s)))
            canvas.create_line(x - 8 * s, y - 2 * s, x - 12 * s, y - 7 * s, fill=outline, width=max(1, int(2 * s)))
            canvas.create_oval(x - 9 * s, y - 3 * s, x + 4 * s, y + 7 * s, fill=color, outline=outline, width=2)
            canvas.create_oval(x + 1 * s, y - 9 * s, x + 10 * s, y + 1 * s, fill=color, outline=outline, width=2)
            canvas.create_polygon(
                x + 2 * s,
                y - 7 * s,
                x + 1 * s,
                y - 13 * s,
                x + 6 * s,
                y - 9 * s,
                fill=color,
                outline=outline,
            )
            canvas.create_oval(x + 7 * s, y - 6 * s, x + 8 * s, y - 5 * s, fill=highlight, outline=highlight)
        else:  # Battleship
            canvas.create_polygon(
                x - 12 * s,
                y + 2 * s,
                x + 12 * s,
                y + 2 * s,
                x + 7 * s,
                y + 8 * s,
                x - 8 * s,
                y + 8 * s,
                fill=color,
                outline=outline,
                width=2,
            )
            canvas.create_rectangle(x - 4 * s, y - 4 * s, x + 5 * s, y + 2 * s, fill=color, outline=outline, width=2)
            canvas.create_line(x, y - 4 * s, x, y - 11 * s, fill=outline, width=max(1, int(2 * s)))
            canvas.create_line(x, y - 9 * s, x + 7 * s, y - 6 * s, fill=outline, width=max(1, int(s)))
            canvas.create_oval(x - 2 * s, y - 2 * s, x, y, fill=highlight, outline=highlight)
            canvas.create_oval(x + 2 * s, y - 2 * s, x + 4 * s, y, fill=highlight, outline=highlight)

    def draw_board(self) -> None:
        self.canvas.delete("all")
        self.canvas.create_rectangle(0, 0, BOARD_SIZE, BOARD_SIZE, fill="#cfe5d5", outline="")
        self.canvas.create_text(
            360,
            315,
            text="MONOPOLY",
            fill="#d62828",
            font=("Helvetica", 42, "bold"),
            angle=25,
        )
        self.canvas.create_text(
            360,
            385,
            text="LOCAL MULTIPLAYER",
            fill="#385447",
            font=("Helvetica", 14, "bold"),
            angle=25,
        )

        for position, space in enumerate(SPACES):
            x1, y1, x2, y2 = self.rect_for_space(position)
            fill = "#f8f4e7"
            if space.kind in {"chance", "chest"}:
                fill = "#f4e1bc"
            elif space.kind in {"go", "jail", "parking", "go_to_jail"}:
                fill = "#e9d8a6"
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline="#27352d", width=1)

            if space.group:
                strip = GROUP_COLORS[space.group]
                if 1 <= position <= 9:
                    self.canvas.create_rectangle(x1, y1, x2, y1 + 13, fill=strip, outline="#27352d")
                elif 11 <= position <= 19:
                    self.canvas.create_rectangle(x2 - 13, y1, x2, y2, fill=strip, outline="#27352d")
                elif 21 <= position <= 29:
                    self.canvas.create_rectangle(x1, y2 - 13, x2, y2, fill=strip, outline="#27352d")
                elif 31 <= position <= 39:
                    self.canvas.create_rectangle(x1, y1, x1 + 13, y2, fill=strip, outline="#27352d")

            owner = self.owners.get(position)
            if owner is not None and self.players[owner]["active"]:
                self.canvas.create_oval(
                    x1 + 4,
                    y1 + 4,
                    x1 + 16,
                    y1 + 16,
                    fill=self.players[owner]["color"],
                    outline="white",
                    width=1,
                )

            if position in self.property_state:
                state = self.property_state[position]
                if state["mortgaged"]:
                    self.canvas.create_text(
                        x2 - 8,
                        y2 - 8,
                        text="M",
                        fill="#7a1f1f",
                        font=("Helvetica", 9, "bold"),
                    )
                buildings = int(state["buildings"])
                if buildings:
                    marker = "HOTEL" if buildings == 5 else f"{buildings}H"
                    self.canvas.create_text(
                        x1 + 4,
                        y2 - 4,
                        text=marker,
                        anchor="sw",
                        fill="#1f5d38" if buildings < 5 else "#b22222",
                        font=("Helvetica", 7, "bold"),
                    )

            font_size = 7 if position not in {0, 10, 20, 30} else 8
            name = space.name
            if space.price:
                name = f"{name}\n${space.price}"
            self.canvas.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2 + (5 if space.group else 0),
                text=name,
                width=max(48, x2 - x1 - 8),
                justify="center",
                font=("Helvetica", font_size, "bold" if position in {0, 10, 20, 30} else "normal"),
                fill="#202722",
            )
            self.space_centers[position] = ((x1 + x2) / 2, (y1 + y2) / 2)

        offsets = ((-13, -13), (13, -13), (-13, 13), (13, 13))
        for index, player in enumerate(self.players):
            if not player["active"]:
                continue
            x, y = self.space_centers[player["position"]]
            dx, dy = offsets[index]
            self.draw_token_icon(self.canvas, x + dx, y + dy, 21, player["color"], player["icon"])

    def refresh_status(self) -> None:
        for child in self.status_frame.winfo_children():
            child.destroy()
        for index, player in enumerate(self.players):
            active_turn = index == self.current and player["active"] and self.phase != "game_over"
            card = tk.Frame(
                self.status_frame,
                bg="#e2efe5" if active_turn else "#f7f8f5",
                highlightbackground=player["color"],
                highlightthickness=3 if active_turn else 1,
                padx=8,
                pady=6,
            )
            card.pack(fill="x", pady=4)
            state = "BANKRUPT" if not player["active"] else (
                f" • IN JAIL ({player['jail_turns']}/3 attempts)" if player["jailed"] else ""
            )
            heading = tk.Frame(card, bg=card["bg"])
            heading.pack(fill="x")
            token_preview = tk.Canvas(heading, width=34, height=26, bg=card["bg"], highlightthickness=0)
            token_preview.pack(side="left", padx=(0, 5))
            self.draw_token_icon(token_preview, 17, 13, 22, player["color"], player["icon"])
            tk.Label(
                heading,
                text=f"{index + 1}. {player['name']}{state}",
                bg=card["bg"],
                fg="#222222" if player["active"] else "#888888",
                font=("Helvetica", 11, "bold"),
                anchor="w",
            ).pack(side="left", fill="x", expand=True)
            held_positions = [pos for pos, owner in self.owners.items() if owner == index]
            holdings = []
            for position in held_positions:
                state = self.property_state[position]
                suffix = " (M)" if state["mortgaged"] else ""
                buildings = int(state["buildings"])
                if buildings:
                    suffix = " (hotel)" if buildings == 5 else f" ({buildings}H)"
                holdings.append(SPACES[position].name + suffix)
            card_text = f"  •  {player['jail_cards']} jail-free card(s)" if player["jail_cards"] else ""
            details = f"${player['money']:,}  •  {len(holdings)} properties{card_text}"
            if holdings:
                details += "\n" + ", ".join(holdings)
            tk.Label(
                card,
                text=details,
                bg=card["bg"],
                fg="#555555",
                justify="left",
                anchor="w",
                wraplength=360,
                font=("Helvetica", 9),
            ).pack(fill="x")

    def refresh(self) -> None:
        if self.phase == "setup":
            return
        self.draw_board()
        self.refresh_status()
        if self.phase == "game_over":
            self.roll_button.state(["disabled"])
            self.pay_jail_button.state(["disabled"])
            self.use_jail_card_button.state(["disabled"])
            self.buy_button.state(["disabled"])
            self.decline_button.state(["disabled"])
            self.manage_button.state(["disabled"])
            self.trade_button.state(["disabled"])
            self.bankruptcy_button.state(["disabled"])
            self.end_button.state(["disabled"])
            self.save_game()
            return

        player = self.players[self.current]
        turn_text = f"{player['name']}'s turn"
        if self.phase == "extra_roll":
            turn_text += " — doubles!"
        self.turn_label.configure(text=turn_text, foreground=player["color"])
        can_roll = self.phase in {"roll", "extra_roll"} and not self.dice_animating
        if player["jailed"] and self.phase == "roll":
            self.roll_button.configure(text="Try to roll doubles")
        elif self.phase == "extra_roll":
            self.roll_button.configure(text="Roll again")
        else:
            self.roll_button.configure(text="Roll dice")
        self.roll_button.state(["!disabled"] if can_roll else ["disabled"])
        jail_choice = player["jailed"] and self.phase == "roll"
        self.pay_jail_button.state(["!disabled"] if jail_choice and player["money"] >= 50 else ["disabled"])
        self.use_jail_card_button.state(["!disabled"] if jail_choice and player["jail_cards"] > 0 else ["disabled"])
        is_decision = self.phase == "decision"
        can_buy = is_decision and self.pending_property is not None and player["money"] >= SPACES[self.pending_property].price
        self.buy_button.state(["!disabled"] if can_buy else ["disabled"])
        self.decline_button.state(["!disabled"] if is_decision else ["disabled"])
        can_manage = self.phase in {"roll", "extra_roll", "decision", "end", "debt"}
        has_property = any(owner == self.current for owner in self.owners.values())
        has_partner = sum(1 for item in self.players if item["active"]) > 1
        self.manage_button.state(["!disabled"] if can_manage and has_property else ["disabled"])
        self.trade_button.state(["!disabled"] if can_manage and has_partner else ["disabled"])
        self.bankruptcy_button.state(["!disabled"] if self.phase == "debt" else ["disabled"])
        self.end_button.state(["!disabled"] if self.phase == "end" else ["disabled"])
        self.save_game()

    def log(self, text: str) -> None:
        self.log_lines.append(text)
        self.log_lines = self.log_lines[-80:]
        if not hasattr(self, "log_text"):
            return
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", "\n".join(self.log_lines))
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    @staticmethod
    def draw_die(canvas: tk.Canvas, value: int, rolling: bool = False) -> None:
        canvas.delete("all")
        canvas.create_rectangle(8, 9, 68, 69, fill="#9aa39e", outline="", width=0)
        face = "#fff8e8" if not rolling else "#f4ead4"
        canvas.create_rectangle(4, 4, 64, 64, fill=face, outline="#202722", width=2)
        positions = {
            "tl": (19, 19),
            "tc": (34, 19),
            "tr": (49, 19),
            "ml": (19, 34),
            "mc": (34, 34),
            "mr": (49, 34),
            "bl": (19, 49),
            "bc": (34, 49),
            "br": (49, 49),
        }
        pips = {
            1: ("mc",),
            2: ("tl", "br"),
            3: ("tl", "mc", "br"),
            4: ("tl", "tr", "bl", "br"),
            5: ("tl", "tr", "mc", "bl", "br"),
            6: ("tl", "ml", "bl", "tr", "mr", "br"),
        }
        pip_color = "#202722" if not rolling else "#45514b"
        for key in pips[value]:
            x, y = positions[key]
            canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill=pip_color, outline=pip_color)

    def roll_dice(self) -> None:
        if self.phase not in {"roll", "extra_roll"} or self.dice_animating:
            return
        die_one, die_two = roll_dice_pair()
        self.dice_animating = True
        self.roll_button.state(["disabled"])
        self.pay_jail_button.state(["disabled"])
        self.use_jail_card_button.state(["disabled"])
        self.manage_button.state(["disabled"])
        self.trade_button.state(["disabled"])
        self.dice_label.configure(text="Rolling…")
        self.animate_dice(die_one, die_two, 0)

    def animate_dice(self, final_one: int, final_two: int, frame: int) -> None:
        if frame < 10:
            preview_one = ((frame * 3 + 1) % 6) + 1
            preview_two = ((frame * 5 + 3) % 6) + 1
            self.draw_die(self.die_one_canvas, preview_one, rolling=True)
            self.draw_die(self.die_two_canvas, preview_two, rolling=True)
            self.root.after(65, lambda: self.animate_dice(final_one, final_two, frame + 1))
            return
        self.draw_die(self.die_one_canvas, final_one)
        self.draw_die(self.die_two_canvas, final_two)
        self.dice_animating = False
        self.finish_dice_roll(final_one, final_two)

    def finish_dice_roll(self, die_one: int, die_two: int) -> None:
        player = self.players[self.current]
        self.last_dice = (die_one, die_two)
        self.last_roll = die_one + die_two
        self.dice_label.configure(text=f"Total: {self.last_roll}")
        self.log(f"{player['name']} rolled {die_one} + {die_two} = {self.last_roll}.")

        if player["jailed"]:
            self.handle_jail_roll(die_one, die_two)
            self.refresh()
            return

        if die_one == die_two:
            self.doubles_count += 1
            if self.doubles_count == 3:
                self.log(f"Three consecutive doubles! {player['name']} goes directly to Jail without moving.")
                self.send_to_jail(self.current)
                self.phase = "end"
                self.refresh()
                return
            self.extra_roll_pending = True
            self.log(f"Doubles! {player['name']} will roll again after resolving this space.")
        else:
            self.extra_roll_pending = False
        self.move_player(self.current, self.last_roll)
        self.resolve_landing()
        self.refresh()

    def handle_jail_roll(self, die_one: int, die_two: int) -> None:
        player = self.players[self.current]
        self.extra_roll_pending = False
        if die_one == die_two:
            player["jailed"] = False
            player["jail_turns"] = 0
            self.log(f"{player['name']} rolled doubles and leaves Jail.")
            self.move_player(self.current, self.last_roll)
            self.resolve_landing()
            return

        player["jail_turns"] += 1
        if player["jail_turns"] >= 3:
            player["jailed"] = False
            player["jail_turns"] = 0
            self.log(f"This was {player['name']}'s third failed attempt; they leave Jail and move by the roll.")
            self.move_player(self.current, self.last_roll)
            self.resolve_landing()
        else:
            self.log(f"No doubles. {player['name']} remains in Jail.")
            self.phase = "end"

    def pay_to_leave_jail(self) -> None:
        player = self.players[self.current]
        if self.phase != "roll" or not player["jailed"] or player["money"] < 50:
            return
        self.change_money(self.current, -50)
        player["jailed"] = False
        player["jail_turns"] = 0
        self.log(f"{player['name']} pays $50 and leaves Jail. They may now roll normally.")
        self.refresh()

    def use_jail_card(self) -> None:
        player = self.players[self.current]
        if self.phase != "roll" or not player["jailed"] or player["jail_cards"] < 1:
            return
        player["jail_cards"] -= 1
        player["jailed"] = False
        player["jail_turns"] = 0
        self.log(f"{player['name']} uses a Get Out of Jail Free card and may roll normally.")
        self.refresh()

    def complete_action(self) -> None:
        self.phase = self.phase_after_action()

    def phase_after_action(self) -> str:
        player = self.players[self.current]
        return "extra_roll" if self.extra_roll_pending and not player["jailed"] else "end"

    def move_player(self, player_index: int, steps: int) -> None:
        player = self.players[player_index]
        old = player["position"]
        raw = old + steps
        if steps > 0 and raw >= 40:
            self.change_money(player_index, 200)
            self.log(f"{player['name']} passed GO and collected $200.")
        player["position"] = raw % 40

    def move_to(self, player_index: int, destination: int) -> None:
        player = self.players[player_index]
        if destination < player["position"]:
            self.change_money(player_index, 200)
            self.log(f"{player['name']} passed GO and collected $200.")
        player["position"] = destination

    def resolve_landing(self) -> None:
        player = self.players[self.current]
        if self.phase == "game_over":
            return
        if not player["active"]:
            self.phase = "end"
            return
        position = player["position"]
        space = SPACES[position]
        self.log(f"{player['name']} landed on {space.name.replace(chr(10), ' ')}.")

        if space.kind in {"property", "station", "utility"}:
            owner = self.owners.get(position)
            if owner is None:
                self.pending_property = position
                self.phase = "decision"
                self.log(f"It is unowned and costs ${space.price}.")
                return
            if owner == self.current:
                self.log(f"{player['name']} already owns it.")
            elif self.property_state[position]["mortgaged"]:
                self.log(f"{space.name} is mortgaged, so no rent is due.")
            else:
                rent = self.calculate_rent(position, owner)
                owner_name = self.players[owner]["name"]
                self.log(f"{player['name']} pays ${rent} rent to {owner_name}.")
                self.change_money(self.current, -rent)
                self.change_money(owner, rent)
                if player["money"] < 0:
                    self.enter_debt(self.phase_after_action())
                    return
            self.complete_action()
            return

        if space.kind == "tax":
            self.log(f"{player['name']} pays ${space.amount} tax.")
            self.change_money(self.current, -space.amount)
            if player["money"] < 0:
                self.enter_debt(self.phase_after_action())
                return
        elif space.kind == "go_to_jail":
            self.send_to_jail(self.current)
        elif space.kind == "chance":
            self.draw_card(CHANCE_CARDS, "Chance")
            return
        elif space.kind == "chest":
            self.draw_card(CHEST_CARDS, "Community Chest")
            return
        elif space.kind == "parking":
            self.log("Free Parking — take a breather.")
        self.complete_action()

    def calculate_rent(self, position: int, owner: int) -> int:
        space = SPACES[position]
        if space.kind == "station":
            station_count = sum(1 for pos, who in self.owners.items() if who == owner and SPACES[pos].kind == "station")
            return 25 * (2 ** (station_count - 1))
        if space.kind == "utility":
            utility_count = sum(1 for pos, who in self.owners.items() if who == owner and SPACES[pos].kind == "utility")
            return self.last_roll * (10 if utility_count == 2 else 4)
        buildings = int(self.property_state[position]["buildings"])
        if buildings:
            return space.rents[buildings]
        if self.owns_full_group(owner, space.group):
            return space.rents[0] * 2
        return space.rents[0]

    def group_positions(self, group: str) -> list[int]:
        return [position for position, space in enumerate(SPACES) if space.group == group]

    def owns_full_group(self, player_index: int, group: str) -> bool:
        positions = self.group_positions(group)
        return bool(positions) and all(self.owners.get(position) == player_index for position in positions)

    def group_has_buildings(self, group: str) -> bool:
        return any(int(self.property_state[position]["buildings"]) > 0 for position in self.group_positions(group))

    def buy_property(self) -> None:
        if self.phase != "decision" or self.pending_property is None:
            return
        position = self.pending_property
        player = self.players[self.current]
        space = SPACES[position]
        if player["money"] < space.price:
            return
        self.change_money(self.current, -space.price)
        self.owners[position] = self.current
        self.log(f"{player['name']} bought {space.name} for ${space.price}.")
        self.pending_property = None
        self.complete_action()
        self.refresh()

    def decline_property(self) -> None:
        if self.phase != "decision" or self.pending_property is None:
            return
        position = self.pending_property
        self.log(f"{self.players[self.current]['name']} declined {SPACES[position].name}; it goes to auction.")
        self.start_auction(position)

    def start_auction(self, position: int) -> None:
        self.phase = "auction"
        self.auction_position = position
        self.auction_bid = 0
        self.auction_high_bidder: int | None = None
        self.auction_eligible = {index for index, player in enumerate(self.players) if player["active"]}
        self.auction_cursor = self.current

        window = tk.Toplevel(self.root)
        self.auction_window = window
        window.title(f"Auction — {SPACES[position].name}")
        window.resizable(False, False)
        window.transient(self.root)
        window.grab_set()
        window.protocol("WM_DELETE_WINDOW", lambda: None)
        frame = ttk.Frame(window, padding=24)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="PROPERTY AUCTION", font=("Helvetica", 20, "bold")).pack()
        ttk.Label(frame, text=SPACES[position].name, font=("Helvetica", 16)).pack(pady=(6, 2))
        ttk.Label(frame, text="Any active player may bid, including the player who declined.").pack(pady=(0, 16))
        self.auction_status_label = ttk.Label(frame, justify="center", font=("Helvetica", 12))
        self.auction_status_label.pack(fill="x", pady=8)
        self.auction_turn_label = ttk.Label(frame, justify="center", font=("Helvetica", 14, "bold"))
        self.auction_turn_label.pack(fill="x", pady=8)
        bid_row = ttk.Frame(frame)
        bid_row.pack(fill="x", pady=10)
        ttk.Label(bid_row, text="Your bid: $").pack(side="left")
        self.auction_bid_var = tk.StringVar()
        bid_entry = ttk.Entry(bid_row, textvariable=self.auction_bid_var, width=12)
        bid_entry.pack(side="left", fill="x", expand=True)
        bid_entry.bind("<Return>", lambda _event: self.place_auction_bid())
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Place bid", command=self.place_auction_bid).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(buttons, text="Pass", command=self.pass_auction_bid).pack(side="left", fill="x", expand=True, padx=(4, 0))
        self.auction_bid_entry = bid_entry
        self.advance_auction()

    def advance_auction(self) -> None:
        if self.auction_high_bidder is not None:
            challengers = self.auction_eligible - {self.auction_high_bidder}
            if not challengers:
                self.finish_auction()
                return
        elif not self.auction_eligible:
            self.finish_auction()
            return

        bidder = None
        for offset in range(1, len(self.players) + 1):
            candidate = (self.auction_cursor + offset) % len(self.players)
            if candidate in self.auction_eligible and candidate != self.auction_high_bidder:
                bidder = candidate
                break
        if bidder is None:
            self.finish_auction()
            return
        self.auction_cursor = bidder
        high_name = "No bids yet"
        if self.auction_high_bidder is not None:
            high_name = f"High bid: ${self.auction_bid} by {self.players[self.auction_high_bidder]['name']}"
        self.auction_status_label.configure(text=high_name)
        player = self.players[bidder]
        self.auction_turn_label.configure(
            text=f"Pass the controls to {player['name']}\nAvailable cash: ${player['money']:,}",
            foreground=player["color"],
        )
        self.auction_bid_var.set(str(self.auction_bid + 1))
        self.auction_bid_entry.focus_set()
        self.auction_bid_entry.selection_range(0, "end")

    def place_auction_bid(self) -> None:
        bidder = self.auction_cursor
        try:
            amount = int(self.auction_bid_var.get())
        except ValueError:
            messagebox.showerror("Invalid bid", "Enter a whole-dollar bid.", parent=self.auction_window)
            return
        if amount <= self.auction_bid:
            messagebox.showerror("Bid too low", f"The bid must be at least ${self.auction_bid + 1}.", parent=self.auction_window)
            return
        if amount > self.players[bidder]["money"]:
            messagebox.showerror("Not enough cash", "You cannot bid more cash than you have.", parent=self.auction_window)
            return
        self.auction_bid = amount
        self.auction_high_bidder = bidder
        self.log(f"{self.players[bidder]['name']} bids ${amount} for {SPACES[self.auction_position].name}.")
        self.advance_auction()

    def pass_auction_bid(self) -> None:
        bidder = self.auction_cursor
        self.auction_eligible.discard(bidder)
        self.log(f"{self.players[bidder]['name']} passes in the auction.")
        self.advance_auction()

    def finish_auction(self) -> None:
        if self.auction_high_bidder is None:
            self.log(f"No one bid on {SPACES[self.auction_position].name}; it remains with the bank.")
        else:
            winner = self.auction_high_bidder
            self.change_money(winner, -self.auction_bid)
            self.owners[self.auction_position] = winner
            self.log(
                f"{self.players[winner]['name']} wins {SPACES[self.auction_position].name} "
                f"for ${self.auction_bid}."
            )
        if self.auction_window is not None and self.auction_window.winfo_exists():
            self.auction_window.grab_release()
            self.auction_window.destroy()
        self.auction_window = None
        self.pending_property = None
        self.complete_action()
        self.refresh()

    def open_property_manager(self) -> None:
        if self.phase not in {"roll", "extra_roll", "decision", "end", "debt"}:
            return
        owned = [position for position, owner in self.owners.items() if owner == self.current]
        if not owned:
            return
        window = tk.Toplevel(self.root)
        self.manage_window = window
        window.title(f"Manage {self.players[self.current]['name']}'s properties")
        window.geometry("880x470")
        window.transient(self.root)
        window.grab_set()
        window.protocol("WM_DELETE_WINDOW", self.close_property_manager)
        frame = ttk.Frame(window, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame,
            text=f"{self.players[self.current]['name']} — cash ${self.players[self.current]['money']:,}",
            font=("Helvetica", 16, "bold"),
        ).pack(anchor="w", pady=(0, 10))
        self.manage_cash_label = frame.winfo_children()[-1]

        tree = ttk.Treeview(
            frame,
            columns=("type", "status", "house_cost", "value"),
            show="tree headings",
            selectmode="browse",
        )
        tree.heading("#0", text="Property")
        tree.heading("type", text="Group / type")
        tree.heading("status", text="Buildings / mortgage")
        tree.heading("house_cost", text="House / hotel cost")
        tree.heading("value", text="Mortgage value")
        tree.column("#0", width=220)
        tree.column("type", width=110)
        tree.column("status", width=160)
        tree.column("house_cost", width=130, anchor="e")
        tree.column("value", width=110, anchor="e")
        tree.pack(fill="both", expand=True)
        self.manage_tree = tree

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(buttons, text="Mortgage", command=self.mortgage_selected).pack(side="left", padx=(0, 4))
        ttk.Button(buttons, text="Lift mortgage", command=self.unmortgage_selected).pack(side="left", padx=4)
        ttk.Button(buttons, text="Build house / hotel", command=self.build_selected).pack(side="left", padx=4)
        ttk.Button(buttons, text="Sell building", command=self.sell_building_selected).pack(side="left", padx=4)
        ttk.Button(buttons, text="Done", command=self.close_property_manager).pack(side="right", padx=(4, 0))
        self.refresh_property_manager()

    def close_property_manager(self) -> None:
        if self.manage_window is not None and self.manage_window.winfo_exists():
            self.manage_window.grab_release()
            self.manage_window.destroy()
        self.manage_window = None
        self.refresh()

    def refresh_property_manager(self) -> None:
        if self.manage_window is None or not self.manage_window.winfo_exists():
            return
        selected = self.manage_tree.selection()
        for item in self.manage_tree.get_children():
            self.manage_tree.delete(item)
        for position in sorted(pos for pos, owner in self.owners.items() if owner == self.current):
            space = SPACES[position]
            state = self.property_state[position]
            if state["mortgaged"]:
                status = "Mortgaged"
            elif space.kind == "property":
                buildings = int(state["buildings"])
                status = "Hotel" if buildings == 5 else (f"{buildings} house(s)" if buildings else "Unimproved")
            else:
                status = "Active"
            group = space.group.title() if space.group else ("Railroad" if space.kind == "station" else "Utility")
            building_cost = f"${space.house_cost} each" if space.kind == "property" else "—"
            self.manage_tree.insert(
                "",
                "end",
                iid=str(position),
                text=space.name,
                values=(group, status, building_cost, f"${space.price // 2}"),
            )
        if selected and self.manage_tree.exists(selected[0]):
            self.manage_tree.selection_set(selected[0])
        elif self.manage_tree.get_children():
            self.manage_tree.selection_set(self.manage_tree.get_children()[0])
        self.manage_cash_label.configure(text=f"{self.players[self.current]['name']} — cash ${self.players[self.current]['money']:,}")
        self.refresh()

    def managed_position(self) -> int | None:
        selection = self.manage_tree.selection() if hasattr(self, "manage_tree") else ()
        return int(selection[0]) if selection else None

    def mortgage_selected(self) -> None:
        position = self.managed_position()
        if position is None:
            return
        space = SPACES[position]
        state = self.property_state[position]
        if state["mortgaged"]:
            messagebox.showinfo("Already mortgaged", "That property is already mortgaged.", parent=self.manage_window)
            return
        if space.kind == "property" and self.group_has_buildings(space.group):
            messagebox.showerror(
                "Buildings must be sold",
                "Sell every house and hotel in this color group before mortgaging any property in it.",
                parent=self.manage_window,
            )
            return
        value = space.price // 2
        state["mortgaged"] = True
        self.change_money(self.current, value)
        self.log(f"{self.players[self.current]['name']} mortgages {space.name} for ${value}.")
        self.check_debt_resolved()
        self.refresh_property_manager()

    def unmortgage_selected(self) -> None:
        position = self.managed_position()
        if position is None:
            return
        space = SPACES[position]
        state = self.property_state[position]
        if not state["mortgaged"]:
            messagebox.showinfo("Not mortgaged", "That property is not mortgaged.", parent=self.manage_window)
            return
        cost = ceil((space.price // 2) * 1.10)
        if self.players[self.current]["money"] < cost:
            messagebox.showerror("Not enough cash", f"Lifting this mortgage costs ${cost}.", parent=self.manage_window)
            return
        self.change_money(self.current, -cost)
        state["mortgaged"] = False
        self.log(f"{self.players[self.current]['name']} lifts the mortgage on {space.name} for ${cost}.")
        self.refresh_property_manager()

    def build_selected(self) -> None:
        position = self.managed_position()
        if position is None:
            return
        space = SPACES[position]
        if space.kind != "property":
            messagebox.showerror("Cannot build", "Houses and hotels can only be built on colored properties.", parent=self.manage_window)
            return
        group_positions = self.group_positions(space.group)
        if not self.owns_full_group(self.current, space.group):
            messagebox.showerror("Color group required", "You must own the complete color group before building.", parent=self.manage_window)
            return
        if any(self.property_state[pos]["mortgaged"] for pos in group_positions):
            messagebox.showerror("Mortgaged group", "Lift every mortgage in this color group before building.", parent=self.manage_window)
            return
        levels = [int(self.property_state[pos]["buildings"]) for pos in group_positions]
        level = int(self.property_state[position]["buildings"])
        if level >= 5:
            messagebox.showinfo("Hotel already built", "This property already has a hotel.", parent=self.manage_window)
            return
        if level != min(levels):
            messagebox.showerror("Build evenly", "Build evenly across every property in the color group.", parent=self.manage_window)
            return
        if self.players[self.current]["money"] < space.house_cost:
            messagebox.showerror("Not enough cash", f"This building costs ${space.house_cost}.", parent=self.manage_window)
            return
        self.change_money(self.current, -space.house_cost)
        self.property_state[position]["buildings"] = level + 1
        building = "a hotel" if level + 1 == 5 else "a house"
        self.log(f"{self.players[self.current]['name']} builds {building} on {space.name} for ${space.house_cost}.")
        self.refresh_property_manager()

    def sell_building_selected(self) -> None:
        position = self.managed_position()
        if position is None:
            return
        space = SPACES[position]
        if space.kind != "property":
            return
        group_positions = self.group_positions(space.group)
        levels = [int(self.property_state[pos]["buildings"]) for pos in group_positions]
        level = int(self.property_state[position]["buildings"])
        if level == 0:
            messagebox.showinfo("No buildings", "There is no house or hotel to sell here.", parent=self.manage_window)
            return
        if level != max(levels):
            messagebox.showerror("Sell evenly", "Sell buildings evenly across the color group.", parent=self.manage_window)
            return
        refund = space.house_cost // 2
        self.property_state[position]["buildings"] = level - 1
        self.change_money(self.current, refund)
        building = "hotel" if level == 5 else "house"
        self.log(f"{self.players[self.current]['name']} sells a {building} on {space.name} for ${refund}.")
        self.check_debt_resolved()
        self.refresh_property_manager()

    def property_tradeable(self, position: int) -> bool:
        space = SPACES[position]
        return space.kind != "property" or not self.group_has_buildings(space.group)

    def open_trade_dialog(self) -> None:
        if self.phase not in {"roll", "extra_roll", "decision", "end", "debt"}:
            return
        partners = [index for index, player in enumerate(self.players) if player["active"] and index != self.current]
        if not partners:
            return
        window = tk.Toplevel(self.root)
        self.trade_window = window
        window.title("Propose a trade")
        window.geometry("900x580")
        window.transient(self.root)
        window.grab_set()
        window.protocol("WM_DELETE_WINDOW", self.close_trade_dialog)
        outer = ttk.Frame(window, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="MULTI-PROPERTY TRADE", font=("Helvetica", 20, "bold")).pack()
        ttk.Label(
            outer,
            text="Select any number of properties and/or cash from each side. Hold Command/Ctrl to select several.",
        ).pack(pady=(4, 14))
        partner_row = ttk.Frame(outer)
        partner_row.pack(fill="x", pady=(0, 12))
        ttk.Label(partner_row, text="Trade with:").pack(side="left")
        self.trade_partner_var = tk.StringVar(value=self.players[partners[0]]["name"])
        self.trade_partner_lookup = {self.players[index]["name"]: index for index in partners}
        partner_box = ttk.Combobox(
            partner_row,
            textvariable=self.trade_partner_var,
            values=list(self.trade_partner_lookup),
            state="readonly",
        )
        partner_box.pack(side="left", padx=8)
        partner_box.bind("<<ComboboxSelected>>", lambda _event: self.populate_trade_lists())

        columns = ttk.Frame(outer)
        columns.pack(fill="both", expand=True)
        columns.columnconfigure(0, weight=1)
        columns.columnconfigure(1, weight=1)
        columns.rowconfigure(1, weight=1)
        self.trade_left_title = ttk.Label(columns, font=("Helvetica", 12, "bold"))
        self.trade_left_title.grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.trade_right_title = ttk.Label(columns, font=("Helvetica", 12, "bold"))
        self.trade_right_title.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.trade_left_list = tk.Listbox(columns, selectmode="extended", exportselection=False, height=14)
        self.trade_left_list.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=6)
        self.trade_right_list = tk.Listbox(columns, selectmode="extended", exportselection=False, height=14)
        self.trade_right_list.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=6)

        left_cash = ttk.Frame(columns)
        left_cash.grid(row=2, column=0, sticky="ew", padx=(0, 8))
        ttk.Label(left_cash, text="Cash offered: $").pack(side="left")
        self.trade_left_cash = tk.StringVar(value="0")
        ttk.Entry(left_cash, textvariable=self.trade_left_cash, width=12).pack(side="left")
        right_cash = ttk.Frame(columns)
        right_cash.grid(row=2, column=1, sticky="ew", padx=(8, 0))
        ttk.Label(right_cash, text="Cash offered: $").pack(side="left")
        self.trade_right_cash = tk.StringVar(value="0")
        ttk.Entry(right_cash, textvariable=self.trade_right_cash, width=12).pack(side="left")

        ttk.Label(
            outer,
            text="Mortgaged properties may be traded and remain mortgaged. Properties in an improved color group are hidden until all buildings there are sold.",
            foreground="#59665f",
            wraplength=820,
        ).pack(pady=12)
        button_row = ttk.Frame(outer)
        button_row.pack(fill="x")
        ttk.Button(button_row, text="Cancel", command=self.close_trade_dialog).pack(side="left")
        ttk.Button(button_row, text="Review with partner", command=self.review_trade).pack(side="right")
        self.populate_trade_lists()

    def populate_trade_lists(self) -> None:
        partner = self.trade_partner_lookup[self.trade_partner_var.get()]
        self.trade_left_title.configure(
            text=f"{self.players[self.current]['name']} offers (cash ${self.players[self.current]['money']:,})"
        )
        self.trade_right_title.configure(
            text=f"{self.players[partner]['name']} offers (cash ${self.players[partner]['money']:,})"
        )
        self.trade_left_list.delete(0, "end")
        self.trade_right_list.delete(0, "end")
        self.trade_left_positions = [
            position
            for position, owner in sorted(self.owners.items())
            if owner == self.current and self.property_tradeable(position)
        ]
        self.trade_right_positions = [
            position
            for position, owner in sorted(self.owners.items())
            if owner == partner and self.property_tradeable(position)
        ]
        for position in self.trade_left_positions:
            self.trade_left_list.insert("end", self.trade_property_label(position))
        for position in self.trade_right_positions:
            self.trade_right_list.insert("end", self.trade_property_label(position))

    def trade_property_label(self, position: int) -> str:
        space = SPACES[position]
        mortgage = " — MORTGAGED" if self.property_state[position]["mortgaged"] else ""
        return f"{space.name} (${space.price}){mortgage}"

    def review_trade(self) -> None:
        partner = self.trade_partner_lookup[self.trade_partner_var.get()]
        try:
            left_cash = int(self.trade_left_cash.get())
            right_cash = int(self.trade_right_cash.get())
        except ValueError:
            messagebox.showerror("Invalid cash", "Cash offers must be whole-dollar amounts.", parent=self.trade_window)
            return
        if left_cash < 0 or right_cash < 0:
            messagebox.showerror("Invalid cash", "Cash offers cannot be negative.", parent=self.trade_window)
            return
        if left_cash > self.players[self.current]["money"] or right_cash > self.players[partner]["money"]:
            messagebox.showerror("Not enough cash", "A player cannot offer more cash than they currently have.", parent=self.trade_window)
            return
        left_properties = [self.trade_left_positions[index] for index in self.trade_left_list.curselection()]
        right_properties = [self.trade_right_positions[index] for index in self.trade_right_list.curselection()]
        if not left_properties and left_cash == 0:
            messagebox.showerror("Empty offer", f"{self.players[self.current]['name']} must offer something.", parent=self.trade_window)
            return
        if not right_properties and right_cash == 0:
            messagebox.showerror("Empty offer", f"{self.players[partner]['name']} must offer something.", parent=self.trade_window)
            return

        def describe(properties: list[int], cash: int) -> str:
            parts = [SPACES[position].name for position in properties]
            if cash:
                parts.append(f"${cash}")
            return ", ".join(parts)

        proposer_name = self.players[self.current]["name"]
        partner_name = self.players[partner]["name"]
        summary = (
            f"{proposer_name} gives:\n{describe(left_properties, left_cash)}\n\n"
            f"{partner_name} gives:\n{describe(right_properties, right_cash)}\n\n"
            f"Pass the controls to {partner_name}. Does {partner_name} accept this trade?"
        )
        if not messagebox.askyesno("Accept trade?", summary, parent=self.trade_window):
            self.log(f"{partner_name} declined a trade from {proposer_name}.")
            return

        self.players[self.current]["money"] -= left_cash
        self.players[partner]["money"] += left_cash
        self.players[partner]["money"] -= right_cash
        self.players[self.current]["money"] += right_cash
        for position in left_properties:
            self.owners[position] = partner
        for position in right_properties:
            self.owners[position] = self.current
        self.log(
            f"Trade completed: {proposer_name} gave {describe(left_properties, left_cash)}; "
            f"{partner_name} gave {describe(right_properties, right_cash)}."
        )
        self.check_debt_resolved()
        self.close_trade_dialog()

    def close_trade_dialog(self) -> None:
        if self.trade_window is not None and self.trade_window.winfo_exists():
            self.trade_window.grab_release()
            self.trade_window.destroy()
        self.trade_window = None
        self.refresh()

    def draw_card(self, deck: tuple[tuple[str, str, int], ...], deck_name: str) -> None:
        text, action, value = random.choice(deck)
        self.log(f"{deck_name}: {text}")
        if action == "money":
            self.change_money(self.current, value)
            if self.players[self.current]["money"] < 0:
                self.enter_debt(self.phase_after_action())
            else:
                self.complete_action()
        elif action == "jail":
            self.send_to_jail(self.current)
            self.complete_action()
        elif action == "jail_card":
            self.players[self.current]["jail_cards"] += 1
            self.log(f"{self.players[self.current]['name']} keeps the Get Out of Jail Free card.")
            self.complete_action()
        elif action == "move":
            self.move_to(self.current, value)
            self.resolve_landing()
        elif action == "back":
            self.players[self.current]["position"] = (self.players[self.current]["position"] - value) % 40
            self.resolve_landing()

    def send_to_jail(self, player_index: int) -> None:
        player = self.players[player_index]
        player["position"] = 10
        player["jailed"] = True
        player["jail_turns"] = 0
        self.doubles_count = 0
        self.extra_roll_pending = False
        self.log(f"{player['name']} goes to Jail.")

    def change_money(self, player_index: int, amount: int) -> None:
        player = self.players[player_index]
        if not player["active"]:
            return
        player["money"] += amount

    def enter_debt(self, return_phase: str) -> None:
        self.phase = "debt"
        self.debt_return_phase = return_phase
        amount = -self.players[self.current]["money"]
        self.log(
            f"{self.players[self.current]['name']} owes ${amount}. Mortgage or trade property, "
            "sell buildings, or declare bankruptcy."
        )

    def check_debt_resolved(self) -> None:
        if self.phase == "debt" and self.players[self.current]["money"] >= 0:
            self.phase = self.debt_return_phase
            self.log(f"{self.players[self.current]['name']} raised enough cash to settle the debt.")

    def declare_bankruptcy(self) -> None:
        if self.phase != "debt":
            return
        name = self.players[self.current]["name"]
        if not messagebox.askyesno("Declare bankruptcy?", f"Remove {name} from the game and return all properties to the bank?"):
            return
        self.bankrupt(self.current)
        if self.phase != "game_over":
            self.phase = "end"
        self.refresh()

    def bankrupt(self, player_index: int) -> None:
        player = self.players[player_index]
        player["active"] = False
        player["jailed"] = False
        player["jail_turns"] = 0
        released = [position for position, owner in self.owners.items() if owner == player_index]
        for position in released:
            del self.owners[position]
            self.property_state[position] = {"mortgaged": False, "buildings": 0}
        self.log(f"{player['name']} is bankrupt. Their properties return to the bank.")
        active = [index for index, item in enumerate(self.players) if item["active"]]
        if len(active) == 1:
            winner = self.players[active[0]]
            self.phase = "game_over"
            self.turn_label.configure(text=f"{winner['name']} wins!", foreground=winner["color"])
            self.log(f"{winner['name']} is the last player standing and wins the game!")
            messagebox.showinfo("Game over", f"{winner['name']} wins!")

    def end_turn(self) -> None:
        if self.phase != "end":
            return
        self.doubles_count = 0
        self.extra_roll_pending = False
        for offset in range(1, len(self.players) + 1):
            candidate = (self.current + offset) % len(self.players)
            if self.players[candidate]["active"]:
                self.current = candidate
                break
        self.phase = "roll"
        self.pending_property = None
        self.dice_label.configure(text="Roll the dice")
        self.log(f"Pass the controls to {self.players[self.current]['name']}.")
        self.refresh()


def main() -> None:
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("clam")
    except tk.TclError:
        pass
    LocalMonopoly(root)
    root.mainloop()


if __name__ == "__main__":
    main()
