"""
Medivest_Desktop.py
====================================================================
Replika Desktop (Python / Tkinter, OOP) dari aplikasi web MEDIVEST
(https://github.com/khairulihsanv/Medivest.git)

Mengikuti persis "VENTRILOC Analytics Console" design system milik
Medivest:
    - Canvas   : #efefef (Mist)
    - Card     : #ffffff (white), rounded-lg
    - Teks     : Ink #202020 (utama) / Muted #4d4d4d (sekunder)
    - Aksen    : Signal Orange #ff682c (dipakai secukupnya)
    - Tombol / Nav : bentuk pill (rounded-full)
    - Sidebar kiri 272px, logo kotak "M" oranye, nav aktif = pill ink

Fitur mengikuti 4 modul inti Medivest (Fase 1 / MVP):
    1. Autentikasi 4 role: Staf Admin, Tenaga Medis, Farmasi, Bidan
    2. SimoSoba   -> CRUD stok obat + status stok + Reorder Point (ROP)
    3. Pelaporan Penyakit -> input laporan kasus (NIK, wilayah, dst.)
    4. Imunisasi  -> jadwal & reminder (deep-link WhatsApp)
    5. Manajemen User (khusus Staf Admin)
    6. Dashboard Overview (KPI + bento grid, versi lokal/offline)

Semua data disimpan sebagai file JSON polos (tanpa database), persis
gaya proyek asli (Meditrack.py) supaya aplikasi berjalan mandiri.

Jalankan:  python Medivest_Desktop.py
====================================================================
"""

import hashlib
import json
import os
import webbrowser
from datetime import datetime, date

import tkinter as tk
from tkinter import ttk, messagebox

# ────────────────────────────────────────────────────────────────────────
#  LOKASI FILE & KONSTANTA DOMAIN
# ────────────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

JSON_FILES = {
    "users": "users.json",
    "obat": "obat.json",
    "pelaporan": "pelaporan.json",
    "imunisasi": "imunisasi.json",
}

ROLES = ["Staf Admin", "Tenaga Medis", "Farmasi", "Bidan"]

JENIS_OBAT = ["Tablet", "Vaksin", "Sirup", "Infus", "Kapsul", "Alkes"]
JENIS_PENYAKIT = ["Demam Berdarah Dengue", "ISPA", "Diare", "TBC",
                   "Malaria", "COVID-19", "Leptospirosis"]
WILAYAH_LIST = ["Mejayan", "Caruban", "Wungu", "Dolopo"]
TINGKAT_KEPARAHAN = ["Ringan", "Sedang", "Berat", "Kritis"]
JENIS_VAKSIN = ["BCG", "DPT-HB-Hib", "Campak-Rubella", "Polio", "Hepatitis B"]

# obat kategori -> penyakit yang berkorelasi (dipakai untuk Demand Alert)
DEMAND_LINK = {
    "Vaksin": "Campak-Rubella",
    "Tablet": "Demam Berdarah Dengue",
    "Sirup": "ISPA",
}

# menu sidebar: (key, label, roles yang boleh melihat; '*' = semua)
MENUS = [
    ("overview", "Overview", ["*"]),
    ("obat", "Stok Obat", ["Farmasi", "Staf Admin"]),
    ("pelaporan", "Pelaporan Penyakit", ["Tenaga Medis", "Staf Admin"]),
    ("imunisasi", "Imunisasi", ["Bidan", "Staf Admin"]),
    ("users", "Manajemen User", ["Staf Admin"]),
]


# ────────────────────────────────────────────────────────────────────────
#  DESIGN TOKENS ("VENTRILOC Analytics Console")
# ────────────────────────────────────────────────────────────────────────

class Theme:
    MIST = "#efefef"
    WHITE = "#ffffff"
    INK = "#202020"
    MUTED = "#4d4d4d"
    MUTED_SOFT = "#9a9a9a"
    SIGNAL = "#ff682c"
    SIGNAL_SOFT = "#fff0e9"

    RED = "#dc2626"
    RED_BG = "#fef2f2"
    AMBER = "#b45309"
    AMBER_BG = "#fffbeb"
    EMERALD = "#059669"
    EMERALD_BG = "#ecfdf5"
    BLUE = "#2563eb"
    BLUE_BG = "#eff6ff"

    F_DISPLAY = "Segoe UI"
    F_SANS = "Segoe UI"

    H1 = (F_DISPLAY, 19, "bold")
    H2 = (F_DISPLAY, 13, "bold")
    METRIC = (F_DISPLAY, 24, "bold")
    BODY = (F_SANS, 10)
    BODY_BOLD = (F_SANS, 10, "bold")
    SMALL = (F_SANS, 8, "bold")
    LABEL = (F_SANS, 8, "bold")


# ────────────────────────────────────────────────────────────────────────
#  LAPISAN DATA — repositori JSON generik + turunan per modul
# ────────────────────────────────────────────────────────────────────────

class JsonRepository:
    """Repositori generik: baca/tulis list-of-dict ke file JSON."""

    def __init__(self, filename: str):
        self.path = os.path.join(BASE_DIR, filename)

    def load(self) -> list:
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save(self, rows: list) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)

    def next_id(self, rows: list, key: str) -> int:
        return (max((row.get(key, 0) for row in rows), default=0)) + 1


def hash_password(plain: str) -> str:
    return hashlib.sha256(plain.encode("utf-8")).hexdigest()


class UserRepository(JsonRepository):
    def __init__(self):
        super().__init__(JSON_FILES["users"])

    def seed(self):
        rows = self.load()
        if not rows:
            rows = [{
                "id_user": 1, "username": "superadmin",
                "password": hash_password("password"),
                "nama_lengkap": "Super Admin", "role": "Staf Admin",
            }]
            self.save(rows)

    def authenticate(self, username: str, password: str):
        for u in self.load():
            if u["username"].lower() == username.strip().lower() and \
                    u["password"] == hash_password(password):
                return u
        return None

    def username_exists(self, username: str) -> bool:
        return any(u["username"].lower() == username.strip().lower() for u in self.load())

    def register(self, nama_lengkap, username, password, role):
        rows = self.load()
        rows.append({
            "id_user": self.next_id(rows, "id_user"),
            "username": username.strip(),
            "password": hash_password(password),
            "nama_lengkap": nama_lengkap.strip(),
            "role": role,
        })
        self.save(rows)

    def update(self, id_user, nama_lengkap, username, password, role):
        rows = self.load()
        for u in rows:
            if u["id_user"] == id_user:
                u["nama_lengkap"] = nama_lengkap.strip()
                u["username"] = username.strip()
                u["role"] = role
                if password:
                    u["password"] = hash_password(password)
        self.save(rows)

    def delete(self, id_user):
        rows = [u for u in self.load() if u["id_user"] != id_user]
        self.save(rows)


class ObatRepository(JsonRepository):
    def __init__(self):
        super().__init__(JSON_FILES["obat"])

    def seed(self):
        if not os.path.exists(self.path):
            self.save([])

    def add(self, jenis_obat, nama_obat, stok, harga_beli, tgl_kadaluarsa):
        rows = self.load()
        rows.append({
            "id_obat": self.next_id(rows, "id_obat"),
            "kode": f"OBT-{self.next_id(rows, 'id_obat'):04d}",
            "jenis_obat": jenis_obat,
            "nama_obat": nama_obat.strip(),
            "stok": int(stok),
            "harga_beli": int(harga_beli),
            "tgl_kadaluarsa": tgl_kadaluarsa,
        })
        self.save(rows)

    def delete(self, id_obat):
        rows = [o for o in self.load() if o["id_obat"] != id_obat]
        self.save(rows)

    @staticmethod
    def sisa_hari_kadaluarsa(obat) -> int:
        try:
            tgl = datetime.strptime(obat["tgl_kadaluarsa"], "%Y-%m-%d").date()
            return (tgl - date.today()).days
        except (ValueError, KeyError):
            return 9999

    @staticmethod
    def status_stok(obat) -> tuple:
        """Return (label, fg, bg) — Aman / Rendah / Kritis."""
        stok = obat.get("stok", 0)
        if stok < 20:
            return "Kritis", Theme.RED, Theme.RED_BG
        elif stok < 50:
            return "Rendah", Theme.AMBER, Theme.AMBER_BG
        return "Aman", Theme.EMERALD, Theme.EMERALD_BG


class PelaporanRepository(JsonRepository):
    def __init__(self):
        super().__init__(JSON_FILES["pelaporan"])

    def seed(self):
        if not os.path.exists(self.path):
            self.save([])

    def add(self, nama_pasien, nik, jenis_penyakit, tgl_diagnosis,
             wilayah, tingkat_keparahan, catatan_klinis):
        rows = self.load()
        rows.append({
            "id_laporan": self.next_id(rows, "id_laporan"),
            "nama_pasien": nama_pasien.strip(),
            "nik": nik.strip(),
            "jenis_penyakit": jenis_penyakit,
            "tgl_diagnosis": tgl_diagnosis,
            "wilayah": wilayah,
            "tingkat_keparahan": tingkat_keparahan,
            "catatan_klinis": catatan_klinis.strip(),
        })
        self.save(rows)

    def delete(self, id_laporan):
        rows = [r for r in self.load() if r["id_laporan"] != id_laporan]
        self.save(rows)

    def hitung_per_penyakit(self) -> dict:
        counts = {}
        for r in self.load():
            counts[r["jenis_penyakit"]] = counts.get(r["jenis_penyakit"], 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: -kv[1]))

    def hitung_per_wilayah(self) -> dict:
        counts = {}
        for r in self.load():
            counts[r["wilayah"]] = counts.get(r["wilayah"], 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: -kv[1]))


class ImunisasiRepository(JsonRepository):
    def __init__(self):
        super().__init__(JSON_FILES["imunisasi"])

    def seed(self):
        if not os.path.exists(self.path):
            self.save([])

    def add(self, nama_anak, usia_bulan, nama_orang_tua, no_hp,
             jenis_vaksin, dosis_ke, tgl_jadwal):
        rows = self.load()
        rows.append({
            "id_jadwal": self.next_id(rows, "id_jadwal"),
            "nama_anak": nama_anak.strip(),
            "usia_bulan": int(usia_bulan),
            "nama_orang_tua": nama_orang_tua.strip(),
            "no_hp": no_hp.strip(),
            "jenis_vaksin": jenis_vaksin,
            "dosis_ke": int(dosis_ke),
            "tgl_jadwal": tgl_jadwal,
            "sudah_reminder": False,
        })
        self.save(rows)

    def delete(self, id_jadwal):
        rows = [j for j in self.load() if j["id_jadwal"] != id_jadwal]
        self.save(rows)

    def tandai_reminder(self, id_jadwal):
        rows = self.load()
        for j in rows:
            if j["id_jadwal"] == id_jadwal:
                j["sudah_reminder"] = True
        self.save(rows)

    def jadwal_hari_ini(self):
        today = date.today().isoformat()
        return [j for j in self.load() if j.get("tgl_jadwal") == today]

    def belum_reminder(self):
        return [j for j in self.load() if not j.get("sudah_reminder")]


class SupplyEngine:
    """Analog dari 'Medivest Intelligent Supply Engine' (ROP sederhana)."""

    LEAD_TIME_DAYS = 7

    def __init__(self, obat_repo: ObatRepository, pelaporan_repo: PelaporanRepository):
        self.obat_repo = obat_repo
        self.pelaporan_repo = pelaporan_repo

    def analisis(self) -> dict:
        kasus = self.pelaporan_repo.hitung_per_penyakit()
        kasus_dbd = kasus.get("Demam Berdarah Dengue", 0)

        safety_stock = kasus_dbd * 10
        reorder_point = safety_stock + (kasus_dbd * self.LEAD_TIME_DAYS)

        stok_tablet = sum(o["stok"] for o in self.obat_repo.load()
                           if o["jenis_obat"] == "Tablet")
        perlu_order = kasus_dbd > 0 and stok_tablet < reorder_point

        tindakan = ("Segera lakukan pemesanan ulang (restock) untuk "
                    "mengantisipasi lonjakan kasus DBD.") if perlu_order else \
                   "Stok mencukupi, belum perlu tindakan darurat."

        return {
            "kasus_dbd": kasus_dbd,
            "safety_stock": safety_stock,
            "reorder_point": reorder_point,
            "perlu_order": perlu_order,
            "tindakan": tindakan,
        }

    def demand_alert(self, obat) -> bool:
        penyakit = DEMAND_LINK.get(obat["jenis_obat"])
        if not penyakit:
            return False
        kasus = self.pelaporan_repo.hitung_per_penyakit()
        return kasus.get(penyakit, 0) >= 3


class AppData:
    """Fasad tunggal ke semua repositori + seed data awal."""

    def __init__(self):
        self.users = UserRepository()
        self.obat = ObatRepository()
        self.pelaporan = PelaporanRepository()
        self.imunisasi = ImunisasiRepository()
        self.engine = SupplyEngine(self.obat, self.pelaporan)
        self._seed_all()

    def _seed_all(self):
        self.users.seed()
        self.obat.seed()
        self.pelaporan.seed()
        self.imunisasi.seed()


# ────────────────────────────────────────────────────────────────────────
#  KOMPONEN UI DASAR (rounded card, pill button, badge, dsb.)
# ────────────────────────────────────────────────────────────────────────

def _round_points(x1, y1, x2, y2, r):
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


class RoundedCard(tk.Frame):
    """Kartu putih rounded-lg di atas kanvas Mist, mengikuti Medivest."""

    def __init__(self, parent, radius=14, pad=18, card_bg=Theme.WHITE, **kw):
        outer_bg = kw.pop("bg", Theme.MIST)
        super().__init__(parent, bg=outer_bg, **kw)
        self.radius, self.pad, self.card_bg = radius, pad, card_bg
        self.canvas = tk.Canvas(self, highlightthickness=0, bg=outer_bg, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=card_bg)
        self._win = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.canvas.bind("<Configure>", self._redraw)

    def _redraw(self, event=None):
        w = max(self.canvas.winfo_width(), 10)
        h = max(self.canvas.winfo_height(), 10)
        self.canvas.delete("card_bg")
        pts = _round_points(1, 1, w - 1, h - 1, self.radius)
        self.canvas.create_polygon(pts, smooth=True, fill=self.card_bg,
                                    outline=self.card_bg, tags="card_bg")
        self.canvas.tag_lower("card_bg")
        self.canvas.coords(self._win, self.pad, self.pad)
        self.canvas.itemconfig(self._win, width=max(w - 2 * self.pad, 1),
                                height=max(h - 2 * self.pad, 1))


class PillButton(tk.Canvas):
    """Tombol bentuk pill (rounded-full), mengikuti gaya tombol Medivest."""

    def __init__(self, parent, text, command=None, bg=Theme.INK, fg=Theme.WHITE,
                 hover=None, width=160, height=38, font=Theme.BODY_BOLD, **kw):
        outer_bg = kw.pop("bg_outer", parent["bg"] if "bg" in parent.keys() else Theme.MIST)
        super().__init__(parent, width=width, height=height, highlightthickness=0,
                          bg=outer_bg, bd=0, cursor="hand2")
        self.command = command
        self.bg_color, self.fg_color = bg, fg
        self.hover_color = hover or bg
        self._draw(text, font)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", lambda e: self._recolor(self.hover_color))
        self.bind("<Leave>", lambda e: self._recolor(self.bg_color))

    def _draw(self, text, font):
        w, h = int(self["width"]), int(self["height"])
        pts = _round_points(0, 0, w, h, h / 2)
        self.pill = self.create_polygon(pts, smooth=True, fill=self.bg_color,
                                         outline=self.bg_color)
        self.label = self.create_text(w / 2, h / 2, text=text, fill=self.fg_color, font=font)

    def _recolor(self, color):
        self.itemconfig(self.pill, fill=color, outline=color)

    def _on_click(self, event):
        if self.command:
            self.command()

    def set_text(self, text):
        self.itemconfig(self.label, text=text)


def badge(parent, text, fg, bg, font=Theme.SMALL):
    lbl = tk.Label(parent, text=text, fg=fg, bg=bg, font=font, padx=10, pady=3)
    return lbl


# ────────────────────────────────────────────────────────────────────────
#  SIDEBAR
# ────────────────────────────────────────────────────────────────────────

class Sidebar(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=Theme.WHITE, width=272)
        self.app = app
        self.pack_propagate(False)
        self.nav_labels = {}
        self._build()

    def _build(self):
        # Logo
        logo_wrap = tk.Frame(self, bg=Theme.WHITE)
        logo_wrap.pack(fill="x", padx=20, pady=(22, 18))
        logo_box = tk.Label(logo_wrap, text="M", bg=Theme.SIGNAL, fg=Theme.WHITE,
                             font=(Theme.F_DISPLAY, 16, "bold"), width=3, height=1)
        logo_box.pack(side="left")
        text_wrap = tk.Frame(logo_wrap, bg=Theme.WHITE)
        text_wrap.pack(side="left", padx=(10, 0))
        tk.Label(text_wrap, text="Medivest", bg=Theme.WHITE, fg=Theme.INK,
                  font=(Theme.F_DISPLAY, 14, "bold")).pack(anchor="w")
        tk.Label(text_wrap, text="ANALYTICS CONSOLE", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=(Theme.F_SANS, 7, "bold")).pack(anchor="w")

        tk.Label(self, text="NAVIGASI", bg=Theme.WHITE, fg=Theme.MUTED_SOFT,
                  font=(Theme.F_SANS, 7, "bold")).pack(anchor="w", padx=24, pady=(6, 6))

        self.nav_frame = tk.Frame(self, bg=Theme.WHITE)
        self.nav_frame.pack(fill="x", padx=12)
        self._build_nav()

        # spacer (mengisi ruang kosong tengah supaya footer selalu menempel
        # persis di bagian PALING BAWAH sidebar, berapapun tinggi jendela)
        tk.Frame(self, bg=Theme.WHITE).pack(fill="both", expand=True)

        # ── FOOTER: profil user (nama + role) & tombol logout ─────────
        # Dibungkus panel abu (Mist) supaya jelas terpisah dari area
        # navigasi di atasnya -- persis pola "border-t + p-4" Medivest.
        footer = tk.Frame(self, bg=Theme.MIST)
        footer.pack(fill="x", side="bottom")

        tk.Frame(footer, bg="#e2e2e2", height=1).pack(fill="x")

        profile = tk.Frame(footer, bg=Theme.MIST)
        profile.pack(fill="x", padx=16, pady=(14, 10))

        user = self.app.current_user
        initial = (user["nama_lengkap"][:1] if user else "U").upper()
        avatar = tk.Label(profile, text=initial, bg=Theme.WHITE, fg=Theme.SIGNAL,
                           font=(Theme.F_SANS, 13, "bold"), width=3, height=1)
        avatar.grid(row=0, column=0, rowspan=2, sticky="nw")

        info = tk.Frame(profile, bg=Theme.MIST)
        info.grid(row=0, column=1, rowspan=2, sticky="w", padx=(10, 0))
        tk.Label(info, text=user["nama_lengkap"] if user else "-",
                 bg=Theme.MIST, fg=Theme.INK, font=(Theme.F_SANS, 10, "bold"),
                 anchor="w").pack(anchor="w")
        tk.Label(info, text=f"USERNAME: {user['username']}" if user else "-",
                 bg=Theme.MIST, fg=Theme.MUTED, font=(Theme.F_SANS, 7, "bold"),
                 anchor="w").pack(anchor="w", pady=(1, 0))
        role_badge = tk.Label(info, text=(user["role"] if user else "-").upper(),
                               bg=Theme.SIGNAL_SOFT, fg=Theme.SIGNAL,
                               font=(Theme.F_SANS, 7, "bold"), padx=8, pady=2)
        role_badge.pack(anchor="w", pady=(4, 0))
        profile.grid_columnconfigure(1, weight=1)

        # Tombol Logout -- pill penuh, jelas berlabel "Keluar" (bukan cuma ikon)
        logout_wrap = tk.Frame(footer, bg=Theme.MIST)
        logout_wrap.pack(fill="x", padx=16, pady=(0, 16))
        logout_btn = PillButton(logout_wrap, "\u23fb  Keluar (Logout)", command=self.app.logout,
                                 bg=Theme.WHITE, fg=Theme.SIGNAL, hover=Theme.SIGNAL_SOFT,
                                 width=240, height=36, font=(Theme.F_SANS, 9, "bold"))
        logout_btn.pack(fill="x")

    def _build_nav(self):
        for child in self.nav_frame.winfo_children():
            child.destroy()
        self.nav_labels = {}
        role = self.app.current_user["role"] if self.app.current_user else None
        for key, label, roles in MENUS:
            if "*" not in roles and role not in roles:
                continue
            row = tk.Frame(self.nav_frame, bg=Theme.WHITE, cursor="hand2")
            row.pack(fill="x", pady=2)
            lbl = tk.Label(row, text="  " + label, bg=Theme.WHITE, fg=Theme.MUTED,
                            font=Theme.BODY_BOLD, anchor="w", padx=12, pady=9)
            lbl.pack(fill="x")
            for widget in (row, lbl):
                widget.bind("<Button-1>", lambda e, k=key: self.app.show_page(k))
            self.nav_labels[key] = lbl
        self.refresh_active(self.app.active_page)

    def refresh_active(self, active_key):
        for key, lbl in self.nav_labels.items():
            if key == active_key:
                lbl.config(bg=Theme.INK, fg=Theme.WHITE)
            else:
                lbl.config(bg=Theme.WHITE, fg=Theme.MUTED)


# ────────────────────────────────────────────────────────────────────────
#  FORM HELPERS
# ────────────────────────────────────────────────────────────────────────

def labeled_entry(parent, label_text, row, col=0, show=None, colspan=1):
    wrap = tk.Frame(parent, bg=parent["bg"])
    wrap.grid(row=row, column=col, columnspan=colspan, sticky="ew", padx=6, pady=6)
    tk.Label(wrap, text=label_text.upper(), bg=parent["bg"], fg=Theme.MUTED,
              font=Theme.LABEL).pack(anchor="w")
    entry = tk.Entry(wrap, bg=Theme.MIST, fg=Theme.INK, relief="flat",
                      font=Theme.BODY, show=show, insertbackground=Theme.INK)
    entry.pack(fill="x", ipady=6, pady=(4, 0))
    return entry


def labeled_combo(parent, label_text, values, row, col=0, colspan=1):
    wrap = tk.Frame(parent, bg=parent["bg"])
    wrap.grid(row=row, column=col, columnspan=colspan, sticky="ew", padx=6, pady=6)
    tk.Label(wrap, text=label_text.upper(), bg=parent["bg"], fg=Theme.MUTED,
              font=Theme.LABEL).pack(anchor="w")
    combo = ttk.Combobox(wrap, values=values, state="readonly", font=Theme.BODY)
    combo.pack(fill="x", ipady=4, pady=(4, 0))
    if values:
        combo.current(0)
    return combo


def labeled_text(parent, label_text, row, col=0, colspan=1, height=3):
    wrap = tk.Frame(parent, bg=parent["bg"])
    wrap.grid(row=row, column=col, columnspan=colspan, sticky="ew", padx=6, pady=6)
    tk.Label(wrap, text=label_text.upper(), bg=parent["bg"], fg=Theme.MUTED,
              font=Theme.LABEL).pack(anchor="w")
    txt = tk.Text(wrap, bg=Theme.MIST, fg=Theme.INK, relief="flat", font=Theme.BODY,
                   height=height)
    txt.pack(fill="x", pady=(4, 0))
    return txt


def style_treeview():
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("Medivest.Treeview", background=Theme.WHITE, fieldbackground=Theme.WHITE,
                     foreground=Theme.INK, rowheight=32, borderwidth=0, font=Theme.BODY)
    style.configure("Medivest.Treeview.Heading", background=Theme.WHITE, foreground=Theme.MUTED,
                     font=Theme.LABEL, relief="flat", borderwidth=0)
    style.map("Medivest.Treeview", background=[("selected", Theme.SIGNAL_SOFT)],
              foreground=[("selected", Theme.INK)])


# ────────────────────────────────────────────────────────────────────────
#  AUTH PAGES — Login & Register (kartu putih di kanvas Mist)
# ────────────────────────────────────────────────────────────────────────

class LoginPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=Theme.MIST)
        self.app = app
        center = tk.Frame(self, bg=Theme.MIST)
        center.place(relx=0.5, rely=0.5, anchor="center")

        card = RoundedCard(center, radius=16, pad=36, card_bg=Theme.WHITE)
        card.config(width=430, height=460)
        card.pack_propagate(False)
        card.pack()
        body = card.body

        tk.Label(body, text="M", bg=Theme.SIGNAL, fg=Theme.WHITE,
                  font=(Theme.F_DISPLAY, 20, "bold"), width=3, height=1).pack(pady=(4, 14))
        tk.Label(body, text="Portal Tim Medis", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H1).pack()
        tk.Label(body, text="Masuk untuk mengelola logistik obat & pantauan wabah.",
                  bg=Theme.WHITE, fg=Theme.MUTED, font=Theme.BODY, wraplength=340,
                  justify="center").pack(pady=(4, 20))

        tk.Label(body, text="USERNAME", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=Theme.LABEL).pack(anchor="w")
        self.username = tk.Entry(body, bg=Theme.MIST, relief="flat", font=Theme.BODY)
        self.username.pack(fill="x", ipady=8, pady=(4, 12))

        tk.Label(body, text="PASSWORD", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=Theme.LABEL).pack(anchor="w")
        self.password = tk.Entry(body, bg=Theme.MIST, relief="flat", font=Theme.BODY, show="•")
        self.password.pack(fill="x", ipady=8, pady=(4, 20))
        self.password.bind("<Return>", lambda e: self.do_login())

        PillButton(body, "Masuk", command=self.do_login, bg=Theme.INK,
                   width=358, height=42).pack(pady=(0, 14))

        bottom = tk.Frame(body, bg=Theme.WHITE)
        bottom.pack()
        tk.Label(bottom, text="Belum punya akun?", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=Theme.BODY).pack(side="left")
        reg = tk.Label(bottom, text=" Daftar di sini", bg=Theme.WHITE, fg=Theme.SIGNAL,
                        font=Theme.BODY_BOLD, cursor="hand2")
        reg.pack(side="left")
        reg.bind("<Button-1>", lambda e: self.app.show_register())

    def do_login(self):
        user = self.app.data.users.authenticate(self.username.get(), self.password.get())
        if not user:
            messagebox.showerror("Login Gagal", "Username atau password salah.")
            return
        self.app.login(user)


class RegisterPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=Theme.MIST)
        self.app = app
        center = tk.Frame(self, bg=Theme.MIST)
        center.place(relx=0.5, rely=0.5, anchor="center")

        card = RoundedCard(center, radius=16, pad=36, card_bg=Theme.WHITE)
        card.config(width=430, height=560)
        card.pack_propagate(False)
        card.pack()
        body = card.body

        tk.Label(body, text="M", bg=Theme.SIGNAL, fg=Theme.WHITE,
                  font=(Theme.F_DISPLAY, 20, "bold"), width=3, height=1).pack(pady=(4, 14))
        tk.Label(body, text="Daftar Akun Staf", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H1).pack()
        tk.Label(body, text="Buat akun untuk mengakses Portal Tim Medis.",
                  bg=Theme.WHITE, fg=Theme.MUTED, font=Theme.BODY).pack(pady=(4, 16))

        def field(label):
            tk.Label(body, text=label.upper(), bg=Theme.WHITE, fg=Theme.MUTED,
                      font=Theme.LABEL).pack(anchor="w")
            e = tk.Entry(body, bg=Theme.MIST, relief="flat", font=Theme.BODY)
            e.pack(fill="x", ipady=7, pady=(4, 10))
            return e

        self.nama = field("Nama Lengkap")
        self.username = field("Username")
        tk.Label(body, text="PASSWORD", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=Theme.LABEL).pack(anchor="w")
        self.password = tk.Entry(body, bg=Theme.MIST, relief="flat", font=Theme.BODY, show="•")
        self.password.pack(fill="x", ipady=7, pady=(4, 10))

        tk.Label(body, text="ROLE", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=Theme.LABEL).pack(anchor="w")
        self.role = ttk.Combobox(body, values=ROLES, state="readonly", font=Theme.BODY)
        self.role.current(0)
        self.role.pack(fill="x", ipady=4, pady=(4, 18))

        PillButton(body, "Daftar", command=self.do_register, bg=Theme.INK,
                   width=358, height=42).pack(pady=(0, 12))

        back = tk.Label(body, text="← Kembali ke Login", bg=Theme.WHITE, fg=Theme.SIGNAL,
                         font=Theme.BODY_BOLD, cursor="hand2")
        back.pack()
        back.bind("<Button-1>", lambda e: self.app.show_login())

    def do_register(self):
        nama, username, pw, role = (self.nama.get(), self.username.get(),
                                     self.password.get(), self.role.get())
        if not nama.strip() or not username.strip() or not pw:
            messagebox.showwarning("Data Belum Lengkap", "Mohon lengkapi semua kolom.")
            return
        if self.app.data.users.username_exists(username):
            messagebox.showerror("Gagal", "Username sudah digunakan.")
            return
        self.app.data.users.register(nama, username, pw, role)
        messagebox.showinfo("Berhasil", "Akun berhasil dibuat. Silakan login.")
        self.app.show_login()


# ────────────────────────────────────────────────────────────────────────
#  DASHBOARD SHELL — page dasar dengan header + area konten scrollable
# ────────────────────────────────────────────────────────────────────────

class DashboardPage(tk.Frame):
    """Frame dasar untuk halaman di dalam shell (sidebar + content)."""

    def __init__(self, parent, app, title, subtitle):
        super().__init__(parent, bg=Theme.MIST)
        self.app = app

        header = tk.Frame(self, bg=Theme.MIST)
        header.pack(fill="x", padx=32, pady=(28, 6))
        tk.Label(header, text=title, bg=Theme.MIST, fg=Theme.INK, font=Theme.H1).pack(anchor="w")
        tk.Label(header, text=subtitle, bg=Theme.MIST, fg=Theme.MUTED,
                  font=Theme.BODY).pack(anchor="w")
        self.header = header

        # scrollable content area
        canvas = tk.Canvas(self, bg=Theme.MIST, highlightthickness=0)
        vscroll = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.content = tk.Frame(canvas, bg=Theme.MIST)
        self.content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.content, anchor="nw", width=1)
        canvas.configure(yscrollcommand=vscroll.set)

        def _resize(event):
            canvas.itemconfig(canvas.find_all()[0], width=event.width)

        canvas.bind("<Configure>", _resize)
        canvas.pack(side="left", fill="both", expand=True, padx=(32, 0), pady=(6, 20))
        vscroll.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)


def kpi_card(parent, icon_bg, icon_fg, icon_char, tag_text, tag_fg, tag_bg,
             label, value, footnote):
    card = RoundedCard(parent, radius=12, pad=16, card_bg=Theme.WHITE)
    card.config(height=125)
    body = card.body

    top = tk.Frame(body, bg=Theme.WHITE)
    top.pack(fill="x")
    tk.Label(top, text=icon_char, bg=icon_bg, fg=icon_fg, font=(Theme.F_SANS, 12, "bold"),
              width=2, height=1).pack(side="left")
    badge(top, tag_text, tag_fg, tag_bg).pack(side="right")

    tk.Label(body, text=label, bg=Theme.WHITE, fg=Theme.MUTED, font=Theme.BODY_BOLD,
              anchor="w").pack(fill="x", pady=(10, 0))
    tk.Label(body, text=value, bg=Theme.WHITE, fg=Theme.INK, font=Theme.METRIC,
              anchor="w").pack(fill="x")
    tk.Label(body, text=footnote, bg=Theme.WHITE, fg=Theme.MUTED_SOFT, font=("Segoe UI", 8),
              anchor="w").pack(fill="x")
    return card


def mini_row(parent, left_text, right_text, right_fg, right_bg):
    row = tk.Frame(parent, bg=Theme.MIST)
    row.pack(fill="x", pady=3)
    tk.Label(row, text=left_text, bg=Theme.MIST, fg=Theme.INK, font=Theme.BODY_BOLD,
              anchor="w").pack(side="left", padx=10, pady=8)
    badge(row, right_text, right_fg, right_bg, font=("Segoe UI", 8, "bold")).pack(side="right", padx=10)


# ────────────────────────────────────────────────────────────────────────
#  OVERVIEW
# ────────────────────────────────────────────────────────────────────────

class OverviewPage(DashboardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app, "Dashboard Overview",
                          "Ringkasan status pemantauan dan pencegahan kesehatan terkini.")
        self.render()

    def render(self):
        for c in self.content.winfo_children():
            c.destroy()
        data = self.app.data
        obat_rows = data.obat.load()
        total_obat = len(obat_rows)
        stok_kritis = sum(1 for o in obat_rows if ObatRepository.status_stok(o)[0] == "Kritis")
        total_kasus = len(data.pelaporan.load())
        belum_reminder = len(data.imunisasi.belum_reminder())

        # KPI grid
        grid = tk.Frame(self.content, bg=Theme.MIST)
        grid.pack(fill="x", pady=(0, 14))
        for i in range(4):
            grid.grid_columnconfigure(i, weight=1, uniform="kpi")

        kpi_card(grid, Theme.RED_BG, Theme.RED, "!", "KRITIS", Theme.SIGNAL, Theme.SIGNAL_SOFT,
                 "Stok Kritis", str(stok_kritis), f"dari {total_obat} total item logistik"
                 ).grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        kpi_card(grid, Theme.AMBER_BG, Theme.AMBER, "~", "WASPADA", "#b45309", Theme.AMBER_BG,
                 "Kasus Terlaporkan", str(total_kasus), "kasus tercatat aktif"
                 ).grid(row=0, column=1, sticky="nsew", padx=6)
        kpi_card(grid, Theme.BLUE_BG, Theme.BLUE, "i", "ANTREAN", Theme.BLUE, Theme.BLUE_BG,
                 "Belum Di-Reminder", str(belum_reminder), "jadwal menunggu pengingat WA"
                 ).grid(row=0, column=2, sticky="nsew", padx=6)
        kpi_card(grid, Theme.EMERALD_BG, Theme.EMERALD, "●", "ONLINE", Theme.EMERALD, Theme.EMERALD_BG,
                 "Infrastruktur", "Local JSON", "Penyimpanan lokal desktop"
                 ).grid(row=0, column=3, sticky="nsew", padx=(6, 0))

        # Bento grid: top penyakit, top wilayah, stok kritis
        bento = tk.Frame(self.content, bg=Theme.MIST)
        bento.pack(fill="x", pady=(0, 14))
        for i in range(3):
            bento.grid_columnconfigure(i, weight=1, uniform="bento")

        c1 = RoundedCard(bento, radius=12, pad=16, card_bg=Theme.WHITE)
        c1.config(height=230)
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(c1.body, text="Penyakit Tertinggi", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H2).pack(anchor="w", pady=(0, 8))
        top_penyakit = data.pelaporan.hitung_per_penyakit()
        if top_penyakit:
            for nama, total in list(top_penyakit.items())[:5]:
                mini_row(c1.body, nama, f"{total} kasus", Theme.SIGNAL, Theme.SIGNAL_SOFT)
        else:
            tk.Label(c1.body, text="Belum ada data", bg=Theme.WHITE, fg=Theme.MUTED_SOFT,
                      font=Theme.BODY).pack(pady=20)

        c2 = RoundedCard(bento, radius=12, pad=16, card_bg=Theme.WHITE)
        c2.config(height=230)
        c2.grid(row=0, column=1, sticky="nsew", padx=6)
        tk.Label(c2.body, text="Wilayah Terdampak", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H2).pack(anchor="w", pady=(0, 8))
        top_wilayah = data.pelaporan.hitung_per_wilayah()
        if top_wilayah:
            for nama, total in list(top_wilayah.items())[:5]:
                mini_row(c2.body, nama, f"{total} laporan", Theme.BLUE, Theme.BLUE_BG)
        else:
            tk.Label(c2.body, text="Belum ada data", bg=Theme.WHITE, fg=Theme.MUTED_SOFT,
                      font=Theme.BODY).pack(pady=20)

        c3 = RoundedCard(bento, radius=12, pad=16, card_bg=Theme.WHITE)
        c3.config(height=230)
        c3.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        tk.Label(c3.body, text="Stok Paling Kritis", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H2).pack(anchor="w", pady=(0, 8))
        kritis_items = sorted([o for o in obat_rows if ObatRepository.status_stok(o)[0] != "Aman"],
                               key=lambda o: o["stok"])[:5]
        if kritis_items:
            for o in kritis_items:
                mini_row(c3.body, o["nama_obat"], f"{o['stok']} pcs", Theme.AMBER, Theme.AMBER_BG)
        else:
            tk.Label(c3.body, text="Belum ada data", bg=Theme.WHITE, fg=Theme.MUTED_SOFT,
                      font=Theme.BODY).pack(pady=20)

        # Jadwal imunisasi hari ini
        c4 = RoundedCard(self.content, radius=12, pad=18, card_bg=Theme.WHITE)
        c4.config(height=180)
        c4.pack(fill="x")
        head = tk.Frame(c4.body, bg=Theme.WHITE)
        head.pack(fill="x")
        tk.Label(head, text="Jadwal Imunisasi Hari Ini", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H2).pack(side="left")
        badge(head, date.today().strftime("%d %b %Y"), Theme.MUTED, Theme.MIST).pack(side="right")

        today_sched = data.imunisasi.jadwal_hari_ini()
        if today_sched:
            for j in today_sched[:5]:
                mini_row(c4.body, f"{j['nama_anak']}  ·  {j['jenis_vaksin']} (Dosis {j['dosis_ke']})",
                         f"{j['usia_bulan']} bln", Theme.MUTED, Theme.MIST)
        else:
            tk.Label(c4.body, text="Tidak ada jadwal imunisasi hari ini.", bg=Theme.WHITE,
                      fg=Theme.MUTED_SOFT, font=Theme.BODY).pack(pady=20)


# ────────────────────────────────────────────────────────────────────────
#  STOK OBAT (SimoSoba)
# ────────────────────────────────────────────────────────────────────────

class StokObatPage(DashboardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app, "Monitoring Stok Obat",
                          "Manajemen inventaris obat & alat kesehatan.")
        PillButton(self.header, "+  Tambah Stok", command=self.open_form,
                   bg=Theme.INK, width=160, height=36).place(relx=1.0, rely=0.15, anchor="ne")
        self.search_var = tk.StringVar()
        self.filter_var = tk.StringVar(value="Semua Status")
        self.render()

    def render(self):
        for c in self.content.winfo_children():
            c.destroy()
        data = self.app.data
        analisis = data.engine.analisis()

        # Intelligent Supply Engine box
        eng = RoundedCard(self.content, radius=12, pad=18, card_bg=Theme.WHITE)
        eng.config(height=110)
        eng.pack(fill="x", pady=(0, 10))
        tk.Label(eng.body, text="● MEDIVEST INTELLIGENT SUPPLY ENGINE", bg=Theme.WHITE,
                  fg=Theme.EMERALD, font=Theme.SMALL).pack(anchor="w", pady=(0, 8))
        cols = tk.Frame(eng.body, bg=Theme.WHITE)
        cols.pack(fill="x")
        for i in range(3):
            cols.grid_columnconfigure(i, weight=1)
        c1 = tk.Frame(cols, bg=Theme.WHITE)
        c1.grid(row=0, column=0, sticky="nw")
        tk.Label(c1, text="Data Feeding (Pelaporan)", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(c1, text=f"{analisis['kasus_dbd']} Kasus DBD", bg=Theme.WHITE, fg=Theme.SIGNAL,
                  font=Theme.H2).pack(anchor="w")

        c2 = tk.Frame(cols, bg=Theme.WHITE)
        c2.grid(row=0, column=1, sticky="nw")
        tk.Label(c2, text="Batas Aman Dinamis", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(c2, text=f"Safety Stock: {analisis['safety_stock']} pcs", bg=Theme.WHITE,
                  fg=Theme.INK, font=Theme.BODY_BOLD).pack(anchor="w")
        tk.Label(c2, text=f"ROP: {analisis['reorder_point']} pcs", bg=Theme.WHITE,
                  fg=Theme.MUTED, font=("Segoe UI", 8)).pack(anchor="w")

        c3 = tk.Frame(cols, bg=Theme.WHITE)
        c3.grid(row=0, column=2, sticky="nw")
        tk.Label(c3, text="Rekomendasi Aksi", bg=Theme.WHITE, fg=Theme.MUTED,
                  font=("Segoe UI", 8)).pack(anchor="w")
        rec_color = Theme.SIGNAL if analisis["perlu_order"] else Theme.EMERALD
        tk.Label(c3, text=analisis["tindakan"], bg=Theme.WHITE, fg=rec_color, wraplength=220,
                  font=("Segoe UI", 8, "bold"), justify="left").pack(anchor="w")

        # search + filter
        sf = RoundedCard(self.content, radius=10, pad=10, card_bg=Theme.WHITE)
        sf.config(height=54)
        sf.pack(fill="x", pady=(0, 10))
        sfrow = tk.Frame(sf.body, bg=Theme.WHITE)
        sfrow.pack(fill="both", expand=True)
        search_entry = tk.Entry(sfrow, textvariable=self.search_var, bg=Theme.MIST, relief="flat",
                                 font=Theme.BODY)
        search_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        search_entry.insert(0, "")
        search_entry.bind("<KeyRelease>", lambda e: self.refresh_table())
        filt = ttk.Combobox(sfrow, textvariable=self.filter_var,
                             values=["Semua Status", "Aman", "Rendah", "Kritis"],
                             state="readonly", width=14, font=Theme.BODY)
        filt.pack(side="left")
        filt.bind("<<ComboboxSelected>>", lambda e: self.refresh_table())

        # table
        table_card = RoundedCard(self.content, radius=12, pad=4, card_bg=Theme.WHITE)
        table_card.config(height=340)
        table_card.pack(fill="both", expand=True)

        style_treeview()
        cols = ("kode", "nama", "kategori", "stok", "status", "demand", "kadaluarsa")
        self.tree = ttk.Treeview(table_card.body, columns=cols, show="headings",
                                  style="Medivest.Treeview", height=9)
        headers = {"kode": "Kode", "nama": "Nama Barang", "kategori": "Kategori", "stok": "Stok",
                   "status": "Status", "demand": "Demand Alert", "kadaluarsa": "Kadaluarsa"}
        widths = {"kode": 80, "nama": 200, "kategori": 90, "stok": 60, "status": 80,
                  "demand": 110, "kadaluarsa": 110}
        for c in cols:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=widths[c], anchor="center" if c != "nama" else "w")
        self.tree.pack(fill="both", expand=True, side="left")
        vs = ttk.Scrollbar(table_card.body, orient="vertical", command=self.tree.yview)
        vs.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=vs.set)

        btn_row = tk.Frame(self.content, bg=Theme.MIST)
        btn_row.pack(fill="x", pady=(8, 0))
        PillButton(btn_row, "Hapus Terpilih", command=self.delete_selected, bg=Theme.WHITE,
                   fg=Theme.RED, hover=Theme.RED_BG, width=150, height=34).pack(side="left")

        self.refresh_table()

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        data = self.app.data
        keyword = self.search_var.get().lower().strip()
        status_filter = self.filter_var.get()
        for o in data.obat.load():
            if keyword and keyword not in o["nama_obat"].lower():
                continue
            label, fg, bg = ObatRepository.status_stok(o)
            if status_filter != "Semua Status" and status_filter != label:
                continue
            sisa = ObatRepository.sisa_hari_kadaluarsa(o)
            kadaluarsa = "Expired" if sisa < 0 else f"{sisa} hari"
            demand = "High Demand" if data.engine.demand_alert(o) else "Normal"
            self.tree.insert("", "end", iid=str(o["id_obat"]),
                              values=(o["kode"], o["nama_obat"], o["jenis_obat"], o["stok"],
                                      label, demand, kadaluarsa))

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih baris obat yang ingin dihapus.")
            return
        if messagebox.askyesno("Konfirmasi", "Hapus obat ini?"):
            self.app.data.obat.delete(int(sel[0]))
            self.refresh_table()
            self.app.refresh_current()

    def open_form(self):
        win = tk.Toplevel(self)
        win.title("Tambah Stok Baru")
        win.configure(bg=Theme.WHITE)
        win.geometry("420x460")
        win.grab_set()

        tk.Label(win, text="Tambah Stok Baru", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H1).pack(anchor="w", padx=24, pady=(20, 10))

        form = tk.Frame(win, bg=Theme.WHITE)
        form.pack(fill="both", expand=True, padx=18)
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        kategori = labeled_combo(form, "Kategori", JENIS_OBAT, 0, 0)
        nama = labeled_entry(form, "Nama Barang", 1, 0, colspan=2)
        stok = labeled_entry(form, "Jumlah", 2, 0)
        harga = labeled_entry(form, "Harga Beli (Rp)", 2, 1)
        tgl = labeled_entry(form, "Kadaluarsa (YYYY-MM-DD)", 3, 0, colspan=2)
        tgl.insert(0, date.today().isoformat())

        def submit():
            if not nama.get().strip() or not stok.get().strip() or not harga.get().strip():
                messagebox.showwarning("Data Belum Lengkap", "Mohon lengkapi semua kolom.")
                return
            try:
                int(stok.get()); int(harga.get())
                datetime.strptime(tgl.get(), "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Format Salah", "Periksa kembali angka / format tanggal.")
                return
            self.app.data.obat.add(kategori.get(), nama.get(), stok.get(), harga.get(), tgl.get())
            win.destroy()
            self.refresh_table()
            self.app.refresh_current()

        btn_row = tk.Frame(win, bg=Theme.WHITE)
        btn_row.pack(fill="x", padx=18, pady=18)
        PillButton(btn_row, "Simpan Stok", command=submit, bg=Theme.INK,
                   width=180, height=38).pack(side="left")
        PillButton(btn_row, "Batal", command=win.destroy, bg=Theme.MIST, fg=Theme.INK,
                   width=100, height=38).pack(side="left", padx=8)


# ────────────────────────────────────────────────────────────────────────
#  PELAPORAN PENYAKIT
# ────────────────────────────────────────────────────────────────────────

class PelaporanPage(DashboardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app, "Pelaporan Penyakit",
                          "Input dan pemantauan kasus penyakit di lapangan.")
        PillButton(self.header, "+  Laporan Baru", command=self.open_form,
                   bg=Theme.INK, width=170, height=36).place(relx=1.0, rely=0.15, anchor="ne")
        self.render()

    def render(self):
        for c in self.content.winfo_children():
            c.destroy()
        table_card = RoundedCard(self.content, radius=12, pad=4, card_bg=Theme.WHITE)
        table_card.config(height=460)
        table_card.pack(fill="both", expand=True)

        style_treeview()
        cols = ("nama", "nik", "penyakit", "tanggal", "wilayah", "keparahan")
        self.tree = ttk.Treeview(table_card.body, columns=cols, show="headings",
                                  style="Medivest.Treeview", height=12)
        headers = {"nama": "Nama Pasien", "nik": "NIK", "penyakit": "Jenis Penyakit",
                   "tanggal": "Tgl Diagnosis", "wilayah": "Wilayah", "keparahan": "Keparahan"}
        widths = {"nama": 150, "nik": 130, "penyakit": 170, "tanggal": 100, "wilayah": 100,
                  "keparahan": 90}
        for c in cols:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=widths[c], anchor="w" if c in ("nama", "penyakit") else "center")
        self.tree.pack(fill="both", expand=True, side="left")
        vs = ttk.Scrollbar(table_card.body, orient="vertical", command=self.tree.yview)
        vs.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=vs.set)

        btn_row = tk.Frame(self.content, bg=Theme.MIST)
        btn_row.pack(fill="x", pady=(8, 0))
        PillButton(btn_row, "Hapus Terpilih", command=self.delete_selected, bg=Theme.WHITE,
                   fg=Theme.RED, hover=Theme.RED_BG, width=150, height=34).pack(side="left")

        self.refresh_table()

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in self.app.data.pelaporan.load():
            self.tree.insert("", "end", iid=str(r["id_laporan"]),
                              values=(r["nama_pasien"], r["nik"], r["jenis_penyakit"],
                                      r["tgl_diagnosis"], r["wilayah"], r["tingkat_keparahan"]))

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih baris laporan yang ingin dihapus.")
            return
        if messagebox.askyesno("Konfirmasi", "Hapus laporan ini?"):
            self.app.data.pelaporan.delete(int(sel[0]))
            self.refresh_table()
            self.app.refresh_current()

    def open_form(self):
        win = tk.Toplevel(self)
        win.title("Laporan Kasus Baru")
        win.configure(bg=Theme.WHITE)
        win.geometry("460x620")
        win.grab_set()

        tk.Label(win, text="Laporan Kasus Baru", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H1).pack(anchor="w", padx=24, pady=(20, 10))

        form = tk.Frame(win, bg=Theme.WHITE)
        form.pack(fill="both", expand=True, padx=18)
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        nama = labeled_entry(form, "Nama Pasien", 0, 0, colspan=2)
        nik = labeled_entry(form, "NIK (16 digit)", 1, 0, colspan=2)
        penyakit = labeled_combo(form, "Jenis Penyakit", JENIS_PENYAKIT, 2, 0, colspan=2)
        tgl = labeled_entry(form, "Tgl Diagnosis (YYYY-MM-DD)", 3, 0)
        tgl.insert(0, date.today().isoformat())
        wilayah = labeled_combo(form, "Wilayah (Kecamatan)", WILAYAH_LIST, 3, 1)
        keparahan = labeled_combo(form, "Tingkat Keparahan", TINGKAT_KEPARAHAN, 4, 0, colspan=2)
        catatan = labeled_text(form, "Catatan Klinis (Opsional)", 5, 0, colspan=2)

        def submit():
            if not nama.get().strip() or not nik.get().strip():
                messagebox.showwarning("Data Belum Lengkap", "Nama pasien dan NIK wajib diisi.")
                return
            if len(nik.get().strip()) != 16 or not nik.get().strip().isdigit():
                messagebox.showerror("NIK Tidak Valid", "NIK harus terdiri dari 16 digit angka.")
                return
            try:
                datetime.strptime(tgl.get(), "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Format Salah", "Format tanggal harus YYYY-MM-DD.")
                return
            self.app.data.pelaporan.add(nama.get(), nik.get(), penyakit.get(), tgl.get(),
                                          wilayah.get(), keparahan.get(),
                                          catatan.get("1.0", "end"))
            win.destroy()
            self.refresh_table()
            self.app.refresh_current()

        btn_row = tk.Frame(win, bg=Theme.WHITE)
        btn_row.pack(fill="x", padx=18, pady=14)
        PillButton(btn_row, "Kirim Laporan", command=submit, bg=Theme.INK,
                   width=180, height=38).pack(side="left")
        PillButton(btn_row, "Batal", command=win.destroy, bg=Theme.MIST, fg=Theme.INK,
                   width=100, height=38).pack(side="left", padx=8)


# ────────────────────────────────────────────────────────────────────────
#  IMUNISASI
# ────────────────────────────────────────────────────────────────────────

class ImunisasiPage(DashboardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app, "Reminder Imunisasi",
                          "Jadwal & pengingat imunisasi anak (deep-link WhatsApp).")
        PillButton(self.header, "+  Jadwal Baru", command=self.open_form,
                   bg=Theme.INK, width=160, height=36).place(relx=1.0, rely=0.15, anchor="ne")
        self.render()

    def render(self):
        for c in self.content.winfo_children():
            c.destroy()
        table_card = RoundedCard(self.content, radius=12, pad=4, card_bg=Theme.WHITE)
        table_card.config(height=460)
        table_card.pack(fill="both", expand=True)

        style_treeview()
        cols = ("anak", "usia", "ortu", "hp", "vaksin", "dosis", "tanggal", "reminder")
        self.tree = ttk.Treeview(table_card.body, columns=cols, show="headings",
                                  style="Medivest.Treeview", height=11)
        headers = {"anak": "Nama Anak", "usia": "Usia (bln)", "ortu": "Orang Tua", "hp": "No HP",
                   "vaksin": "Vaksin", "dosis": "Dosis", "tanggal": "Jadwal", "reminder": "Reminder"}
        widths = {"anak": 120, "usia": 70, "ortu": 120, "hp": 100, "vaksin": 110, "dosis": 55,
                  "tanggal": 90, "reminder": 80}
        for c in cols:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=widths[c], anchor="w" if c in ("anak", "ortu") else "center")
        self.tree.pack(fill="both", expand=True, side="left")
        vs = ttk.Scrollbar(table_card.body, orient="vertical", command=self.tree.yview)
        vs.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=vs.set)

        btn_row = tk.Frame(self.content, bg=Theme.MIST)
        btn_row.pack(fill="x", pady=(8, 0))
        PillButton(btn_row, "Kirim Reminder WA", command=self.send_reminder, bg=Theme.SIGNAL,
                   width=170, height=34).pack(side="left")
        PillButton(btn_row, "Hapus Terpilih", command=self.delete_selected, bg=Theme.WHITE,
                   fg=Theme.RED, hover=Theme.RED_BG, width=150, height=34).pack(side="left", padx=8)

        self.refresh_table()

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for j in self.app.data.imunisasi.load():
            self.tree.insert("", "end", iid=str(j["id_jadwal"]),
                              values=(j["nama_anak"], j["usia_bulan"], j["nama_orang_tua"],
                                      j["no_hp"], j["jenis_vaksin"], j["dosis_ke"],
                                      j["tgl_jadwal"], "✓" if j.get("sudah_reminder") else "—"))

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih baris jadwal yang ingin dihapus.")
            return
        if messagebox.askyesno("Konfirmasi", "Hapus jadwal ini?"):
            self.app.data.imunisasi.delete(int(sel[0]))
            self.refresh_table()
            self.app.refresh_current()

    def send_reminder(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih jadwal yang ingin dikirimi reminder.")
            return
        id_jadwal = int(sel[0])
        rows = self.app.data.imunisasi.load()
        jadwal = next((j for j in rows if j["id_jadwal"] == id_jadwal), None)
        if not jadwal:
            return
        no_hp = "".join(ch for ch in jadwal["no_hp"] if ch.isdigit())
        if no_hp.startswith("0"):
            no_hp = "62" + no_hp[1:]
        pesan = (f"Halo {jadwal['nama_orang_tua']}, ini pengingat jadwal imunisasi "
                 f"{jadwal['jenis_vaksin']} (dosis ke-{jadwal['dosis_ke']}) untuk ananda "
                 f"{jadwal['nama_anak']} pada {jadwal['tgl_jadwal']}. Mohon datang ke "
                 f"fasilitas kesehatan terdekat. Terima kasih - Medivest")
        url = f"https://wa.me/{no_hp}?text={pesan}".replace(" ", "%20")
        webbrowser.open(url)
        self.app.data.imunisasi.tandai_reminder(id_jadwal)
        self.refresh_table()
        self.app.refresh_current()

    def open_form(self):
        win = tk.Toplevel(self)
        win.title("Jadwal Imunisasi Baru")
        win.configure(bg=Theme.WHITE)
        win.geometry("460x560")
        win.grab_set()

        tk.Label(win, text="Jadwal Imunisasi Baru", bg=Theme.WHITE, fg=Theme.INK,
                  font=Theme.H1).pack(anchor="w", padx=24, pady=(20, 10))

        form = tk.Frame(win, bg=Theme.WHITE)
        form.pack(fill="both", expand=True, padx=18)
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        anak = labeled_entry(form, "Nama Anak", 0, 0)
        usia = labeled_entry(form, "Usia (bulan)", 0, 1)
        ortu = labeled_entry(form, "Nama Orang Tua", 1, 0)
        hp = labeled_entry(form, "No HP (08xx...)", 1, 1)
        vaksin = labeled_combo(form, "Jenis Vaksin", JENIS_VAKSIN, 2, 0)
        dosis = labeled_entry(form, "Dosis Ke", 2, 1)
        tgl = labeled_entry(form, "Tgl Jadwal (YYYY-MM-DD)", 3, 0, colspan=2)
        tgl.insert(0, date.today().isoformat())

        def submit():
            if not anak.get().strip() or not ortu.get().strip() or not hp.get().strip():
                messagebox.showwarning("Data Belum Lengkap", "Mohon lengkapi semua kolom.")
                return
            try:
                int(usia.get()); int(dosis.get())
                datetime.strptime(tgl.get(), "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Format Salah", "Periksa kembali angka / format tanggal.")
                return
            self.app.data.imunisasi.add(anak.get(), usia.get(), ortu.get(), hp.get(),
                                          vaksin.get(), dosis.get(), tgl.get())
            win.destroy()
            self.refresh_table()
            self.app.refresh_current()

        btn_row = tk.Frame(win, bg=Theme.WHITE)
        btn_row.pack(fill="x", padx=18, pady=14)
        PillButton(btn_row, "Simpan Jadwal", command=submit, bg=Theme.INK,
                   width=180, height=38).pack(side="left")
        PillButton(btn_row, "Batal", command=win.destroy, bg=Theme.MIST, fg=Theme.INK,
                   width=100, height=38).pack(side="left", padx=8)


# ────────────────────────────────────────────────────────────────────────
#  MANAJEMEN USER (khusus Staf Admin)
# ────────────────────────────────────────────────────────────────────────

class UsersPage(DashboardPage):
    def __init__(self, parent, app):
        super().__init__(parent, app, "Manajemen User",
                          "Kelola akun staf & hak akses berbasis role.")
        PillButton(self.header, "+  Tambah User", command=self.open_form,
                   bg=Theme.INK, width=160, height=36).place(relx=1.0, rely=0.15, anchor="ne")
        self.render()

    def render(self):
        for c in self.content.winfo_children():
            c.destroy()
        table_card = RoundedCard(self.content, radius=12, pad=4, card_bg=Theme.WHITE)
        table_card.config(height=460)
        table_card.pack(fill="both", expand=True)

        style_treeview()
        cols = ("nama", "username", "role")
        self.tree = ttk.Treeview(table_card.body, columns=cols, show="headings",
                                  style="Medivest.Treeview", height=12)
        headers = {"nama": "Nama Lengkap", "username": "Username", "role": "Role"}
        widths = {"nama": 220, "username": 160, "role": 140}
        for c in cols:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=widths[c], anchor="w")
        self.tree.pack(fill="both", expand=True, side="left")
        vs = ttk.Scrollbar(table_card.body, orient="vertical", command=self.tree.yview)
        vs.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=vs.set)

        btn_row = tk.Frame(self.content, bg=Theme.MIST)
        btn_row.pack(fill="x", pady=(8, 0))
        PillButton(btn_row, "Edit Terpilih", command=self.open_edit, bg=Theme.WHITE,
                   fg=Theme.INK, hover=Theme.MIST, width=140, height=34).pack(side="left")
        PillButton(btn_row, "Hapus Terpilih", command=self.delete_selected, bg=Theme.WHITE,
                   fg=Theme.RED, hover=Theme.RED_BG, width=150, height=34).pack(side="left", padx=8)

        self.refresh_table()

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for u in self.app.data.users.load():
            self.tree.insert("", "end", iid=str(u["id_user"]),
                              values=(u["nama_lengkap"], u["username"], u["role"]))

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih user yang ingin dihapus.")
            return
        id_user = int(sel[0])
        if self.app.current_user and self.app.current_user["id_user"] == id_user:
            messagebox.showerror("Tidak Diizinkan", "Anda tidak dapat menghapus akun sendiri.")
            return
        if messagebox.askyesno("Konfirmasi", "Hapus user ini?"):
            self.app.data.users.delete(id_user)
            self.refresh_table()

    def open_form(self):
        self._form_dialog("Tambah User Baru")

    def open_edit(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Pilih user yang ingin diedit.")
            return
        id_user = int(sel[0])
        user = next((u for u in self.app.data.users.load() if u["id_user"] == id_user), None)
        if user:
            self._form_dialog("Edit User", user)

    def _form_dialog(self, title, user=None):
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg=Theme.WHITE)
        win.geometry("400x420")
        win.grab_set()

        tk.Label(win, text=title, bg=Theme.WHITE, fg=Theme.INK, font=Theme.H1).pack(
            anchor="w", padx=24, pady=(20, 10))

        form = tk.Frame(win, bg=Theme.WHITE)
        form.pack(fill="both", expand=True, padx=18)
        form.grid_columnconfigure(0, weight=1)

        nama = labeled_entry(form, "Nama Lengkap", 0, 0)
        username = labeled_entry(form, "Username", 1, 0)
        pw_label = "Password" if not user else "Password (kosongkan jika tidak diubah)"
        password = labeled_entry(form, pw_label, 2, 0, show="•")
        role = labeled_combo(form, "Role", ROLES, 3, 0)

        if user:
            nama.insert(0, user["nama_lengkap"])
            username.insert(0, user["username"])
            role.set(user["role"])

        def submit():
            if not nama.get().strip() or not username.get().strip():
                messagebox.showwarning("Data Belum Lengkap", "Nama dan username wajib diisi.")
                return
            if user is None:
                if not password.get():
                    messagebox.showwarning("Data Belum Lengkap", "Password wajib diisi.")
                    return
                if self.app.data.users.username_exists(username.get()):
                    messagebox.showerror("Gagal", "Username sudah digunakan.")
                    return
                self.app.data.users.register(nama.get(), username.get(), password.get(), role.get())
            else:
                self.app.data.users.update(user["id_user"], nama.get(), username.get(),
                                             password.get(), role.get())
            win.destroy()
            self.refresh_table()

        btn_row = tk.Frame(win, bg=Theme.WHITE)
        btn_row.pack(fill="x", padx=18, pady=14)
        PillButton(btn_row, "Simpan", command=submit, bg=Theme.INK,
                   width=150, height=38).pack(side="left")
        PillButton(btn_row, "Batal", command=win.destroy, bg=Theme.MIST, fg=Theme.INK,
                   width=100, height=38).pack(side="left", padx=8)


# ────────────────────────────────────────────────────────────────────────
#  APP — root controller (Tk root + navigasi antar frame)
# ────────────────────────────────────────────────────────────────────────

class MedivestApp(tk.Tk):
    PAGE_CLASSES = {
        "overview": OverviewPage,
        "obat": StokObatPage,
        "pelaporan": PelaporanPage,
        "imunisasi": ImunisasiPage,
        "users": UsersPage,
    }

    def __init__(self):
        super().__init__()
        self.title("Medivest — Analytics Console (Desktop)")
        self.geometry("1280x800")
        self.minsize(1100, 700)
        self.configure(bg=Theme.MIST)

        self.data = AppData()
        self.current_user = None
        self.active_page = "overview"

        self.sidebar = None
        self.shell = None
        self.pages = {}

        self.container = tk.Frame(self, bg=Theme.MIST)
        self.container.pack(fill="both", expand=True)

        self.show_login()

    # ── AUTH NAVIGATION ────────────────────────────────────────────
    def _clear_container(self):
        for w in self.container.winfo_children():
            w.destroy()

    def show_login(self):
        self._clear_container()
        LoginPage(self.container, self).pack(fill="both", expand=True)

    def show_register(self):
        self._clear_container()
        RegisterPage(self.container, self).pack(fill="both", expand=True)

    def login(self, user):
        self.current_user = user
        self.active_page = "overview"
        self._build_shell()

    def logout(self):
        self.current_user = None
        self.show_login()

    # ── DASHBOARD SHELL ─────────────────────────────────────────────
    def _build_shell(self):
        self._clear_container()
        self.shell = tk.Frame(self.container, bg=Theme.MIST)
        self.shell.pack(fill="both", expand=True)

        self.sidebar = Sidebar(self.shell, self)
        self.sidebar.pack(side="left", fill="y")

        self.page_area = tk.Frame(self.shell, bg=Theme.MIST)
        self.page_area.pack(side="left", fill="both", expand=True)

        self.pages = {}
        self.show_page(self.active_page)

    def show_page(self, key):
        allowed_keys = [k for k, _, roles in MENUS
                         if "*" in roles or (self.current_user and self.current_user["role"] in roles)]
        if key not in allowed_keys:
            key = "overview"
        self.active_page = key

        for w in self.page_area.winfo_children():
            w.destroy()

        page_cls = self.PAGE_CLASSES[key]
        page = page_cls(self.page_area, self)
        page.pack(fill="both", expand=True)
        self.pages = {key: page}

        if self.sidebar:
            self.sidebar.refresh_active(key)

    def refresh_current(self):
        """Panggil ulang render() halaman aktif (misalnya setelah data berubah)."""
        page = self.pages.get(self.active_page)
        if page and hasattr(page, "render"):
            page.render()


# ────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ────────────────────────────────────────────────────────────────────────

def main():
    app = MedivestApp()
    app.mainloop()


if __name__ == "__main__":
    main()
