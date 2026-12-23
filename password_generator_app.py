"""
Password Studio — CSPRNG Password & Diceware Passphrase Generator (Python / Tkinter)
Algorithms: secrets CSPRNG, Fisher-Yates Shuffle, Shannon Entropy & Crack-Time Estimator
"""

from __future__ import annotations

import math
import secrets
import tkinter as tk
from tkinter import ttk

UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOWER = "abcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"
SYMBOLS = "!@#$%^&*()-_=+[]{}|;:,.<>?"
AMBIGUOUS = set("0O1lI")

WORD_LIST = [
    "amber", "anchor", "atlas", "aurora", "beacon", "breeze", "canyon", "cascade",
    "cedar", "cipher", "cobalt", "comet", "coral", "cosmos", "crisp", "crystal",
    "delta", "drift", "echo", "emerald", "falcon", "fjord", "forest", "frost",
    "galaxy", "glacier", "granite", "harbor", "horizon", "indigo", "ivory", "jade",
    "jasper", "kestrel", "lagoon", "lantern", "lumen", "meadow", "meteor", "mirage",
    "nebula", "nimbus", "oasis", "obsidian", "onyx", "opal", "orbit", "origami",
    "phoenix", "prism", "pulse", "quartz", "quiver", "raven", "ripple", "river",
    "saffron", "sapphire", "sequoia", "shadow", "sierra", "silver", "solstice", "sonic",
    "spark", "summit", "timber", "topaz", "trident", "tundra", "velvet", "vertex",
    "vortex", "willow", "zephyr", "zenith",
]


def format_crack_time(bits: float) -> str:
    seconds = math.pow(2, bits - 1) / 1e10
    if seconds < 1:
        return "Instant"
    if seconds < 60:
        return f"{round(seconds)} sec"
    if seconds < 3600:
        return f"{round(seconds / 60)} min"
    if seconds < 86400:
        return f"{round(seconds / 3600)} hrs"
    if seconds < 31536000:
        return f"{round(seconds / 86400)} days"
    years = seconds / 31536000
    if years < 1e6:
        return f"{round(years):,} yrs"
    if years < 1e9:
        return f"{years / 1e6:.1f}M yrs"
    return "Centuries+"


class PasswordStudioApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Password Studio")
        self.geometry("620x580")
        self.configure(bg="#eef5f0")

        self.mode = tk.StringVar(value="random")
        self.length_var = tk.IntVar(value=18)
        self.words_var = tk.IntVar(value=5)
        self.opt_upper = tk.BooleanVar(value=True)
        self.opt_lower = tk.BooleanVar(value=True)
        self.opt_digits = tk.BooleanVar(value=True)
        self.opt_symbols = tk.BooleanVar(value=True)
        self.opt_ambiguous = tk.BooleanVar(value=False)
        self.phrase_sep = tk.StringVar(value="-")
        self.phrase_cap = tk.BooleanVar(value=True)
        self.phrase_num = tk.BooleanVar(value=True)
        self.masked = False
        self.current_pw = ""

        self._build_ui()
        self.generate()

    def _build_ui(self) -> None:
        wrap = tk.Frame(self, bg="#eef5f0", padx=20, pady=20)
        wrap.pack(fill="both", expand=True)

        tk.Label(wrap, text="Password Studio", font=("Segoe UI", 20, "bold"), bg="#eef5f0", fg="#0f1f17").pack(anchor="w")

        mode_row = tk.Frame(wrap, bg="#eef5f0", pady=10)
        mode_row.pack(fill="x")
        ttk.Radiobutton(mode_row, text="Random Characters", variable=self.mode, value="random", command=self.generate).pack(side="left", padx=(0, 12))
        ttk.Radiobutton(mode_row, text="Diceware Passphrase", variable=self.mode, value="passphrase", command=self.generate).pack(side="left")

        vault = tk.Frame(wrap, bg="#ffffff", padx=16, pady=16)
        vault.pack(fill="x", pady=(0, 14))
        self.pw_label = tk.Label(vault, text="", font=("Consolas", 15, "bold"), bg="#ffffff", fg="#0f1f17", wraplength=540, justify="left")
        self.pw_label.pack(anchor="w", pady=(0, 10))

        btn_row = tk.Frame(vault, bg="#ffffff")
        btn_row.pack(fill="x", pady=(0, 10))
        tk.Button(btn_row, text="Generate New", command=self.generate, bg="#0f5c3a", fg="#ffffff", relief="flat", padx=14, pady=6).pack(side="left", padx=(0, 8))
        tk.Button(btn_row, text="Copy", command=self._copy, bg="#eef5f0", fg="#0f1f17", relief="flat", padx=14, pady=6).pack(side="left", padx=(0, 8))
        self.mask_btn = tk.Button(btn_row, text="Hide", command=self._toggle_mask, bg="#eef5f0", fg="#0f1f17", relief="flat", padx=14, pady=6)
        self.mask_btn.pack(side="left")

        self.entropy_lbl = tk.Label(vault, text="Strength: Strong", font=("Segoe UI", 10, "bold"), bg="#ffffff", fg="#0f5c3a")
        self.entropy_lbl.pack(anchor="w")

        opts = tk.LabelFrame(wrap, text="Options", bg="#ffffff", padx=14, pady=12)
        opts.pack(fill="x")

        tk.Label(opts, text="Length (Random) / Words (Passphrase)", bg="#ffffff").pack(anchor="w")
        tk.Scale(opts, from_=8, to=64, orient="horizontal", variable=self.length_var, command=lambda _: self.generate(), bg="#ffffff").pack(fill="x")
        tk.Scale(opts, from_=3, to=8, orient="horizontal", variable=self.words_var, command=lambda _: self.generate(), bg="#ffffff").pack(fill="x", pady=(0, 8))

        for txt, var in (
            ("Uppercase (A-Z)", self.opt_upper),
            ("Lowercase (a-z)", self.opt_lower),
            ("Numbers (0-9)", self.opt_digits),
            ("Symbols (!@#$...)", self.opt_symbols),
            ("Exclude Ambiguous (0O1lI)", self.opt_ambiguous),
        ):
            tk.Checkbutton(opts, text=txt, variable=var, command=self.generate, bg="#ffffff").pack(anchor="w")

    def generate(self) -> None:
        if self.mode.get() == "random":
            sets = []
            for enabled, s in (
                (self.opt_upper.get(), UPPER),
                (self.opt_lower.get(), LOWER),
                (self.opt_digits.get(), DIGITS),
                (self.opt_symbols.get(), SYMBOLS),
            ):
                if enabled:
                    filtered = "".join(c for c in s if not (self.opt_ambiguous.get() and c in AMBIGUOUS))
                    if filtered:
                        sets.append(filtered)
            if not sets:
                self.opt_lower.set(True)
                sets.append(LOWER)
            pool = "".join(sets)
            length = self.length_var.get()
            chars = [secrets.choice(s) for s in sets]
            while len(chars) < length:
                chars.append(secrets.choice(pool))
            # Cryptographic Fisher-Yates shuffle
            for i in range(len(chars) - 1, 0, -1):
                j = secrets.randbelow(i + 1)
                chars[i], chars[j] = chars[j], chars[i]
            pw = "".join(chars)
            entropy = length * math.log2(len(pool))
        else:
            count = self.words_var.get()
            words = [secrets.choice(WORD_LIST) for _ in range(count)]
            if self.phrase_cap.get():
                words = [w.capitalize() for w in words]
            pw = self.phrase_sep.get().join(words)
            entropy = count * math.log2(len(WORD_LIST))
            if self.phrase_num.get():
                pw += f"{secrets.randbelow(100):02d}"
                entropy += math.log2(100)

        self.current_pw = pw
        bits = round(entropy)
        tier = "Fortress" if bits >= 96 else "Strong" if bits >= 68 else "Fair" if bits >= 48 else "Weak"
        self.entropy_lbl.config(text=f"Strength: {tier}  •  {bits} bits  •  Crack time: {format_crack_time(entropy)}")
        self._render_pw()

    def _render_pw(self) -> None:
        self.pw_label.config(text="•" * min(len(self.current_pw), 32) if self.masked else self.current_pw)

    def _toggle_mask(self) -> None:
        self.masked = not self.masked
        self.mask_btn.config(text="Show" if self.masked else "Hide")
        self._render_pw()

    def _copy(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.current_pw)


if __name__ == "__main__":
    PasswordStudioApp().mainloop()
