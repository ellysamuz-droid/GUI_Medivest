"""
Meditrack.py
============
Aplikasi desktop Meditrack (Tkinter) — SATU FILE, TANPA DATABASE.
Semua data disimpan sebagai file JSON terpisah per modul, di folder yang
sama dengan file ini:

    admin.json        -> data stok obat (dikelola modul Admin/Farmasi)
    antrean.json       -> antrean/jadwal kunjungan pasien
    chat.json           -> riwayat chat pasien <-> dokter (per id_dokter)
    dokter.json         -> direktori dokter (nama, spesialisasi, no_hp)
    rekam_medis.json   -> rekam medis / pelaporan penyakit pasien
    users.json          -> akun staf (login & register)

Jalankan:  python Meditrack.py
"""

import hashlib
import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import ttk

# ─────────────────────────────────────────────────────────────────────────
#  LOKASI FILE & KONSTANTA
# ─────────────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

JSON_FILES = {
    "admin": "admin.json",
    "antrean": "antrean.json",
    "chat": "chat.json",
    "dokter": "dokter.json",
    "rekam_medis": "rekam_medis.json",
    "users": "users.json",
}

ROLES = ["Staf Admin", "Tenaga Medis", "Farmasi", "Bidan"]
SPESIALISASI = ["Umum", "Anak", "Kandungan", "Gigi", "Penyakit Dalam", "Jantung"]


# ─────────────────────────────────────────────────────────────────────────
#  LAPISAN DATA (pengganti database.py) — baca/tulis JSON polos
# ─────────────────────────────────────────────────────────────────────────

def _path(name: str) -> str:
    return os.path.join(BASE_DIR, JSON_FILES[name])


def load_json(name: str) -> list:
    path = _path(name)
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_json(name: str, data: list) -> None:
    with open(_path(name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def next_id(rows: list, key: str) -> int:
    return (max((row.get(key, 0) for row in rows), default=0)) + 1


def hash_password(plain: str) -> str:
    return hashlib.sha256(plain.encode("utf-8")).hexdigest()


def seed_defaults() -> None:
    """Isi data awal supaya aplikasi langsung bisa dipakai (mirip database seeder)."""
    users = load_json("users")
    if not users:
        users = [{
            "id_user": 1, "username": "superadmin",
            "password": hash_password("password"),
            "nama_lengkap": "Super Admin", "role": "Staf Admin",
        }]
        save_json("users", users)

    dokter = load_json("dokter")
    if not dokter:
        dokter = [
            {"id_dokter": 1, "nama_dokter": "dr. Ayu Lestari", "spesialisasi": "Umum", "no_hp": "081200000001"},
            {"id_dokter": 2, "nama_dokter": "dr. Budi Santoso", "spesialisasi": "Anak", "no_hp": "081200000002"},
            {"id_dokter": 3, "nama_dokter": "dr. Citra Dewi", "spesialisasi": "Kandungan", "no_hp": "081200000003"},
        ]
        save_json("dokter", dokter)

    for name in ("admin", "antrean", "chat", "rekam_medis"):
        if not os.path.exists(_path(name)):
            save_json(name, [])


# ─────────────────────────────────────────────────────────────────────────
#  TEMA WARNA (oren-hitam, konsisten dengan versi web)
# ─────────────────────────────────────────────────────────────────────────

BG = "#f4f4f5"
SIDEBAR_BG = "#0a0a0a"
SIDEBAR_ACTIVE = "#f97316"
CARD_BG = "#ffffff"
PRIMARY = "#f97316"
PRIMARY_DARK = "#ea580c"
DANGER = "#dc2626"
TEXT_MAIN = "#18181b"
TEXT_MUTED = "#71717a"
BORDER = "#e4e4e7"

FONT_TITLE = ("Segoe UI", 20, "bold")
FONT_SUBTITLE = ("Segoe UI", 11)
FONT_BODY = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_LABEL = ("Segoe UI", 9, "bold")


def logo_badge(parent):
    return tk.Label(parent, text="M", font=("Segoe UI", 18, "bold"),
                     bg=PRIMARY, fg="white", width=2, height=1)


def styled_button(parent, text, command, primary=True, **kw):
    bg = PRIMARY if primary else "#e4e4e7"
    fg = "white" if primary else TEXT_MAIN
    active = PRIMARY_DARK if primary else "#d4d4d8"
    return tk.Button(parent, text=text, command=command, font=FONT_BOLD, bg=bg, fg=fg,
                      activebackground=active, activeforeground=fg, relief="flat",
                      cursor="hand2", **kw)


# ─────────────────────────────────────────────────────────────────────────
#  APLIKASI UTAMA — navigasi antar-halaman dengan show_frame()
# ─────────────────────────────────────────────────────────────────────────

class MeditrackApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Meditrack — Portal Tim Medis")
        self.geometry("1080x680")
        self.minsize(960, 620)
        self.configure(bg=BG)

        seed_defaults()

        self.current_user = None  # dict user yang sedang login

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=26, font=FONT_BODY)
        style.configure("Treeview.Heading", font=FONT_BOLD)
        style.map("Treeview", background=[("selected", PRIMARY)])

        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)

        self.frames = {}
        for Frame, name in (
            (LoginFrame, "login"),
            (RegisterFrame, "register"),
            (DashboardFrame, "dashboard"),
        ):
            frame = Frame(self.container, self)
            self.frames[name] = frame
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.show_frame("login")

    def show_frame(self, name: str):
        frame = self.frames[name]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.tkraise()

    def show_toast(self, message: str):
        toast = tk.Label(self, text=f"✅ {message}", font=FONT_BODY, bg=PRIMARY,
                          fg="white", padx=16, pady=8)
        toast.place(relx=0.5, rely=0.05, anchor="n")
        self.after(2200, toast.destroy)

    def logout(self):
        self.current_user = None
        self.show_frame("login")


# ─────────────────────────────────────────────────────────────────────────
#  LOGIN
# ─────────────────────────────────────────────────────────────────────────

class LoginFrame(tk.Frame):
    def __init__(self, parent, app: MeditrackApp):
        super().__init__(parent, bg=BG)
        self.app = app

        card = tk.Frame(self, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center", width=380, height=460)

        logo_badge(card).pack(pady=(32, 10))
        tk.Label(card, text="Portal Tim Medis", font=FONT_TITLE, bg=CARD_BG, fg=TEXT_MAIN).pack()
        tk.Label(card, text="Masuk untuk mengelola logistik obat\n& pantauan pasien.",
                 font=FONT_SUBTITLE, bg=CARD_BG, fg=TEXT_MUTED, justify="center").pack(pady=(4, 20))

        form = tk.Frame(card, bg=CARD_BG)
        form.pack(fill="x", padx=32)

        tk.Label(form, text="USERNAME", font=FONT_LABEL, bg=CARD_BG, fg=TEXT_MAIN,
                 anchor="w").pack(fill="x")
        self.username_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.username_var).pack(fill="x", pady=(2, 12))

        tk.Label(form, text="PASSWORD", font=FONT_LABEL, bg=CARD_BG, fg=TEXT_MAIN,
                 anchor="w").pack(fill="x")
        self.password_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.password_var, show="•").pack(fill="x", pady=(2, 4))

        self.error_label = tk.Label(form, text="", font=FONT_SMALL, bg=CARD_BG, fg=DANGER,
                                     wraplength=300, justify="left", anchor="w")
        self.error_label.pack(fill="x", pady=(2, 12))

        styled_button(form, "→]  Masuk ke Dashboard", self._do_login
                      ).pack(fill="x", ipady=8, pady=(0, 10))

        tk.Button(form, text="Belum punya akun? Daftar Akun Baru", font=FONT_SMALL,
                  bg=CARD_BG, fg=PRIMARY, relief="flat", cursor="hand2",
                  command=lambda: app.show_frame("register")).pack()

        self.bind_all("<Return>", lambda e: self._do_login())

        tk.Label(card, text="Akun contoh: superadmin / password", font=FONT_SMALL,
                 bg=CARD_BG, fg=TEXT_MUTED).pack(side="bottom", pady=(0, 4))
        tk.Label(card, text="© 2026 Meditrack — UNS PSDKU Madiun", font=FONT_SMALL,
                 bg=CARD_BG, fg=TEXT_MUTED).pack(side="bottom", pady=(0, 10))

    def on_show(self):
        self.error_label.config(text="")
        self.password_var.set("")

    def _do_login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if not username or not password:
            self.error_label.config(text="Username & password wajib diisi!")
            return
        users = load_json("users")
        user = next((u for u in users if u["username"] == username), None)
        if not user or user["password"] != hash_password(password):
            self.error_label.config(text="Username atau password salah!")
            return
        self.app.current_user = user
        self.username_var.set("")
        self.password_var.set("")
        self.app.show_frame("dashboard")


# ─────────────────────────────────────────────────────────────────────────
#  REGISTER
# ─────────────────────────────────────────────────────────────────────────

class RegisterFrame(tk.Frame):
    ROLE_PLACEHOLDER = "— Pilih Role —"

    def __init__(self, parent, app: MeditrackApp):
        super().__init__(parent, bg=BG)
        self.app = app

        card = tk.Frame(self, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center", width=400, height=560)

        logo_badge(card).pack(pady=(24, 10))
        tk.Label(card, text="Registrasi Akun Baru", font=FONT_TITLE, bg=CARD_BG,
                 fg=TEXT_MAIN).pack()
        tk.Label(card, text="Buat kredensial internal untuk klaster kesehatan.",
                 font=FONT_SUBTITLE, bg=CARD_BG, fg=TEXT_MUTED).pack(pady=(4, 18))

        form = tk.Frame(card, bg=CARD_BG)
        form.pack(fill="x", padx=32)

        self.nama_var = tk.StringVar()
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.role_var = tk.StringVar(value=self.ROLE_PLACEHOLDER)

        self._field(form, "Nama Lengkap & Gelar", self.nama_var)
        self._field(form, "Username", self.username_var)
        self._field(form, "Password (min. 6 karakter)", self.password_var, show="•")

        tk.Label(form, text="PERAN / ROLE", font=FONT_LABEL, bg=CARD_BG, fg=TEXT_MAIN,
                 anchor="w").pack(fill="x")
        ttk.Combobox(form, textvariable=self.role_var,
                     values=[self.ROLE_PLACEHOLDER] + ROLES, state="readonly"
                     ).pack(fill="x", pady=(2, 12))

        self.error_label = tk.Label(form, text="", font=FONT_SMALL, bg=CARD_BG, fg=DANGER,
                                     wraplength=320, justify="left", anchor="w")
        self.error_label.pack(fill="x", pady=(2, 12))

        styled_button(form, "Daftarkan Akun", self._do_register
                      ).pack(fill="x", ipady=8, pady=(0, 10))

        tk.Button(form, text="Sudah punya akun? Masuk Portal", font=FONT_SMALL, bg=CARD_BG,
                  fg=PRIMARY, relief="flat", cursor="hand2",
                  command=lambda: app.show_frame("login")).pack()

        tk.Label(card, text="© 2026 Meditrack — UNS PSDKU Madiun", font=FONT_SMALL,
                 bg=CARD_BG, fg=TEXT_MUTED).pack(side="bottom", pady=(0, 12))

    def _field(self, parent, label, var, show=None):
        tk.Label(parent, text=label.upper(), font=FONT_LABEL, bg=CARD_BG, fg=TEXT_MAIN,
                 anchor="w").pack(fill="x")
        kwargs = {"show": show} if show else {}
        ttk.Entry(parent, textvariable=var, **kwargs).pack(fill="x", pady=(2, 12))

    def on_show(self):
        self.error_label.config(text="")

    def _do_register(self):
        nama = self.nama_var.get().strip()
        username = self.username_var.get().strip()
        password = self.password_var.get()
        role = self.role_var.get()
        role = "" if role == self.ROLE_PLACEHOLDER else role

        if not nama or not username or not password or not role:
            self.error_label.config(text="Semua field wajib diisi!")
            return
        if len(password) < 6:
            self.error_label.config(text="Password minimal 6 karakter!")
            return

        users = load_json("users")
        if any(u["username"] == username for u in users):
            self.error_label.config(text="Username sudah digunakan oleh staf lain!")
            return

        users.append({
            "id_user": next_id(users, "id_user"),
            "username": username,
            "password": hash_password(password),
            "nama_lengkap": nama,
            "role": role,
        })
        save_json("users", users)

        self.error_label.config(text="")
        self.nama_var.set("")
        self.username_var.set("")
        self.password_var.set("")
        self.role_var.set(self.ROLE_PLACEHOLDER)
        self.app.show_toast("Akun berhasil dibuat! Silakan login.")
        self.app.show_frame("login")


# ─────────────────────────────────────────────────────────────────────────
#  DASHBOARD — sidebar + area konten yang berganti-ganti per modul
# ─────────────────────────────────────────────────────────────────────────

class DashboardFrame(tk.Frame):
    MENU = [
        ("ringkasan", "📊  Ringkasan", None),
        ("admin", "💊  Admin (Stok Obat)", ["Staf Admin", "Farmasi"]),
        ("antrean", "🗓️  Antrean Pasien", ["Staf Admin", "Tenaga Medis", "Bidan"]),
        ("chat", "💬  Chat Dokter", None),
        ("dokter", "🩺  Direktori Dokter", ["Staf Admin"]),
        ("rekam_medis", "📋  Rekam Medis", ["Staf Admin", "Tenaga Medis"]),
        ("users", "👥  Manajemen User", ["Staf Admin"]),
    ]

    def __init__(self, parent, app: MeditrackApp):
        super().__init__(parent, bg=BG)
        self.app = app
        self.menu_buttons = {}
        self.active_module = "ringkasan"

        sidebar = tk.Frame(self, bg=SIDEBAR_BG, width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=SIDEBAR_BG)
        brand.pack(pady=(24, 4))
        logo_badge(brand).pack(side="left", padx=(0, 8))
        wordmark = tk.Frame(brand, bg=SIDEBAR_BG)
        wordmark.pack(side="left")
        tk.Label(wordmark, text="Meditrack", font=("Segoe UI", 16, "bold"),
                 bg=SIDEBAR_BG, fg="white").pack(anchor="w")
        tk.Label(wordmark, text="Kesehatan Terpadu", font=FONT_SMALL,
                 bg=SIDEBAR_BG, fg="#a1a1aa").pack(anchor="w")
        tk.Frame(sidebar, bg=SIDEBAR_BG, height=16).pack()

        self.user_info_label = tk.Label(sidebar, text="", font=FONT_SMALL, bg=SIDEBAR_BG,
                                         fg="#e4e4e7", wraplength=200, justify="left")
        self.user_info_label.pack(pady=(0, 16), padx=16, anchor="w")

        self.menu_frame = tk.Frame(sidebar, bg=SIDEBAR_BG)
        self.menu_frame.pack(fill="x")

        tk.Frame(sidebar, bg=SIDEBAR_BG).pack(fill="both", expand=True)

        tk.Button(sidebar, text="🚪  Logout", font=FONT_BODY, bg="#27272a", fg="white",
                  relief="flat", activebackground=DANGER, activeforeground="white",
                  cursor="hand2", anchor="w", padx=16, command=self.app.logout
                  ).pack(fill="x", side="bottom", pady=16, padx=16, ipady=8)

        # Area konten
        self.content = tk.Frame(self, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)

        self.modules = {}  # dibangun sekali per-instance, isi ulang saat on_show

    # ---- navigasi internal dashboard --------------------------------
    def on_show(self):
        user = self.app.current_user
        self.user_info_label.config(text=f"{user['nama_lengkap']}\n({user['role']})")
        self._build_menu()
        self._open_module("ringkasan")

    def _build_menu(self):
        for w in self.menu_frame.winfo_children():
            w.destroy()
        self.menu_buttons.clear()
        role = self.app.current_user["role"]
        for key, label, allowed in self.MENU:
            if allowed is not None and role not in allowed:
                continue
            btn = tk.Button(self.menu_frame, text=label, font=FONT_BODY, bg=SIDEBAR_BG,
                             fg="#d4d4d8", relief="flat", anchor="w", padx=16, cursor="hand2",
                             activebackground=SIDEBAR_ACTIVE, activeforeground="white",
                             command=lambda k=key: self._open_module(k))
            btn.pack(fill="x", ipady=8)
            self.menu_buttons[key] = btn

    def _open_module(self, key: str):
        self.active_module = key
        for k, btn in self.menu_buttons.items():
            btn.configure(bg=SIDEBAR_ACTIVE if k == key else SIDEBAR_BG,
                          fg="white" if k == key else "#d4d4d8")

        for w in self.content.winfo_children():
            w.destroy()

        builders = {
            "ringkasan": self._build_ringkasan,
            "admin": self._build_admin,
            "antrean": self._build_antrean,
            "chat": self._build_chat,
            "dokter": self._build_dokter,
            "rekam_medis": self._build_rekam_medis,
            "users": self._build_users,
        }
        builders[key](self.content)

    # ---- helper umum: header + tabel + form tambah ------------------
    def _header(self, parent, title, subtitle):
        tk.Label(parent, text=title, font=FONT_TITLE, bg=BG, fg=TEXT_MAIN, anchor="w"
                  ).pack(fill="x", padx=28, pady=(24, 0))
        tk.Label(parent, text=subtitle, font=FONT_SUBTITLE, bg=BG, fg=TEXT_MUTED, anchor="w"
                  ).pack(fill="x", padx=28, pady=(0, 16))

    def _table(self, parent, columns, rows, height=12):
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 12))
        tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height)
        for col in columns:
            tree.heading(col, text=col.replace("_", " ").upper())
            tree.column(col, width=130, anchor="w")
        for row in rows:
            tree.insert("", "end", values=[row.get(c, "") for c in columns])
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        return tree

    # ---- RINGKASAN ----------------------------------------------------
    def _build_ringkasan(self, parent):
        self._header(parent, "Ringkasan", "Statistik singkat seluruh modul Meditrack.")
        stats = [
            ("💊", "Jenis Obat Tercatat", len(load_json("admin")), "#f97316"),
            ("🗓️", "Antrean Aktif", len(load_json("antrean")), "#0a0a0a"),
            ("🩺", "Dokter Terdaftar", len(load_json("dokter")), "#f97316"),
            ("📋", "Rekam Medis", len(load_json("rekam_medis")), "#0a0a0a"),
        ]
        grid = tk.Frame(parent, bg=BG)
        grid.pack(fill="x", padx=28)
        for i, (icon, label, value, color) in enumerate(stats):
            card = tk.Frame(grid, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
            card.grid(row=0, column=i, padx=8, sticky="nsew")
            grid.columnconfigure(i, weight=1)
            tk.Label(card, text=icon, font=("Segoe UI", 22), bg=CARD_BG).pack(pady=(16, 0))
            tk.Label(card, text=str(value), font=("Segoe UI", 22, "bold"), bg=CARD_BG,
                     fg=color).pack()
            tk.Label(card, text=label, font=FONT_SMALL, bg=CARD_BG, fg=TEXT_MUTED,
                     wraplength=140, justify="center").pack(pady=(0, 16), padx=8)

    # ---- ADMIN (stok obat) --------------------------------------------
    def _build_admin(self, parent):
        self._header(parent, "Admin — Stok Obat", "Data disimpan di admin.json")
        rows = load_json("admin")
        self._table(parent, ["nama_obat", "jenis_obat", "stok", "harga_beli", "tgl_kadaluarsa"], rows)

        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", padx=28, pady=(0, 20))
        vars_ = {k: tk.StringVar() for k in ("nama_obat", "jenis_obat", "stok", "harga_beli", "tgl_kadaluarsa")}
        for i, (key, ph) in enumerate([
            ("nama_obat", "Nama obat"), ("jenis_obat", "Jenis (Tablet/Sirup/dll)"),
            ("stok", "Stok"), ("harga_beli", "Harga beli"), ("tgl_kadaluarsa", "YYYY-MM-DD"),
        ]):
            e = ttk.Entry(form, textvariable=vars_[key], width=16)
            e.grid(row=0, column=i, padx=4)
            e.insert(0, "")
            e.configure(foreground=TEXT_MUTED)

        def submit():
            rows = load_json("admin")
            if not vars_["nama_obat"].get().strip():
                self.app.show_toast("Nama obat wajib diisi!")
                return
            rows.append({
                "id_obat": next_id(rows, "id_obat"),
                "nama_obat": vars_["nama_obat"].get().strip(),
                "jenis_obat": vars_["jenis_obat"].get().strip() or "-",
                "stok": vars_["stok"].get().strip() or "0",
                "harga_beli": vars_["harga_beli"].get().strip() or "0",
                "tgl_kadaluarsa": vars_["tgl_kadaluarsa"].get().strip() or "-",
            })
            save_json("admin", rows)
            self.app.show_toast("Data obat ditambahkan.")
            self._open_module("admin")

        styled_button(form, "+ Tambah", submit).grid(row=0, column=5, padx=8)

    # ---- ANTREAN --------------------------------------------------------
    def _build_antrean(self, parent):
        self._header(parent, "Antrean Pasien", "Data disimpan di antrean.json")
        rows = load_json("antrean")
        self._table(parent, ["nama_pasien", "dokter_tujuan", "tanggal", "jam", "status"], rows)

        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", padx=28, pady=(0, 20))

        nama_var = tk.StringVar()
        dokter_var = tk.StringVar()
        tanggal_var = tk.StringVar()
        jam_var = tk.StringVar()

        ttk.Entry(form, textvariable=nama_var, width=16).grid(row=0, column=0, padx=4)
        dokter_list = [d["nama_dokter"] for d in load_json("dokter")]
        ttk.Combobox(form, textvariable=dokter_var, values=dokter_list, state="readonly",
                     width=18).grid(row=0, column=1, padx=4)
        ttk.Entry(form, textvariable=tanggal_var, width=12).grid(row=0, column=2, padx=4)
        ttk.Entry(form, textvariable=jam_var, width=8).grid(row=0, column=3, padx=4)

        def submit():
            if not nama_var.get().strip() or not dokter_var.get():
                self.app.show_toast("Nama pasien & dokter wajib diisi!")
                return
            rows = load_json("antrean")
            rows.append({
                "id_antrean": next_id(rows, "id_antrean"),
                "nama_pasien": nama_var.get().strip(),
                "dokter_tujuan": dokter_var.get(),
                "tanggal": tanggal_var.get().strip() or datetime.now().strftime("%Y-%m-%d"),
                "jam": jam_var.get().strip() or "-",
                "status": "Menunggu",
            })
            save_json("antrean", rows)
            self.app.show_toast("Antrean ditambahkan.")
            self._open_module("antrean")

        styled_button(form, "+ Tambah", submit).grid(row=0, column=4, padx=8)

    # ---- CHAT (per dokter) ----------------------------------------------
    def _build_chat(self, parent):
        self._header(parent, "Chat Dokter", "Pilih dokter, riwayat tersimpan di chat.json")
        dokter_rows = load_json("dokter")

        top = tk.Frame(parent, bg=BG)
        top.pack(fill="x", padx=28)
        tk.Label(top, text="Pilih Dokter:", font=FONT_BOLD, bg=BG, fg=TEXT_MAIN).pack(side="left")
        dokter_var = tk.StringVar()
        combo = ttk.Combobox(top, textvariable=dokter_var, state="readonly", width=40,
                              values=[f'{d["nama_dokter"]} — {d["spesialisasi"]}' for d in dokter_rows])
        combo.pack(side="left", padx=8)
        if dokter_rows:
            combo.current(0)

        box = tk.Frame(parent, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        box.pack(fill="both", expand=True, padx=28, pady=12)
        chat_text = tk.Text(box, font=FONT_BODY, bg=CARD_BG, fg=TEXT_MAIN, wrap="word",
                             state="disabled", height=14)
        chat_text.pack(fill="both", expand=True, padx=10, pady=10)

        def selected_dokter_id():
            idx = combo.current()
            return dokter_rows[idx]["id_dokter"] if idx >= 0 else None

        def refresh():
            chat_text.configure(state="normal")
            chat_text.delete("1.0", "end")
            id_dokter = selected_dokter_id()
            for msg in load_json("chat"):
                if msg.get("id_dokter") == id_dokter:
                    chat_text.insert("end", f'[{msg["waktu"]}] {msg["sender"]}: {msg["pesan"]}\n')
            chat_text.configure(state="disabled")

        combo.bind("<<ComboboxSelected>>", lambda e: refresh())

        bottom = tk.Frame(parent, bg=BG)
        bottom.pack(fill="x", padx=28, pady=(0, 20))
        pesan_var = tk.StringVar()
        ttk.Entry(bottom, textvariable=pesan_var).pack(side="left", fill="x", expand=True, ipady=4)

        def send():
            id_dokter = selected_dokter_id()
            if id_dokter is None or not pesan_var.get().strip():
                return
            chats = load_json("chat")
            chats.append({
                "id_chat": next_id(chats, "id_chat"),
                "id_dokter": id_dokter,
                "sender": self.app.current_user["nama_lengkap"],
                "pesan": pesan_var.get().strip(),
                "waktu": datetime.now().strftime("%H:%M"),
            })
            save_json("chat", chats)
            pesan_var.set("")
            refresh()

        styled_button(bottom, "Kirim", send).pack(side="left", padx=(8, 0))
        refresh()

    # ---- DOKTER (direktori) ----------------------------------------------
    def _build_dokter(self, parent):
        self._header(parent, "Direktori Dokter", "Data disimpan di dokter.json")
        rows = load_json("dokter")
        self._table(parent, ["nama_dokter", "spesialisasi", "no_hp"], rows)

        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", padx=28, pady=(0, 20))
        nama_var = tk.StringVar()
        spes_var = tk.StringVar()
        hp_var = tk.StringVar()
        ttk.Entry(form, textvariable=nama_var, width=20).grid(row=0, column=0, padx=4)
        ttk.Combobox(form, textvariable=spes_var, values=SPESIALISASI, state="readonly",
                     width=16).grid(row=0, column=1, padx=4)
        ttk.Entry(form, textvariable=hp_var, width=16).grid(row=0, column=2, padx=4)

        def submit():
            if not nama_var.get().strip():
                self.app.show_toast("Nama dokter wajib diisi!")
                return
            rows = load_json("dokter")
            rows.append({
                "id_dokter": next_id(rows, "id_dokter"),
                "nama_dokter": nama_var.get().strip(),
                "spesialisasi": spes_var.get() or "Umum",
                "no_hp": hp_var.get().strip() or "-",
            })
            save_json("dokter", rows)
            self.app.show_toast("Dokter ditambahkan.")
            self._open_module("dokter")

        styled_button(form, "+ Tambah", submit).grid(row=0, column=3, padx=8)

    # ---- REKAM MEDIS ----------------------------------------------------
    def _build_rekam_medis(self, parent):
        self._header(parent, "Rekam Medis", "Data disimpan di rekam_medis.json")
        rows = load_json("rekam_medis")
        self._table(parent, ["nama_pasien", "nik", "diagnosis", "tanggal", "catatan"], rows)

        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", padx=28, pady=(0, 20))
        vars_ = {k: tk.StringVar() for k in ("nama_pasien", "nik", "diagnosis", "catatan")}
        ttk.Entry(form, textvariable=vars_["nama_pasien"], width=16).grid(row=0, column=0, padx=4)
        ttk.Entry(form, textvariable=vars_["nik"], width=16).grid(row=0, column=1, padx=4)
        ttk.Entry(form, textvariable=vars_["diagnosis"], width=16).grid(row=0, column=2, padx=4)
        ttk.Entry(form, textvariable=vars_["catatan"], width=20).grid(row=0, column=3, padx=4)

        def submit():
            if not vars_["nama_pasien"].get().strip():
                self.app.show_toast("Nama pasien wajib diisi!")
                return
            rows = load_json("rekam_medis")
            rows.append({
                "id_rm": next_id(rows, "id_rm"),
                "nama_pasien": vars_["nama_pasien"].get().strip(),
                "nik": vars_["nik"].get().strip() or "-",
                "diagnosis": vars_["diagnosis"].get().strip() or "-",
                "tanggal": datetime.now().strftime("%Y-%m-%d"),
                "catatan": vars_["catatan"].get().strip() or "-",
            })
            save_json("rekam_medis", rows)
            self.app.show_toast("Rekam medis ditambahkan.")
            self._open_module("rekam_medis")

        styled_button(form, "+ Tambah", submit).grid(row=0, column=4, padx=8)

    # ---- USERS (manajemen akun) -------------------------------------------
    def _build_users(self, parent):
        self._header(parent, "Manajemen User", "Data disimpan di users.json")
        rows = [{**u, "password": "••••••"} for u in load_json("users")]
        self._table(parent, ["username", "nama_lengkap", "role"], rows)


# ─────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = MeditrackApp()
    app.mainloop()
