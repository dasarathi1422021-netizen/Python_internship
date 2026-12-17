"""
Tasks — Smart Priority To-Do List (Python / Tkinter)
Algorithms: Weighted Urgency Scoring, Fuzzy Subsequence Search, Undo/Redo Stack
"""

from __future__ import annotations

import datetime
import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk
import uuid

DATA_FILE = Path(__file__).with_name("tasks_data.json")
PRIORITY_WEIGHT = {"high": 60, "medium": 32, "low": 12}
CATEGORIES = ("Work", "Study", "Personal")


class TasksApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Tasks")
        self.geometry("1040x680")
        self.minsize(760, 520)
        self.configure(bg="#f4f5f7")

        self.undo_stack: list[str] = []
        self.redo_stack: list[str] = []
        self.current_filter = tk.StringVar(value="all")
        self.sort_mode = tk.StringVar(value="smart")
        self.search_var = tk.StringVar()

        self.tasks = self._load_tasks()
        self._build_ui()
        self._refresh_list()

    def _load_tasks(self) -> list[dict]:
        if DATA_FILE.exists():
            try:
                return json.loads(DATA_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        today = datetime.date.today().isoformat()
        now_ms = int(datetime.datetime.now().timestamp() * 1000)
        return [
            {"id": str(uuid.uuid4()), "title": "Build Python CLI & GUI To-Do Manager", "priority": "high", "category": "Work", "due": today, "done": False, "createdAt": now_ms - 300000},
            {"id": str(uuid.uuid4()), "title": "Implement Shunting-Yard Calculator Parser", "priority": "medium", "category": "Study", "due": "", "done": True, "createdAt": now_ms - 200000},
            {"id": str(uuid.uuid4()), "title": "Test CSPRNG Password Entropy Analyzer", "priority": "low", "category": "Personal", "due": "", "done": False, "createdAt": now_ms - 100000},
        ]

    def _save_tasks(self) -> None:
        try:
            DATA_FILE.write_text(json.dumps(self.tasks, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _push_history(self) -> None:
        self.undo_stack.append(json.dumps(self.tasks))
        if len(self.undo_stack) > 40:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._sync_history_buttons()

    def _sync_history_buttons(self) -> None:
        self.undo_btn.config(state="normal" if self.undo_stack else "disabled")
        self.redo_btn.config(state="normal" if self.redo_stack else "disabled")

    def undo(self) -> None:
        if not self.undo_stack:
            return
        self.redo_stack.append(json.dumps(self.tasks))
        self.tasks = json.loads(self.undo_stack.pop())
        self._save_tasks()
        self._sync_history_buttons()
        self._refresh_list()

    def redo(self) -> None:
        if not self.redo_stack:
            return
        self.undo_stack.append(json.dumps(self.tasks))
        self.tasks = json.loads(self.redo_stack.pop())
        self._save_tasks()
        self._sync_history_buttons()
        self._refresh_list()

    @staticmethod
    def compute_smart_score(task: dict) -> int:
        if task.get("done"):
            return -100
        score = PRIORITY_WEIGHT.get(task.get("priority", "medium"), 20)
        due_str = task.get("due", "")
        if due_str:
            try:
                due_date = datetime.date.fromisoformat(due_str)
                diff = (due_date - datetime.date.today()).days
                if diff < 0:
                    score += 50
                elif diff == 0:
                    score += 38
                elif diff <= 3:
                    score += 24
                elif diff <= 7:
                    score += 12
            except ValueError:
                pass
        return min(99, score)

    @staticmethod
    def fuzzy_match(text: str, query: str) -> bool:
        q = query.strip().lower()
        if not q:
            return True
        t = text.lower()
        qi = 0
        for ch in t:
            if ch == q[qi]:
                qi += 1
                if qi == len(q):
                    return True
        return False

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg="#f4f5f7", padx=24, pady=16)
        header.pack(fill="x")

        title_box = tk.Frame(header, bg="#f4f5f7")
        title_box.pack(side="left")
        tk.Label(title_box, text="Tasks", font=("Segoe UI", 22, "bold"), bg="#f4f5f7", fg="#141619").pack(anchor="w")
        tk.Label(title_box, text="Organize, prioritize, and track your day", font=("Segoe UI", 10), bg="#f4f5f7", fg="#6b7280").pack(anchor="w")

        actions = tk.Frame(header, bg="#f4f5f7")
        actions.pack(side="right")
        self.undo_btn = tk.Button(actions, text="Undo", command=self.undo, state="disabled", bg="#ffffff", fg="#141619", relief="flat", padx=12, pady=6)
        self.undo_btn.pack(side="left", padx=4)
        self.redo_btn = tk.Button(actions, text="Redo", command=self.redo, state="disabled", bg="#ffffff", fg="#141619", relief="flat", padx=12, pady=6)
        self.redo_btn.pack(side="left", padx=4)
        tk.Button(actions, text="Clear Done", command=self._clear_done, bg="#ffffff", fg="#141619", relief="flat", padx=12, pady=6).pack(side="left", padx=4)

        body = tk.Frame(self, bg="#f4f5f7", padx=24)
        body.pack(fill="both", expand=True, pady=(0, 20))

        # Left Rail (Summary + Composer)
        left = tk.Frame(body, bg="#f4f5f7", width=310)
        left.pack(side="left", fill="y", padx=(0, 18))
        left.pack_propagate(False)

        summary_card = tk.Frame(left, bg="#ffffff", padx=16, pady=16, highlightbackground="#e5e7eb", highlightthickness=1)
        summary_card.pack(fill="x", pady=(0, 14))
        self.progress_label = tk.Label(summary_card, text="0 of 0 done (0%)", font=("Segoe UI", 13, "bold"), bg="#ffffff", fg="#141619")
        self.progress_label.pack(anchor="w")
        self.active_label = tk.Label(summary_card, text="0 active tasks", font=("Segoe UI", 9), bg="#ffffff", fg="#6b7280")
        self.active_label.pack(anchor="w", pady=(2, 0))

        composer = tk.Frame(left, bg="#ffffff", padx=16, pady=16, highlightbackground="#e5e7eb", highlightthickness=1)
        composer.pack(fill="x")
        tk.Label(composer, text="New Task", font=("Segoe UI", 12, "bold"), bg="#ffffff", fg="#141619").pack(anchor="w", pady=(0, 10))

        tk.Label(composer, text="Task Title *", font=("Segoe UI", 9, "bold"), bg="#ffffff", fg="#6b7280").pack(anchor="w")
        self.title_entry = tk.Entry(composer, font=("Segoe UI", 10), bg="#eef0f4", relief="flat")
        self.title_entry.pack(fill="x", ipady=6, pady=(3, 10))
        self.title_entry.bind("<Return>", lambda _: self._add_task())

        tk.Label(composer, text="Priority", font=("Segoe UI", 9, "bold"), bg="#ffffff", fg="#6b7280").pack(anchor="w")
        self.priority_cb = ttk.Combobox(composer, values=("high", "medium", "low"), state="readonly")
        self.priority_cb.set("medium")
        self.priority_cb.pack(fill="x", pady=(3, 10))

        tk.Label(composer, text="Category", font=("Segoe UI", 9, "bold"), bg="#ffffff", fg="#6b7280").pack(anchor="w")
        self.category_cb = ttk.Combobox(composer, values=CATEGORIES, state="readonly")
        self.category_cb.set("Work")
        self.category_cb.pack(fill="x", pady=(3, 10))

        tk.Label(composer, text="Due Date (YYYY-MM-DD)", font=("Segoe UI", 9, "bold"), bg="#ffffff", fg="#6b7280").pack(anchor="w")
        self.due_entry = tk.Entry(composer, font=("Segoe UI", 10), bg="#eef0f4", relief="flat")
        self.due_entry.pack(fill="x", ipady=6, pady=(3, 14))

        tk.Button(composer, text="+ Add Task", command=self._add_task, bg="#141619", fg="#ffffff", font=("Segoe UI", 10, "bold"), relief="flat", pady=8).pack(fill="x")

        # Right Area (Controls + Scrollable Task List)
        right = tk.Frame(body, bg="#f4f5f7")
        right.pack(side="left", fill="both", expand=True)

        controls = tk.Frame(right, bg="#f4f5f7")
        controls.pack(fill="x", pady=(0, 12))

        search_entry = tk.Entry(controls, textvariable=self.search_var, font=("Segoe UI", 10), bg="#ffffff", relief="flat")
        search_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.search_var.trace_add("write", lambda *_: self._refresh_list())

        sort_cb = ttk.Combobox(controls, textvariable=self.sort_mode, values=("smart", "newest", "due", "alpha"), state="readonly", width=10)
        sort_cb.pack(side="left", padx=(0, 8))
        sort_cb.bind("<<ComboboxSelected>>", lambda _: self._refresh_list())

        for key, label in (("all", "All"), ("active", "Active"), ("completed", "Done"), ("high", "Urgent")):
            tk.Button(
                controls, text=label, command=lambda k=key: self._set_filter(k),
                bg="#ffffff", fg="#141619", relief="flat", padx=10, pady=5
            ).pack(side="left", padx=2)

        canvas = tk.Canvas(right, bg="#f4f5f7", highlightthickness=0)
        scrollbar = ttk.Scrollbar(right, orient="vertical", command=canvas.yview)
        self.cards_frame = tk.Frame(canvas, bg="#f4f5f7")
        self.cards_frame.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _set_filter(self, key: str) -> None:
        self.current_filter.set(key)
        self._refresh_list()

    def _add_task(self) -> None:
        title = self.title_entry.get().strip()
        if not title:
            return
        due = self.due_entry.get().strip()
        if due:
            try:
                datetime.date.fromisoformat(due)
            except ValueError:
                messagebox.showerror("Invalid Date", "Please use YYYY-MM-DD format.")
                return
        self._push_history()
        self.tasks.insert(0, {
            "id": str(uuid.uuid4()),
            "title": title,
            "priority": self.priority_cb.get(),
            "category": self.category_cb.get(),
            "due": due,
            "done": False,
            "createdAt": int(datetime.datetime.now().timestamp() * 1000),
        })
        self._save_tasks()
        self.title_entry.delete(0, "end")
        self.due_entry.delete(0, "end")
        self._refresh_list()

    def _clear_done(self) -> None:
        if not any(t.get("done") for t in self.tasks):
            return
        self._push_history()
        self.tasks = [t for t in self.tasks if not t.get("done")]
        self._save_tasks()
        self._refresh_list()

    def _toggle_done(self, task_id: str) -> None:
        self._push_history()
        for t in self.tasks:
            if t["id"] == task_id:
                t["done"] = not t.get("done", False)
                break
        self._save_tasks()
        self._refresh_list()

    def _edit_task(self, task_id: str) -> None:
        for t in self.tasks:
            if t["id"] == task_id:
                new_title = simpledialog.askstring("Edit Task", "Task title:", initialvalue=t["title"], parent=self)
                if new_title and new_title.strip():
                    self._push_history()
                    t["title"] = new_title.strip()
                    self._save_tasks()
                    self._refresh_list()
                break

    def _delete_task(self, task_id: str) -> None:
        self._push_history()
        self.tasks = [t for t in self.tasks if t["id"] != task_id]
        self._save_tasks()
        self._refresh_list()

    def _refresh_list(self) -> None:
        total = len(self.tasks)
        done = sum(1 for t in self.tasks if t.get("done"))
        pct = round((done / total) * 100) if total else 0
        self.progress_label.config(text=f"{done} of {total} done ({pct}%)")
        self.active_label.config(text=f"{total - done} active task{'s' if total - done != 1 else ''}")

        for w in self.cards_frame.winfo_children():
            w.destroy()

        f = self.current_filter.get()
        q = self.search_var.get()
        items = []
        for t in self.tasks:
            if not self.fuzzy_match(t["title"], q):
                continue
            if f == "active" and t.get("done"):
                continue
            if f == "completed" and not t.get("done"):
                continue
            if f == "high" and t.get("priority") != "high":
                continue
            items.append((t, self.compute_smart_score(t)))

        mode = self.sort_mode.get()
        if mode == "smart":
            items.sort(key=lambda x: (-x[1], -x[0].get("createdAt", 0)))
        elif mode == "newest":
            items.sort(key=lambda x: -x[0].get("createdAt", 0))
        elif mode == "due":
            items.sort(key=lambda x: x[0].get("due") or "9999-12-31")
        else:
            items.sort(key=lambda x: x[0]["title"].lower())

        for t, score in items:
            is_done = t.get("done", False)
            card = tk.Frame(
                self.cards_frame,
                bg="#ffffff",
                padx=14,
                pady=12,
                highlightbackground="#10b981" if is_done else "#e5e7eb",
                highlightthickness=1,
            )
            card.pack(fill="x", pady=5)

            top = tk.Frame(card, bg="#ffffff")
            top.pack(fill="x")

            tick_btn = tk.Button(
                top,
                text="✓" if is_done else "○",
                command=lambda tid=t["id"]: self._toggle_done(tid),
                bg="#10b981" if is_done else "#eef0f4",
                fg="#ffffff" if is_done else "#6b7280",
                font=("Segoe UI", 11, "bold"),
                relief="flat",
                width=3,
            )
            tick_btn.pack(side="left", padx=(0, 10))

            tk.Label(top, text=t["title"], font=("Segoe UI", 11, "bold"), bg="#ffffff", fg="#141619").pack(side="left", fill="x")

            tk.Button(top, text="Delete", command=lambda tid=t["id"]: self._delete_task(tid), bg="#eef0f4", fg="#dc2626", relief="flat", padx=8).pack(side="right", padx=2)
            tk.Button(top, text="Edit", command=lambda tid=t["id"]: self._edit_task(tid), bg="#eef0f4", fg="#141619", relief="flat", padx=8).pack(side="right", padx=2)

            meta = f"{t['priority'].upper()}  •  {t['category']}"
            if is_done:
                meta += "  •  ✓ Done"
            else:
                meta += f"  •  Urgency {score}"
            if t.get("due"):
                meta += f"  •  Due {t['due']}"
            tk.Label(card, text=meta, font=("Segoe UI", 9), bg="#ffffff", fg="#059669" if is_done else "#6b7280").pack(anchor="w", pady=(6, 0))


if __name__ == "__main__":
    TasksApp().mainloop()
