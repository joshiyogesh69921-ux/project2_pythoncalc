"""
OMNICALC PRO — Multi-Feature Desktop Calculator Suite
Built with Python & Tkinter (no third-party packages required).

Features:
- Standard & Scientific calculators with full laptop keyboard support
- Expression preview bar + polished dark/light themes + hover effects
- Age, Date Difference, BMI, GST, Percentage calculators
- Unit converter (Length, Weight, Temperature)
- Offline Currency converter
- Session calculation history with copy/clear

Run:
    python OmniCalc-v2.py
"""

import ast
import math
import operator
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime


# ----------------------------- Safe calculator -----------------------------

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "log": math.log10, "ln": math.log, "exp": math.exp,
    "abs": abs, "round": round, "floor": math.floor, "ceil": math.ceil,
}
_CONSTANTS = {"pi": math.pi, "e": math.e}


def safe_calculate(expression):
    """Evaluate arithmetic expressions safely without using Python eval()."""
    expr = expression.strip()
    if not expr:
        return 0
    expr = expr.replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-")
    tree = ast.parse(expr, mode="eval")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("Power is too large.")
            return _BINARY_OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return _UNARY_OPERATORS[type(node.op)](visit(node.operand))
        if isinstance(node, ast.Name) and node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name not in _FUNCTIONS or node.keywords or len(node.args) not in (1, 2):
                raise ValueError("Unsupported function.")
            return _FUNCTIONS[name](*(visit(arg) for arg in node.args))
        raise ValueError("Invalid expression.")

    result = visit(tree)
    if isinstance(result, complex) or not math.isfinite(float(result)):
        raise ValueError("Result is not a finite real number.")
    return result


def pretty_number(value):
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return f"{value:.12g}"
    return str(value)


# --------------------------------- App -------------------------------------

class CalculatorSuite:
    def __init__(self, root):
        self.root = root
        self.root.title("OmniCalc Pro")
        self.root.geometry("1080x720")
        self.root.minsize(920, 640)

        self.history = []
        self.current_page = "Standard"
        self.dark = True
        self.last_was_result = False
        self.calc_var = tk.StringVar(value="0")
        self.expr_preview_var = tk.StringVar(value="")
        self.status = tk.StringVar(value="Ready  •  Keyboard enabled (0-9, +, -, *, /, Enter, Backspace, Esc)")

        self._build_style()
        self._build_layout()
        self.show_page("Standard")

        # Global key bindings so laptop keyboard works everywhere on calculator pages
        self.root.bind("<Key>", self.on_key)
        self.root.bind("<Return>", self.on_return)
        self.root.bind("<KP_Enter>", self.on_return)
        self.root.bind("<BackSpace>", self.on_backspace)
        self.root.bind("<Escape>", self.on_clear)
        self.root.bind("<Delete>", self.on_clear)

    def colors(self):
        if self.dark:
            return {
                "bg": "#0f172a",          # Deep slate background
                "panel": "#111827",       # Sidebar
                "card": "#1e293b",        # Elevated card
                "display": "#0b1220",     # Recessed display screen
                "text": "#f8fafc",
                "muted": "#94a3b8",
                "accent": "#3b82f6",      # Vibrant blue primary (=)
                "accent_hover": "#2563eb",
                "accent2": "#10b981",     # Emerald for results
                "num_btn": "#283548",     # Number buttons
                "num_hover": "#334155",
                "op_btn": "#1e3a5f",      # Operator buttons
                "op_hover": "#274c7c",
                "op_fg": "#93c5fd",
                "func_btn": "#334155",    # C / ⌫ / ± / sci buttons
                "func_hover": "#475569",
                "danger_btn": "#3f1f26",  # Clear button tint
                "danger_hover": "#5c2832",
                "danger_fg": "#fca5a5",
                "entry": "#0f172a",
                "border": "#334155",
                "nav_hover": "#1f2937",
            }
        return {
            "bg": "#f1f5f9",
            "panel": "#ffffff",
            "card": "#ffffff",
            "display": "#f8fafc",
            "text": "#0f172a",
            "muted": "#64748b",
            "accent": "#2563eb",
            "accent_hover": "#1d4ed8",
            "accent2": "#059669",
            "num_btn": "#f8fafc",
            "num_hover": "#e2e8f0",
            "op_btn": "#dbeafe",
            "op_hover": "#bfdbfe",
            "op_fg": "#1d4ed8",
            "func_btn": "#e2e8f0",
            "func_hover": "#cbd5e1",
            "danger_btn": "#fee2e2",
            "danger_hover": "#fecaca",
            "danger_fg": "#dc2626",
            "entry": "#f8fafc",
            "border": "#cbd5e1",
            "nav_hover": "#f1f5f9",
        }

    def _build_style(self):
        c = self.colors()
        self.root.configure(bg=c["bg"])
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TCombobox",
            fieldbackground=c["entry"],
            background=c["num_btn"],
            foreground=c["text"],
            arrowcolor=c["text"],
            bordercolor=c["border"],
            padding=6,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", c["entry"])],
            foreground=[("readonly", c["text"])],
        )

    def _bind_hover(self, widget, normal_bg, hover_bg):
        widget.bind("<Enter>", lambda _e: widget.configure(bg=hover_bg))
        widget.bind("<Leave>", lambda _e: widget.configure(bg=normal_bg))

    def _build_layout(self):
        c = self.colors()
        self.main = tk.Frame(self.root, bg=c["bg"])
        self.main.pack(fill="both", expand=True)

        # Sidebar
        self.sidebar = tk.Frame(self.main, bg=c["panel"], width=235,
                                highlightthickness=1, highlightbackground=c["border"])
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand_frame = tk.Frame(self.sidebar, bg=c["panel"])
        brand_frame.pack(fill="x", padx=22, pady=(24, 18))
        self.brand_title = tk.Label(
            brand_frame, text="OMNICALC", bg=c["panel"], fg=c["accent"],
            font=("Segoe UI", 18, "bold")
        )
        self.brand_title.pack(anchor="w")
        self.brand_sub = tk.Label(
            brand_frame, text="PRO CALCULATOR SUITE", bg=c["panel"], fg=c["muted"],
            font=("Segoe UI", 8, "bold")
        )
        self.brand_sub.pack(anchor="w", pady=(2, 0))

        self.nav_frame = tk.Frame(self.sidebar, bg=c["panel"])
        self.nav_frame.pack(fill="x", padx=12)

        self.pages = [
            ("Standard", "▦   Standard"),
            ("Scientific", "∑   Scientific"),
            ("Age", "◷   Age Calculator"),
            ("Date", "▣   Date Calculator"),
            ("BMI", "♥   BMI Calculator"),
            ("GST", "%   GST Calculator"),
            ("Percentage", "％   Percentage"),
            ("Converter", "⇄   Unit Converter"),
            ("Currency", "₹   Currency"),
            ("History", "◴   History"),
        ]
        self.nav_buttons = {}
        for key, label in self.pages:
            btn = tk.Button(
                self.nav_frame, text=label, anchor="w", relief="flat", bd=0,
                padx=14, pady=10, cursor="hand2", takefocus=0,
                font=("Segoe UI", 10, "bold"),
                command=lambda k=key: self.show_page(k)
            )
            btn.pack(fill="x", pady=2)
            self.nav_buttons[key] = btn

        self.theme_btn = tk.Button(
            self.sidebar, text="☀   Light Mode" if self.dark else "☾   Dark Mode",
            command=self.toggle_theme, relief="flat", bd=0, cursor="hand2",
            anchor="w", takefocus=0, font=("Segoe UI", 10, "bold"),
            padx=22, pady=14, bg=c["panel"], fg=c["text"],
            activebackground=c["nav_hover"], activeforeground=c["text"]
        )
        self.theme_btn.pack(side="bottom", fill="x")

        # Content area
        self.content = tk.Frame(self.main, bg=c["bg"])
        self.content.pack(side="left", fill="both", expand=True, padx=28, pady=22)

        self.header = tk.Frame(self.content, bg=c["bg"])
        self.header.pack(fill="x", pady=(0, 16))
        self.page_title = tk.Label(self.header, text="", bg=c["bg"], fg=c["text"],
                                   font=("Segoe UI", 22, "bold"))
        self.page_title.pack(side="left")
        self.page_subtitle = tk.Label(self.header, text="", bg=c["bg"], fg=c["muted"],
                                      font=("Segoe UI", 10))
        self.page_subtitle.pack(side="left", padx=14, pady=(8, 0))

        self.body = tk.Frame(self.content, bg=c["bg"])
        self.body.pack(fill="both", expand=True)

        self.status_bar = tk.Label(self.content, textvariable=self.status, anchor="w",
                                   bg=c["bg"], fg=c["muted"], font=("Segoe UI", 9))
        self.status_bar.pack(fill="x", pady=(10, 0))

    def _update_nav_colors(self):
        c = self.colors()
        for key, _label in self.pages:
            btn = self.nav_buttons[key]
            active = (key == self.current_page)
            bg = c["accent"] if active else c["panel"]
            fg = "#ffffff" if active else c["muted"]
            hover = c["accent_hover"] if active else c["nav_hover"]
            btn.configure(bg=bg, fg=fg, activebackground=hover, activeforeground="#ffffff" if active else c["text"])
            self._bind_hover(btn, bg, hover)

    def toggle_theme(self):
        self.dark = not self.dark
        c = self.colors()
        self._build_style()
        self.main.configure(bg=c["bg"])
        self.sidebar.configure(bg=c["panel"], highlightbackground=c["border"])
        self.brand_title.master.configure(bg=c["panel"])
        self.brand_title.configure(bg=c["panel"], fg=c["accent"])
        self.brand_sub.configure(bg=c["panel"], fg=c["muted"])
        self.nav_frame.configure(bg=c["panel"])
        self.content.configure(bg=c["bg"])
        self.header.configure(bg=c["bg"])
        self.body.configure(bg=c["bg"])
        self.page_title.configure(bg=c["bg"], fg=c["text"])
        self.page_subtitle.configure(bg=c["bg"], fg=c["muted"])
        self.status_bar.configure(bg=c["bg"], fg=c["muted"])
        self.theme_btn.configure(
            text="☀   Light Mode" if self.dark else "☾   Dark Mode",
            bg=c["panel"], fg=c["text"],
            activebackground=c["nav_hover"], activeforeground=c["text"]
        )
        self._bind_hover(self.theme_btn, c["panel"], c["nav_hover"])
        self.show_page(self.current_page)

    def clear_body(self):
        for child in self.body.winfo_children():
            child.destroy()

    def show_page(self, page):
        self.current_page = page
        self.clear_body()
        titles = {
            "Standard": ("Standard Calculator", "Fast everyday arithmetic with keyboard support"),
            "Scientific": ("Scientific Calculator", "Trigonometry, logarithms, powers and constants"),
            "Age": ("Age Calculator", "Calculate your exact age from date of birth"),
            "Date": ("Date Calculator", "Find the exact gap between two dates"),
            "BMI": ("BMI Calculator", "Estimate body mass index"),
            "GST": ("GST Calculator", "Add or remove GST quickly"),
            "Percentage": ("Percentage Calculator", "Calculate percentage values"),
            "Converter": ("Unit Converter", "Convert length, weight and temperature"),
            "Currency": ("Currency Converter", "Offline converter using a custom exchange rate"),
            "History": ("Calculation History", "Your recent calculations in this session"),
        }
        self.page_title.configure(text=titles[page][0])
        self.page_subtitle.configure(text=titles[page][1])
        self._update_nav_colors()
        getattr(self, "page_" + page.lower())()

        if page in ("Standard", "Scientific"):
            self.status.set("Keyboard enabled: 0-9, +, -, *, /, %, ^, ( ), Enter (=), Backspace, Esc (Clear)")
        else:
            self.status.set("Ready")

    def card(self, parent=None, padx=22, pady=20):
        c = self.colors()
        return tk.Frame(parent or self.body, bg=c["card"], padx=padx, pady=pady,
                        highlightthickness=1, highlightbackground=c["border"])

    def label(self, parent, text, size=10, bold=False, muted=False):
        c = self.colors()
        return tk.Label(parent, text=text, bg=c["card"],
                        fg=c["muted"] if muted else c["text"],
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def entry(self, parent, variable=None, width=26):
        c = self.colors()
        e = tk.Entry(parent, textvariable=variable, width=width, font=("Segoe UI", 12),
                     relief="flat", bd=0, bg=c["entry"], fg=c["text"],
                     insertbackground=c["text"], highlightthickness=1,
                     highlightbackground=c["border"], highlightcolor=c["accent"])
        e.pack(ipady=9, pady=(6, 14), anchor="w")
        return e

    def button(self, parent, text, command, role="num", font_size=12):
        """Styled button with hover effect. Roles: num, op, func, danger, primary."""
        c = self.colors()
        palette = {
            "primary": (c["accent"], "#ffffff", c["accent_hover"]),
            "op": (c["op_btn"], c["op_fg"], c["op_hover"]),
            "func": (c["func_btn"], c["text"], c["func_hover"]),
            "danger": (c["danger_btn"], c["danger_fg"], c["danger_hover"]),
            "num": (c["num_btn"], c["text"], c["num_hover"]),
        }
        bg, fg, hover = palette.get(role, palette["num"])
        btn = tk.Button(
            parent, text=text, command=command, cursor="hand2",
            relief="flat", bd=0, padx=14, pady=10, takefocus=0,
            bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
            font=("Segoe UI", font_size, "bold")
        )
        self._bind_hover(btn, bg, hover)
        return btn

    def result_label(self, parent, variable):
        c = self.colors()
        tk.Label(parent, textvariable=variable, bg=c["card"], fg=c["accent2"],
                 font=("Segoe UI", 15, "bold"), wraplength=680, justify="left").pack(anchor="w", pady=(16, 2))

    def add_history(self, title, result):
        stamp = datetime.now().strftime("%d-%m-%Y %H:%M")
        self.history.insert(0, f"{stamp}  |  {title} = {result}")
        self.history = self.history[:200]

    # -------------------------- Standard / Scientific -----------------------

    def _press_calc(self, value):
        current = self.calc_var.get()
        if value == "C":
            self.calc_var.set("0")
            self.expr_preview_var.set("")
            self.last_was_result = False
        elif value == "⌫":
            if self.last_was_result:
                self.calc_var.set("0")
                self.expr_preview_var.set("")
                self.last_was_result = False
            else:
                self.calc_var.set(current[:-1] if len(current) > 1 else "0")
        elif value == "±":
            if current.startswith("-"):
                self.calc_var.set(current[1:] or "0")
            elif current != "0":
                self.calc_var.set("-" + current)
        elif value == "=":
            self._evaluate_calc()
        else:
            is_operator = value in ("+", "-", "×", "÷", "*", "/", "%", "^")
            if self.last_was_result:
                if is_operator:
                    self.calc_var.set(current + value)
                else:
                    self.calc_var.set(value)
                self.last_was_result = False
            elif current == "0" and value not in (".", "+", "-", "×", "÷", "*", "/", "%", "^", ")"):
                self.calc_var.set(value)
            else:
                self.calc_var.set(current + value)

    def _evaluate_calc(self):
        expr = self.calc_var.get().strip()
        if not expr:
            return
        try:
            result = safe_calculate(expr)
            shown = pretty_number(result)
            self.expr_preview_var.set(f"{expr} =")
            self.add_history(expr, shown)
            self.calc_var.set(shown)
            self.last_was_result = True
            self.status.set("Calculation completed")
        except Exception as exc:
            self.status.set(f"Error: {exc}")
            messagebox.showerror("Calculation error", str(exc))

    def page_standard(self):
        self._calculator_ui(scientific=False)

    def page_scientific(self):
        self._calculator_ui(scientific=True)

    def _calculator_ui(self, scientific=False):
        c = self.colors()
        card = self.card(padx=20, pady=18)
        card.pack(fill="both", expand=True)

        # Recessed display container
        display_box = tk.Frame(card, bg=c["display"], padx=18, pady=14,
                               highlightthickness=1, highlightbackground=c["border"])
        display_box.pack(fill="x", pady=(0, 16))

        preview = tk.Label(display_box, textvariable=self.expr_preview_var,
                           anchor="e", bg=c["display"], fg=c["muted"],
                           font=("Segoe UI", 12))
        preview.pack(fill="x", pady=(0, 4))

        # Readonly entry prevents double-typing when using laptop keyboard!
        display = tk.Entry(display_box, textvariable=self.calc_var, justify="right",
                           font=("Segoe UI", 34, "bold"), relief="flat", bd=0,
                           state="readonly", readonlybackground=c["display"],
                           fg=c["text"], takefocus=0, cursor="arrow")
        display.pack(fill="x")

        if scientific:
            rows = [
                ["sin(", "cos(", "tan(", "sqrt(", "log("],
                ["asin(", "acos(", "atan(", "ln(", "exp("],
                ["pi", "e", "^", "(", ")"],
                ["7", "8", "9", "÷", "⌫"],
                ["4", "5", "6", "×", "C"],
                ["1", "2", "3", "-", "%"],
                ["0", ".", "00", "+", "="],
            ]
            btn_font = 12
        else:
            rows = [
                ["C", "⌫", "%", "÷"],
                ["7", "8", "9", "×"],
                ["4", "5", "6", "-"],
                ["1", "2", "3", "+"],
                ["±", "0", ".", "="],
            ]
            btn_font = 15

        grid = tk.Frame(card, bg=c["card"])
        grid.pack(fill="both", expand=True)

        for r, row in enumerate(rows):
            grid.grid_rowconfigure(r, weight=1)
            for col, val in enumerate(row):
                grid.grid_columnconfigure(col, weight=1)
                if val == "=":
                    role = "primary"
                elif val == "C":
                    role = "danger"
                elif val in ("+", "-", "×", "÷", "%", "^"):
                    role = "op"
                elif val in ("⌫", "±", "(", ")", "pi", "e") or val.endswith("("):
                    role = "func"
                else:
                    role = "num"

                btn = self.button(grid, val, lambda v=val: self._press_calc(v),
                                  role=role, font_size=btn_font)
                btn.grid(row=r, column=col, sticky="nsew", padx=4, pady=4)

        tk.Label(card,
                 text="Tip: Laptop keyboard works directly (0-9, +, -, *, /, %, ^, Enter, Backspace, Esc). Trig functions use radians.",
                 bg=c["card"], fg=c["muted"], font=("Segoe UI", 8)).pack(anchor="w", pady=(10, 0))

    # ------------------------- Keyboard handlers ----------------------------

    def _is_calc_page(self):
        return self.current_page in ("Standard", "Scientific")

    def on_return(self, _event):
        if self._is_calc_page():
            self._evaluate_calc()
            return "break"

    def on_backspace(self, _event):
        if self._is_calc_page():
            self._press_calc("⌫")
            return "break"

    def on_clear(self, _event):
        if self._is_calc_page():
            self._press_calc("C")
            return "break"

    def on_key(self, event):
        if not self._is_calc_page():
            return
        # Ignore modifier shortcuts like Ctrl+C
        if event.state & 0x4:
            return
        ch = event.char
        if not ch:
            return
        if ch == "=":
            self._evaluate_calc()
            return "break"
        if ch.lower() == "c":
            self._press_calc("C")
            return "break"
        if ch == "*":
            self._press_calc("×")
            return "break"
        if ch == "/":
            self._press_calc("÷")
            return "break"
        if ch in "0123456789.+-()%^":
            self._press_calc(ch)
            return "break"

    # -------------------------------- Age -----------------------------------

    def page_age(self):
        card = self.card()
        card.pack(fill="both", expand=True, anchor="n")
        self.label(card, "Date of birth (DD-MM-YYYY)", 11, True).pack(anchor="w")
        dob = tk.StringVar()
        self.entry(card, dob)
        self.label(card, "Calculate age on (DD-MM-YYYY) — leave blank for today", 11, True).pack(anchor="w")
        ondate = tk.StringVar()
        self.entry(card, ondate)
        result = tk.StringVar(value="Your age will appear here.")

        def calculate():
            try:
                born = datetime.strptime(dob.get().strip(), "%d-%m-%Y").date()
                end = datetime.strptime(ondate.get().strip(), "%d-%m-%Y").date() if ondate.get().strip() else date.today()
                if born > end:
                    raise ValueError("Date of birth cannot be after the calculation date.")
                years = end.year - born.year
                if (end.month, end.day) < (born.month, born.day):
                    years -= 1
                months = (end.year - born.year) * 12 + end.month - born.month
                if end.day < born.day:
                    months -= 1
                total_days = (end - born).days
                result.set(f"Age: {years} years\nCompleted months: {months}\nTotal days: {total_days:,}")
                self.add_history("Age calculation", result.get().replace("\n", ", "))
            except Exception as exc:
                messagebox.showerror("Invalid date", f"Enter dates in DD-MM-YYYY format.\n{exc}")

        self.button(card, "Calculate Age", calculate, role="primary", font_size=11).pack(anchor="w", pady=(4, 0))
        self.result_label(card, result)

    # -------------------------------- Date ----------------------------------

    def page_date(self):
        card = self.card()
        card.pack(fill="both", expand=True, anchor="n")
        self.label(card, "Start date (DD-MM-YYYY)", 11, True).pack(anchor="w")
        start = tk.StringVar()
        self.entry(card, start)
        self.label(card, "End date (DD-MM-YYYY)", 11, True).pack(anchor="w")
        end = tk.StringVar()
        self.entry(card, end)
        result = tk.StringVar(value="Date difference will appear here.")

        def calculate():
            try:
                d1 = datetime.strptime(start.get().strip(), "%d-%m-%Y").date()
                d2 = datetime.strptime(end.get().strip(), "%d-%m-%Y").date()
                days = abs((d2 - d1).days)
                result.set(f"Difference: {days:,} days\nApprox. weeks: {days // 7} weeks and {days % 7} days")
                self.add_history("Date difference", f"{days} days")
            except ValueError:
                messagebox.showerror("Invalid date", "Please enter both dates as DD-MM-YYYY.")

        self.button(card, "Calculate Difference", calculate, role="primary", font_size=11).pack(anchor="w", pady=(4, 0))
        self.result_label(card, result)

    # -------------------------------- BMI -----------------------------------

    def page_bmi(self):
        card = self.card()
        card.pack(fill="both", expand=True, anchor="n")
        self.label(card, "Weight (kg)", 11, True).pack(anchor="w")
        weight = tk.StringVar()
        self.entry(card, weight)
        self.label(card, "Height (cm)", 11, True).pack(anchor="w")
        height = tk.StringVar()
        self.entry(card, height)
        result = tk.StringVar(value="Enter your weight and height.")

        def calculate():
            try:
                w, h = float(weight.get()), float(height.get()) / 100
                if w <= 0 or h <= 0:
                    raise ValueError
                bmi = w / (h * h)
                category = ("Underweight" if bmi < 18.5 else "Normal range" if bmi < 25
                            else "Overweight" if bmi < 30 else "Obesity range")
                result.set(f"BMI: {bmi:.1f}\nCategory: {category}\nThis is a general screening estimate, not a diagnosis.")
                self.add_history("BMI", f"{bmi:.1f} ({category})")
            except Exception:
                messagebox.showerror("Invalid input", "Enter positive numbers for weight and height.")

        self.button(card, "Calculate BMI", calculate, role="primary", font_size=11).pack(anchor="w", pady=(4, 0))
        self.result_label(card, result)

    # -------------------------------- GST -----------------------------------

    def page_gst(self):
        card = self.card()
        card.pack(fill="both", expand=True, anchor="n")
        self.label(card, "Amount (₹)", 11, True).pack(anchor="w")
        amount = tk.StringVar()
        self.entry(card, amount)
        self.label(card, "GST rate (%)", 11, True).pack(anchor="w")
        rate = tk.StringVar(value="18")
        self.entry(card, rate)
        mode = tk.StringVar(value="Add GST")
        ttk.Combobox(card, textvariable=mode, values=["Add GST", "Remove GST"],
                     state="readonly", width=24).pack(anchor="w", pady=(0, 14), ipady=4)
        result = tk.StringVar(value="GST calculation will appear here.")

        def calculate():
            try:
                a, r = float(amount.get()), float(rate.get())
                if a < 0 or r < 0:
                    raise ValueError
                if mode.get() == "Add GST":
                    tax = a * r / 100
                    total = a + tax
                    base = a
                else:
                    base = a / (1 + r / 100)
                    tax = a - base
                    total = a
                result.set(f"Base amount: ₹{base:,.2f}\nGST amount: ₹{tax:,.2f}\nTotal: ₹{total:,.2f}")
                self.add_history("GST", f"Total ₹{total:,.2f}")
            except Exception:
                messagebox.showerror("Invalid input", "Enter valid non-negative amount and GST rate.")

        self.button(card, "Calculate GST", calculate, role="primary", font_size=11).pack(anchor="w", pady=(4, 0))
        self.result_label(card, result)

    # ------------------------------ Percentage ------------------------------

    def page_percentage(self):
        card = self.card()
        card.pack(fill="both", expand=True, anchor="n")
        self.label(card, "Percentage (%)", 11, True).pack(anchor="w")
        p = tk.StringVar(value="20")
        self.entry(card, p)
        self.label(card, "Of number", 11, True).pack(anchor="w")
        n = tk.StringVar(value="500")
        self.entry(card, n)
        result = tk.StringVar(value="Result will appear here.")

        def calculate():
            try:
                pv, nv = float(p.get()), float(n.get())
                ans = pv * nv / 100
                result.set(f"{pv:g}% of {nv:g} = {ans:,.4g}")
                self.add_history("Percentage", pretty_number(ans))
            except Exception:
                messagebox.showerror("Invalid input", "Enter valid numbers.")

        self.button(card, "Calculate", calculate, role="primary", font_size=11).pack(anchor="w", pady=(4, 0))
        self.result_label(card, result)

    # ------------------------------- Converter ------------------------------

    def page_converter(self):
        card = self.card()
        card.pack(fill="both", expand=True, anchor="n")
        self.label(card, "Category", 11, True).pack(anchor="w")
        category = tk.StringVar(value="Length")
        combo = ttk.Combobox(card, textvariable=category,
                             values=["Length", "Weight", "Temperature"], state="readonly", width=24)
        combo.pack(anchor="w", pady=(6, 14), ipady=4)
        self.label(card, "Value", 11, True).pack(anchor="w")
        value = tk.StringVar(value="1")
        self.entry(card, value)
        self.label(card, "From unit", 11, True).pack(anchor="w")
        from_unit = tk.StringVar()
        from_box = ttk.Combobox(card, textvariable=from_unit, state="readonly", width=24)
        from_box.pack(anchor="w", pady=(6, 14), ipady=4)
        self.label(card, "To unit", 11, True).pack(anchor="w")
        to_unit = tk.StringVar()
        to_box = ttk.Combobox(card, textvariable=to_unit, state="readonly", width=24)
        to_box.pack(anchor="w", pady=(6, 14), ipady=4)

        units = {
            "Length": {"Millimeter": 0.001, "Centimeter": 0.01, "Meter": 1, "Kilometer": 1000,
                       "Inch": 0.0254, "Foot": 0.3048, "Yard": 0.9144, "Mile": 1609.344},
            "Weight": {"Milligram": 0.000001, "Gram": 0.001, "Kilogram": 1, "Tonne": 1000,
                       "Ounce": 0.028349523125, "Pound": 0.45359237},
            "Temperature": {"Celsius": 1, "Fahrenheit": 1, "Kelvin": 1}
        }

        def update_units(*_):
            choices = list(units[category.get()])
            from_box["values"] = choices
            to_box["values"] = choices
            from_unit.set(choices[0])
            to_unit.set(choices[1] if len(choices) > 1 else choices[0])

        category.trace_add("write", update_units)
        update_units()

        result = tk.StringVar(value="Converted value will appear here.")

        def convert():
            try:
                x = float(value.get())
                cat, src, dst = category.get(), from_unit.get(), to_unit.get()
                if cat == "Temperature":
                    celsius = x if src == "Celsius" else (x - 32) * 5 / 9 if src == "Fahrenheit" else x - 273.15
                    ans = celsius if dst == "Celsius" else celsius * 9 / 5 + 32 if dst == "Fahrenheit" else celsius + 273.15
                else:
                    ans = x * units[cat][src] / units[cat][dst]
                result.set(f"{x:g} {src} = {ans:,.8g} {dst}")
                self.add_history("Unit conversion", result.get())
            except Exception:
                messagebox.showerror("Invalid input", "Please enter a valid number.")

        self.button(card, "Convert", convert, role="primary", font_size=11).pack(anchor="w", pady=(4, 0))
        self.result_label(card, result)

    # ------------------------------- Currency -------------------------------

    def page_currency(self):
        card = self.card()
        card.pack(fill="both", expand=True, anchor="n")
        self.label(card, "Amount", 11, True).pack(anchor="w")
        amount = tk.StringVar(value="1")
        self.entry(card, amount)
        self.label(card, "From currency", 11, True).pack(anchor="w")
        source = tk.StringVar(value="USD")
        ttk.Combobox(card, textvariable=source, values=["USD", "INR", "EUR", "GBP", "JPY", "AED"],
                     state="readonly", width=24).pack(anchor="w", pady=(6, 14), ipady=4)
        self.label(card, "To currency", 11, True).pack(anchor="w")
        target = tk.StringVar(value="INR")
        ttk.Combobox(card, textvariable=target, values=["USD", "INR", "EUR", "GBP", "JPY", "AED"],
                     state="readonly", width=24).pack(anchor="w", pady=(6, 14), ipady=4)
        self.label(card, "Exchange rate (1 source unit in target currency)", 10, True).pack(anchor="w")
        rate = tk.StringVar(value="84.00")
        self.entry(card, rate)
        result = tk.StringVar(value="Enter a current exchange rate to convert.")

        def convert():
            try:
                a, r = float(amount.get()), float(rate.get())
                if a < 0 or r <= 0:
                    raise ValueError
                ans = a * r
                result.set(f"{a:,.2f} {source.get()} = {ans:,.2f} {target.get()}\nRate: 1 {source.get()} = {r:g} {target.get()}")
                self.add_history("Currency conversion", result.get().replace("\n", " | "))
            except Exception:
                messagebox.showerror("Invalid input", "Enter a valid amount and a positive exchange rate.")

        self.button(card, "Convert Currency", convert, role="primary", font_size=11).pack(anchor="w", pady=(4, 0))
        self.result_label(card, result)
        self.label(card, "Note: exchange rate is manual; update it using a trusted current rate.", 9, muted=True).pack(anchor="w", pady=(12, 0))

    # -------------------------------- History -------------------------------

    def page_history(self):
        c = self.colors()
        card = self.card()
        card.pack(fill="both", expand=True)
        top = tk.Frame(card, bg=c["card"])
        top.pack(fill="x")
        self.label(top, "Recent calculations", 12, True).pack(side="left")

        list_frame = tk.Frame(card, bg=c["card"])
        list_frame.pack(fill="both", expand=True, pady=12)
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        box = tk.Listbox(
            list_frame, yscrollcommand=scrollbar.set, font=("Consolas", 10),
            relief="flat", bd=0, activestyle="none",
            bg=c["display"], fg=c["text"],
            selectbackground=c["accent"], selectforeground="#ffffff",
            highlightthickness=1, highlightbackground=c["border"]
        )
        box.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=box.yview)

        for item in self.history:
            box.insert("end", item)
        if not self.history:
            box.insert("end", "No calculations yet. Your results will appear here.")

        def clear():
            if messagebox.askyesno("Clear history", "Delete all calculations from this session?"):
                self.history.clear()
                box.delete(0, "end")
                box.insert("end", "History cleared.")

        self.button(top, "Clear History", clear, role="danger", font_size=10).pack(side="right")


def main():
    root = tk.Tk()
    CalculatorSuite(root)
    root.mainloop()


if __name__ == "__main__":
    main()

