"""
Rock-Paper-Scissors Arena (Python / Tkinter)
Algorithms: 2nd-Order Markov Chain Predictor + Fair CSPRNG + Best-of-N Engine
"""

from __future__ import annotations

import secrets
import tkinter as tk
from tkinter import ttk

MOVES = ("rock", "paper", "scissors")
COUNTER = {"rock": "paper", "paper": "scissors", "scissors": "rock"}
BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
EMOJI = {"rock": "🪨", "paper": "📄", "scissors": "✂️"}


class RPSArenaApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Rock-Paper-Scissors")
        self.geometry("680x560")
        self.configure(bg="#eef5f0")

        self.ai_mode = tk.StringVar(value="markov")
        self.best_of = tk.IntVar(value=5)
        self.player_score = 0
        self.cpu_score = 0
        self.draws = 0
        self.streak = 0
        self.match_over = False

        self.history: list[str] = []
        self.markov2: dict[tuple[str, str], dict[str, int]] = {}
        self.markov1: dict[str, dict[str, int]] = {}
        self.freq = {"rock": 1, "paper": 1, "scissors": 1}

        self._build_ui()
        self._update_telemetry()

    def _build_ui(self) -> None:
        wrap = tk.Frame(self, bg="#eef5f0", padx=20, pady=20)
        wrap.pack(fill="both", expand=True)

        top = tk.Frame(wrap, bg="#eef5f0")
        top.pack(fill="x", pady=(0, 12))
        tk.Label(top, text="Rock-Paper-Scissors", font=("Segoe UI", 20, "bold"), bg="#eef5f0", fg="#0f1f17").pack(side="left")
        tk.Button(top, text="Reset", command=self.reset_match, bg="#ffffff", fg="#0f1f17", relief="flat", padx=12, pady=5).pack(side="right")

        cfg = tk.Frame(wrap, bg="#eef5f0")
        cfg.pack(fill="x", pady=(0, 12))
        ttk.Combobox(cfg, textvariable=self.ai_mode, values=("markov", "random"), state="readonly", width=12).pack(side="left", padx=(0, 8))
        ttk.Combobox(cfg, textvariable=self.best_of, values=(0, 3, 5, 7), state="readonly", width=8).pack(side="left")

        self.score_lbl = tk.Label(wrap, text="You: 0   |   Draws: 0   |   Computer: 0", font=("Segoe UI", 13, "bold"), bg="#ffffff", fg="#0f1f17", pady=12)
        self.score_lbl.pack(fill="x", pady=(0, 12))

        self.stage_lbl = tk.Label(wrap, text="Pick Rock, Paper, or Scissors to begin!", font=("Segoe UI", 14, "bold"), bg="#ffffff", fg="#0f5c3a", pady=24)
        self.stage_lbl.pack(fill="x", pady=(0, 14))

        btn_row = tk.Frame(wrap, bg="#eef5f0")
        btn_row.pack(fill="x", pady=(0, 14))
        self.move_btns: list[tk.Button] = []
        for mv in MOVES:
            b = tk.Button(
                btn_row,
                text=f"{EMOJI[mv]}  {mv.title()}",
                command=lambda m=mv: self.play_round(m),
                bg="#0f5c3a",
                fg="#ffffff",
                font=("Segoe UI", 12, "bold"),
                relief="flat",
                pady=12,
            )
            b.pack(side="left", fill="x", expand=True, padx=5)
            self.move_btns.append(b)

        self.telemetry_lbl = tk.Label(wrap, text="", font=("Segoe UI", 10), bg="#ffffff", fg="#475e52", pady=10, padx=12, anchor="w", justify="left")
        self.telemetry_lbl.pack(fill="x")

        self.bind("<r>", lambda _: self.play_round("rock"))
        self.bind("<p>", lambda _: self.play_round("paper"))
        self.bind("<s>", lambda _: self.play_round("scissors"))

    def _predict_distribution(self) -> tuple[dict[str, float], str]:
        if self.ai_mode.get() == "random":
            return {m: 1 / 3 for m in MOVES}, "Fair CSPRNG (Uniform)"

        counts = None
        source = "Global Frequency Prior"
        if len(self.history) >= 2:
            k2 = (self.history[-2], self.history[-1])
            c2 = self.markov2.get(k2)
            if c2 and sum(c2.values()) >= 2:
                counts = c2
                source = "2nd-Order Markov Transition"
        if counts is None and len(self.history) >= 1:
            c1 = self.markov1.get(self.history[-1])
            if c1:
                counts = c1
                source = "1st-Order Markov Transition"
        if counts is None:
            counts = self.freq
        total = sum(counts.values())
        return {m: counts[m] / total for m in MOVES}, source

    def _update_markov(self, move: str) -> None:
        self.freq[move] += 1
        if len(self.history) >= 1:
            k1 = self.history[-1]
            self.markov1.setdefault(k1, {"rock": 0, "paper": 0, "scissors": 0})[move] += 1
        if len(self.history) >= 2:
            k2 = (self.history[-2], self.history[-1])
            self.markov2.setdefault(k2, {"rock": 0, "paper": 0, "scissors": 0})[move] += 1
        self.history.append(move)

    def _update_telemetry(self) -> None:
        dist, source = self._predict_distribution()
        self.telemetry_lbl.config(
            text=(
                f"AI Model: {source}\n"
                f"P(Rock)={dist['rock']*100:.0f}%   "
                f"P(Paper)={dist['paper']*100:.0f}%   "
                f"P(Scissors)={dist['scissors']*100:.0f}%"
            )
        )

    def play_round(self, player_move: str) -> None:
        if self.match_over:
            return
        dist, _ = self._predict_distribution()
        if self.ai_mode.get() == "random":
            cpu_move = secrets.choice(MOVES)
        else:
            predicted = max(MOVES, key=lambda m: dist[m])
            cpu_move = COUNTER[predicted]

        if BEATS[player_move] == cpu_move:
            self.player_score += 1
            self.streak = self.streak + 1 if self.streak >= 0 else 1
            msg = f"You Win! {EMOJI[player_move]} beats {EMOJI[cpu_move]}"
        elif BEATS[cpu_move] == player_move:
            self.cpu_score += 1
            self.streak = self.streak - 1 if self.streak <= 0 else -1
            msg = f"Computer Wins! {EMOJI[cpu_move]} beats {EMOJI[player_move]}"
        else:
            self.draws += 1
            msg = f"Draw! Both chose {EMOJI[player_move]}"

        self._update_markov(player_move)
        self._update_telemetry()
        self.score_lbl.config(text=f"You: {self.player_score}   |   Draws: {self.draws}   |   Computer: {self.cpu_score}")
        self.stage_lbl.config(text=msg)

        bo = self.best_of.get()
        if bo > 0:
            target = (bo + 1) // 2
            if self.player_score >= target or self.cpu_score >= target:
                self.match_over = True
                for b in self.move_btns:
                    b.config(state="disabled")
                winner = "You won the match!" if self.player_score >= target else "Computer won the match!"
                self.stage_lbl.config(text=f"{winner} ({self.player_score}-{self.cpu_score})")

    def reset_match(self) -> None:
        self.player_score = self.cpu_score = self.draws = self.streak = 0
        self.match_over = False
        for b in self.move_btns:
            b.config(state="normal")
        self.score_lbl.config(text="You: 0   |   Draws: 0   |   Computer: 0")
        self.stage_lbl.config(text="Pick Rock, Paper, or Scissors to begin!")
        self._update_telemetry()


if __name__ == "__main__":
    RPSArenaApp().mainloop()
