"""
Calculator — Standard & Scientific Expression Calculator (Python / Tkinter)
Algorithms: Lexical Tokenizer -> Shunting-Yard (Infix to RPN) -> RPN Evaluator
"""

from __future__ import annotations

import math
import re
import tkinter as tk

PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3, "u-": 4, "%": 5}
RIGHT_ASSOC = {"^", "u-"}
FUNCTIONS = {"sin", "cos", "tan", "log", "ln", "√"}


def round_precision(n: float) -> float | int:
    if not math.isfinite(n):
        return n
    if abs(n) < 1e-13:
        return 0
    val = float(f"{n:.12g}")
    return int(val) if val.is_integer() else val


def format_number(num: float | int) -> str:
    if not math.isfinite(num):
        return "Error"
    s = str(num)
    if "." in s:
        whole, dec = s.split(".", 1)
        return f"{int(whole):,}.{dec}"
    return f"{int(s):,}"


def tokenize(raw: str) -> list[tuple[str, object]]:
    tokens: list[tuple[str, object]] = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch.isspace():
            i += 1
            continue
        if ch.isdigit() or ch == ".":
            num_str = ""
            while i < len(raw) and (raw[i].isdigit() or raw[i] == "."):
                num_str += raw[i]
                i += 1
            tokens.append(("num", float(num_str)))
            continue
        if ch == "π":
            tokens.append(("num", math.pi))
            i += 1
            continue
        if ch.isalpha() or ch == "√":
            fn = ""
            while i < len(raw) and (raw[i].isalpha() or raw[i] == "√"):
                fn += raw[i]
                i += 1
            if fn not in FUNCTIONS:
                raise ValueError(f"Unknown function: {fn}")
            tokens.append(("fn", fn))
            continue
        if ch in ("(", ")"):
            tokens.append(("paren", ch))
            i += 1
            continue
        if ch in "+-*/^%":
            prev = tokens[-1] if tokens else None
            is_unary = ch == "-" and (
                prev is None or prev[0] == "op" or prev == ("paren", "(") or prev[0] == "fn"
            )
            tokens.append(("op", "u-" if is_unary else ch))
            i += 1
            continue
        raise ValueError(f"Unexpected char: {ch}")
    return tokens


def to_rpn(tokens: list[tuple[str, object]]) -> list[tuple[str, object]]:
    out: list[tuple[str, object]] = []
    stack: list[tuple[str, object]] = []
    for kind, val in tokens:
        if kind == "num":
            out.append((kind, val))
        elif kind == "fn":
            stack.append((kind, val))
        elif kind == "op":
            while stack:
                top_kind, top_val = stack[-1]
                if top_kind == "op" and (
                    (val not in RIGHT_ASSOC and PRECEDENCE[str(val)] <= PRECEDENCE[str(top_val)])
                    or (val in RIGHT_ASSOC and PRECEDENCE[str(val)] < PRECEDENCE[str(top_val)])
                ):
                    out.append(stack.pop())
                else:
                    break
            stack.append((kind, val))
        elif kind == "paren" and val == "(":
            stack.append((kind, val))
        elif kind == "paren" and val == ")":
            while stack and stack[-1] != ("paren", "("):
                out.append(stack.pop())
            if not stack:
                raise ValueError("Mismatched parentheses")
            stack.pop()
            if stack and stack[-1][0] == "fn":
                out.append(stack.pop())
    while stack:
        top = stack.pop()
        if top[0] == "paren":
            raise ValueError("Mismatched parentheses")
        out.append(top)
    return out


def eval_rpn(rpn: list[tuple[str, object]], use_radians: bool = False) -> float | int:
    stack: list[float] = []
    to_angle = (lambda x: x) if use_radians else math.radians
    for kind, val in rpn:
        if kind == "num":
            stack.append(float(val))
        elif kind == "op":
            if val == "u-":
                stack.append(-stack.pop())
            elif val == "%":
                stack.append(stack.pop() / 100.0)
            else:
                b, a = stack.pop(), stack.pop()
                if val == "+":
                    stack.append(a + b)
                elif val == "-":
                    stack.append(a - b)
                elif val == "*":
                    stack.append(a * b)
                elif val == "/":
                    if b == 0:
                        raise ZeroDivisionError("Divide by zero")
                    stack.append(a / b)
                elif val == "^":
                    stack.append(math.pow(a, b))
        elif kind == "fn":
            x = stack.pop()
            if val == "sin":
                stack.append(math.sin(to_angle(x)))
            elif val == "cos":
                stack.append(math.cos(to_angle(x)))
            elif val == "tan":
                stack.append(math.tan(to_angle(x)))
            elif val == "log":
                stack.append(math.log10(x))
            elif val == "ln":
                stack.append(math.log(x))
            elif val == "√":
                stack.append(math.sqrt(x))
    if len(stack) != 1:
        raise ValueError("Invalid expression")
    return round_precision(stack[0])


class CalculatorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Calculator")
        self.geometry("390x610")
        self.resizable(False, False)
        self.configure(bg="#e7ebf0")

        self.expression = ""
        self.last_evaluated = ""
        self.use_radians = False
        self.sci_visible = False
        self.history: list[tuple[str, float | int]] = []

        self._build_ui()

    def _build_ui(self) -> None:
        card = tk.Frame(self, bg="#f2f5f9", padx=18, pady=18)
        card.pack(fill="both", expand=True, padx=14, pady=14)

        top = tk.Frame(card, bg="#f2f5f9")
        top.pack(fill="x")
        tk.Button(top, text="Sci", command=self._toggle_sci, bg="#ffffff", fg="#353f4b", relief="flat", padx=10, pady=4).pack(side="left")
        self.angle_btn = tk.Button(top, text="DEG", command=self._toggle_angle, bg="#ffffff", fg="#353f4b", relief="flat", padx=10, pady=4)
        tk.Button(top, text="History", command=self._show_history, bg="#ffffff", fg="#353f4b", relief="flat", padx=10, pady=4).pack(side="right")

        self.expr_lbl = tk.Label(card, text="", font=("Segoe UI", 13), bg="#f2f5f9", fg="#7c8796", anchor="e")
        self.expr_lbl.pack(fill="x", pady=(18, 4))

        self.res_lbl = tk.Label(card, text="0", font=("Segoe UI", 34), bg="#f2f5f9", fg="#1e242b", anchor="e")
        self.res_lbl.pack(fill="x", pady=(0, 14))

        self.sci_frame = tk.Frame(card, bg="#f2f5f9")
        sci_keys = [("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("√", "√("), ("xʸ", "^"), ("log", "log("), ("ln", "ln("), ("(", "("), (")", ")"), ("π", "π")]
        for idx, (label, val) in enumerate(sci_keys):
            r, c = divmod(idx, 5)
            tk.Button(self.sci_frame, text=label, command=lambda v=val: self._insert(v), bg="#dfe5ed", fg="#353f4b", relief="flat", height=1).grid(row=r, column=c, sticky="nsew", padx=3, pady=3)
        for c in range(5):
            self.sci_frame.columnconfigure(c, weight=1)

        pad = tk.Frame(card, bg="#f2f5f9")
        pad.pack(fill="both", expand=True)

        rows = [
            [("C", "clear", "fn"), ("+/-", "negate", "fn"), ("%", "%", "fn"), ("÷", "/", "op")],
            [("7", "7", "num"), ("8", "8", "num"), ("9", "9", "num"), ("×", "*", "op")],
            [("4", "4", "num"), ("5", "5", "num"), ("6", "6", "num"), ("−", "-", "op")],
            [("1", "1", "num"), ("2", "2", "num"), ("3", "3", "num"), ("+", "+", "op")],
            [("0", "0", "wide"), (".", ".", "num"), ("=", "equals", "op")],
        ]

        for r_idx, row in enumerate(rows):
            c_idx = 0
            for label, val, kind in row:
                bg, fg = ("#ffffff", "#1e242b")
                if kind == "fn":
                    bg, fg = ("#dfe5ed", "#353f4b")
                elif kind == "op":
                    bg, fg = ("#f28b1a", "#ffffff")

                cmd = (
                    self._clear if val == "clear"
                    else self._negate if val == "negate"
                    else self._equals if val == "equals"
                    else lambda v=val: self._insert(v)
                )
                span = 2 if kind == "wide" else 1
                btn = tk.Button(pad, text=label, command=cmd, bg=bg, fg=fg, font=("Segoe UI", 15, "bold"), relief="flat")
                btn.grid(row=r_idx, column=c_idx, columnspan=span, sticky="nsew", padx=5, pady=5)
                c_idx += span
            pad.rowconfigure(r_idx, weight=1)
        for c in range(4):
            pad.columnconfigure(c, weight=1)

    def _toggle_sci(self) -> None:
        self.sci_visible = not self.sci_visible
        if self.sci_visible:
            self.sci_frame.pack(fill="x", pady=(0, 8))
            self.angle_btn.pack(side="left", padx=6)
        else:
            self.sci_frame.pack_forget()
            self.angle_btn.pack_forget()

    def _toggle_angle(self) -> None:
        self.use_radians = not self.use_radians
        self.angle_btn.config(text="RAD" if self.use_radians else "DEG")

    def _insert(self, val: str) -> None:
        self.last_evaluated = ""
        self.expression += val
        self._update_display()

    def _clear(self) -> None:
        self.expression = ""
        self.last_evaluated = ""
        self._update_display()

    def _negate(self) -> None:
        if not self.expression:
            return
        self.expression = self.expression[1:] if self.expression.startswith("-") else f"-{self.expression}"
        self._update_display()

    def _equals(self) -> None:
        if not self.expression:
            return
        try:
            val = eval_rpn(to_rpn(tokenize(self.expression)), self.use_radians)
            self.history.insert(0, (self.expression, val))
            self.history = self.history[:20]
            self.last_evaluated = self.expression
            self.expression = str(val)
            self.expr_lbl.config(text=self.last_evaluated)
            self.res_lbl.config(text=format_number(val))
        except ZeroDivisionError:
            self.res_lbl.config(text="Error ÷ 0")
        except Exception:
            self.res_lbl.config(text="Error")

    def _update_display(self) -> None:
        self.expr_lbl.config(text=self.last_evaluated or self.expression)
        if not self.expression:
            self.res_lbl.config(text="0")
            return
        try:
            val = eval_rpn(to_rpn(tokenize(self.expression)), self.use_radians)
            self.res_lbl.config(text=format_number(val))
        except Exception:
            m = re.search(r"(\d+(?:\.\d+)?)$", self.expression)
            if m:
                self.res_lbl.config(text=format_number(float(m.group(1)) if "." in m.group(1) else int(m.group(1))))

    def _show_history(self) -> None:
        win = tk.Toplevel(self)
        win.title("History")
        win.geometry("300x340")
        lb = tk.Listbox(win, font=("Segoe UI", 11))
        lb.pack(fill="both", expand=True, padx=10, pady=10)
        for expr, res in self.history:
            lb.insert("end", f"{expr} = {format_number(res)}")


if __name__ == "__main__":
    CalculatorApp().mainloop()
