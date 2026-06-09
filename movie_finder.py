"""
🎬 Vintage Movie Finder
Использует бесплатный TMDB API (themoviedb.org)
Для работы нужен бесплатный API ключ с https://www.themoviedb.org/settings/api
"""

import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request
import urllib.parse
import json
import webbrowser


# ─────────────────────────────────────────
#  TMDB API
# ─────────────────────────────────────────
TMDB_API_KEY = "ВСТАВЬТЕ_ВАШ_API_КЛЮЧ_ЗДЕСЬ"  # <- получить бесплатно на themoviedb.org
TMDB_BASE    = "https://api.themoviedb.org/3"

GENRE_MAP = {}   # id -> name, заполняется при старте

WATCH_SITES = [
    ("Kinopoisk",  "https://www.kinopoisk.ru/search/?text={}"),
    ("Rezka",      "https://rezka.ag/search/?do=search&subaction=search&q={}"),
    ("Filmix",     "https://filmix.ac/search?q={}"),
    ("HDrezka",    "https://hdrezka.ag/search/?do=search&subaction=search&q={}"),
]

# ─────────────────────────────────────────
#  Цветовая палитра: ретро-винтаж
# ─────────────────────────────────────────
COLORS = {
    "bg":          "#2C2416",   # тёмно-коричневый фон
    "panel":       "#3D3020",   # панель чуть светлее
    "card":        "#4A3B28",   # карточка
    "accent_rose": "#D4748C",   # винтажный розовый
    "accent_olive":"#7A8B5A",   # оливковый
    "gold":        "#C9A96E",   # золото (заголовки)
    "cream":       "#E8DFC8",   # кремовый текст
    "muted":       "#9C8E78",   # приглушённый текст
    "border":      "#6B5A3E",   # цвет рамок
    "entry_bg":    "#1E1810",   # фон поля ввода
    "hover":       "#B85E74",   # hover кнопки
    "tag_bg":      "#5A4530",   # фон тегов
}

FONT_TITLE  = ("Georgia", 22, "bold")
FONT_SUB    = ("Georgia", 11, "italic")
FONT_LABEL  = ("Georgia", 10, "bold")
FONT_BODY   = ("Georgia", 9)
FONT_SMALL  = ("Georgia", 8)
FONT_ENTRY  = ("Courier", 11)
FONT_BTN    = ("Georgia", 10, "bold")
FONT_CARD   = ("Georgia", 10, "bold")


def tmdb_get(path, params=None):
    """Выполнить GET-запрос к TMDB."""
    p = {"api_key": TMDB_API_KEY, "language": "ru-RU"}
    if params:
        p.update(params)
    url = f"{TMDB_BASE}{path}?" + urllib.parse.urlencode(p)
    try:
        with urllib.request.urlopen(url, timeout=8) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        raise RuntimeError(f"Ошибка запроса: {e}")


def load_genres():
    """Загрузить список жанров."""
    global GENRE_MAP
    try:
        data = tmdb_get("/genre/movie/list")
        GENRE_MAP = {g["id"]: g["name"] for g in data.get("genres", [])}
    except Exception:
        pass


def genres_str(ids):
    return ", ".join(GENRE_MAP.get(i, "") for i in ids if GENRE_MAP.get(i)) or "—"


def find_watch_links(title: str) -> list[tuple[str, str]]:
    """Вернуть список (сайт, url) для просмотра."""
    q = urllib.parse.quote_plus(title)
    return [(name, url.format(q)) for name, url in WATCH_SITES]


def search_by_title(query: str):
    """Поиск одного фильма по названию."""
    data = tmdb_get("/search/movie", {"query": query})
    results = data.get("results", [])
    if not results:
        return None
    m = results[0]
    return {
        "title":  m.get("title", "—"),
        "year":   (m.get("release_date") or "")[:4],
        "rating": m.get("vote_average", 0),
        "genres": genres_str(m.get("genre_ids", [])),
        "overview": m.get("overview", "Описание отсутствует."),
        "links":  find_watch_links(m.get("title", query)),
    }


def search_by_genre(genre_name: str, page=1):
    """Поиск фильмов по жанру."""
    genre_id = None
    gn = genre_name.strip().lower()
    for gid, gname in GENRE_MAP.items():
        if gn in gname.lower() or gname.lower() in gn:
            genre_id = gid
            break
    if genre_id is None:
        return None, "Жанр не найден. Попробуйте: боевик, комедия, драма, ужасы, мультфильм…"

    data = tmdb_get("/discover/movie", {
        "with_genres": genre_id,
        "sort_by": "popularity.desc",
        "page": page,
    })
    movies = []
    for m in data.get("results", [])[:8]:
        movies.append({
            "title":  m.get("title", "—"),
            "year":   (m.get("release_date") or "")[:4],
            "rating": round(m.get("vote_average", 0), 1),
            "links":  find_watch_links(m.get("title", "")),
        })
    return movies, None


# ─────────────────────────────────────────
#  GUI
# ─────────────────────────────────────────

class VintageMovieFinder(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🎬 Vintage Movie Finder")
        self.geometry("780x680")
        self.minsize(700, 560)
        self.configure(bg=COLORS["bg"])
        self.resizable(True, True)

        self._last_mode = None   # "title" | "genre"
        self._build_ui()
        self.after(200, self._init_genres)

    # ── построение интерфейса ──────────────

    def _build_ui(self):
        # ── заголовок
        hdr = tk.Frame(self, bg=COLORS["bg"], pady=18)
        hdr.pack(fill="x")

        tk.Label(hdr, text="✦  VINTAGE MOVIE FINDER  ✦",
                 font=FONT_TITLE, fg=COLORS["gold"], bg=COLORS["bg"]).pack()
        tk.Label(hdr, text="введите название фильма или жанр — найдём, где смотреть",
                 font=FONT_SUB, fg=COLORS["muted"], bg=COLORS["bg"]).pack(pady=(2, 0))

        # декоративная линия
        self._divider(self)

        # ── поисковая панель
        search_frame = tk.Frame(self, bg=COLORS["panel"], pady=16, padx=24)
        search_frame.pack(fill="x", padx=20, pady=(10, 0))

        tk.Label(search_frame, text="🔍  Фильм или жанр:",
                 font=FONT_LABEL, fg=COLORS["accent_rose"], bg=COLORS["panel"]).pack(anchor="w")

        row = tk.Frame(search_frame, bg=COLORS["panel"])
        row.pack(fill="x", pady=(6, 0))

        self.entry = tk.Entry(row, font=FONT_ENTRY,
                              bg=COLORS["entry_bg"], fg=COLORS["cream"],
                              insertbackground=COLORS["gold"],
                              relief="flat", bd=0, highlightthickness=2,
                              highlightcolor=COLORS["accent_rose"],
                              highlightbackground=COLORS["border"])
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))
        self.entry.bind("<Return>", lambda e: self._on_search())

        self.btn = tk.Button(row, text="НАЙТИ", font=FONT_BTN,
                             bg=COLORS["accent_rose"], fg=COLORS["bg"],
                             activebackground=COLORS["hover"],
                             activeforeground=COLORS["bg"],
                             relief="flat", bd=0, cursor="hand2",
                             padx=20, pady=8,
                             command=self._on_search)
        self.btn.pack(side="left")
        self.btn.bind("<Enter>", lambda e: self.btn.config(bg=COLORS["hover"]))
        self.btn.bind("<Leave>", lambda e: self.btn.config(bg=COLORS["accent_rose"]))

        # ── подсказка жанров
        tk.Label(search_frame,
                 text="Жанры: боевик · комедия · драма · ужасы · триллер · мультфильм · фантастика · мелодрама",
                 font=FONT_SMALL, fg=COLORS["muted"], bg=COLORS["panel"]).pack(anchor="w", pady=(8, 0))

        self._divider(self)

        # ── статус
        self.lbl_status = tk.Label(self, text="",
                                   font=("Georgia", 9, "italic"),
                                   fg=COLORS["muted"], bg=COLORS["bg"])
        self.lbl_status.pack(pady=(4, 0))

        # ── область результатов (прокручиваемая)
        outer = tk.Frame(self, bg=COLORS["bg"])
        outer.pack(fill="both", expand=True, padx=20, pady=10)

        canvas = tk.Canvas(outer, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self.results_frame = tk.Frame(canvas, bg=COLORS["bg"])
        self._canvas_window = canvas.create_window((0, 0), window=self.results_frame, anchor="nw")

        self.results_frame.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
            lambda e: canvas.itemconfig(self._canvas_window, width=e.width))

        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        # ── метки-заголовки результатов
        self.lbl_site_title  = tk.Label(self, text="", font=FONT_LABEL,
                                        fg=COLORS["accent_olive"], bg=COLORS["bg"])
        self.lbl_movie_title = tk.Label(self, text="", font=FONT_LABEL,
                                        fg=COLORS["accent_rose"],  bg=COLORS["bg"])

    def _divider(self, parent):
        line = tk.Frame(parent, height=1, bg=COLORS["border"])
        line.pack(fill="x", padx=20, pady=4)

    # ── инициализация жанров ──────────────

    def _init_genres(self):
        self._set_status("Загрузка данных…")
        if TMDB_API_KEY == "ВСТАВЬТЕ_ВАШ_API_КЛЮЧ_ЗДЕСЬ":
            self._set_status("⚠  Вставьте ваш бесплатный API ключ TMDB в переменную TMDB_API_KEY в коде")
            return
        try:
            load_genres()
            self._set_status("Готов к поиску ✦")
        except Exception as e:
            self._set_status(f"Ошибка загрузки жанров: {e}")

    # ── поиск ────────────────────────────

    def _on_search(self):
        query = self.entry.get().strip()
        if not query:
            messagebox.showwarning("Пустой запрос", "Введите название фильма или жанр.")
            return
        if TMDB_API_KEY == "ВСТАВЬТЕ_ВАШ_API_КЛЮЧ_ЗДЕСЬ":
            messagebox.showerror("API ключ не задан",
                "Получите бесплатный ключ на themoviedb.org\n"
                "и вставьте его в переменную TMDB_API_KEY в начале файла.")
            return

        self._clear_results()
        self._set_status("Ищу…")
        self.update()

        # определяем: жанр или название
        is_genre = self._is_genre_query(query)

        if is_genre:
            self._search_genre(query)
        else:
            self._search_title(query)

    def _is_genre_query(self, query: str) -> bool:
        """Проверить, похоже ли на жанр."""
        q = query.lower()
        for gname in GENRE_MAP.values():
            if q in gname.lower() or gname.lower() in q:
                return True
        known = ["боевик","комедия","драма","ужасы","триллер","мультфильм",
                 "фантастика","мелодрама","криминал","анимация","приключения",
                 "история","биография","музыкальный","вестерн","документальный",
                 "action","comedy","drama","horror","thriller","animation",
                 "romance","fantasy","sci-fi","western","documentary"]
        return any(k in q for k in known)

    # ── результат: по названию ────────────

    def _search_title(self, query):
        try:
            movie = search_by_title(query)
        except RuntimeError as e:
            self._set_status(str(e)); return

        if not movie:
            self._set_status(f'Фильм «{query}» не найден.')
            return

        self._last_mode = "title"
        self._set_status(f'Найден: {movie["title"]}')

        # Label 1 — сайты
        self.lbl_site_title.config(
            text="🌐  Где посмотреть:",
            font=("Georgia", 11, "bold"))
        self.lbl_site_title.pack_forget()  # перерисуем

        # карточка фильма
        self._movie_card(self.results_frame, movie, show_genres=True)

    # ── результат: по жанру ───────────────

    def _search_genre(self, query):
        try:
            movies, err = search_by_genre(query)
        except RuntimeError as e:
            self._set_status(str(e)); return

        if err:
            self._set_status(err); return

        self._last_mode = "genre"
        self._set_status(f'Найдено {len(movies)} фильмов по жанру «{query}»')

        # Label 2 — список фильмов
        hdr = tk.Label(self.results_frame,
                       text=f"🎭  Фильмы в жанре «{query.title()}»",
                       font=("Georgia", 12, "bold italic"),
                       fg=COLORS["accent_rose"], bg=COLORS["bg"])
        hdr.pack(anchor="w", pady=(8, 4))

        for m in movies:
            self._movie_card(self.results_frame, m, compact=True)

    # ── карточка фильма ───────────────────

    def _movie_card(self, parent, movie, show_genres=False, compact=False):
        card = tk.Frame(parent, bg=COLORS["card"],
                        highlightthickness=1,
                        highlightbackground=COLORS["border"])
        card.pack(fill="x", pady=5, padx=2, ipady=10, ipadx=14)

        # заголовок карточки
        title_row = tk.Frame(card, bg=COLORS["card"])
        title_row.pack(fill="x")

        year = f" ({movie['year']})" if movie.get("year") else ""
        rating = f"  ★ {movie['rating']}" if movie.get("rating") else ""

        tk.Label(title_row,
                 text=f"🎬  {movie['title']}{year}",
                 font=FONT_CARD, fg=COLORS["gold"], bg=COLORS["card"]).pack(side="left")

        if rating:
            tk.Label(title_row, text=rating,
                     font=("Georgia", 9, "italic"),
                     fg=COLORS["accent_olive"], bg=COLORS["card"]).pack(side="left", padx=6)

        if show_genres and movie.get("genres"):
            tk.Label(card, text=f"Жанры: {movie['genres']}",
                     font=FONT_SMALL, fg=COLORS["muted"], bg=COLORS["card"]).pack(anchor="w", pady=(2,0))

        if not compact and movie.get("overview"):
            overview = movie["overview"]
            if len(overview) > 200:
                overview = overview[:200] + "…"
            tk.Label(card, text=overview, font=FONT_SMALL,
                     fg=COLORS["cream"], bg=COLORS["card"],
                     wraplength=640, justify="left").pack(anchor="w", pady=(4, 6))

        # сайты
        tk.Label(card, text="Смотреть онлайн:",
                 font=("Georgia", 8, "bold italic"),
                 fg=COLORS["muted"], bg=COLORS["card"]).pack(anchor="w", pady=(6, 2))

        links_row = tk.Frame(card, bg=COLORS["card"])
        links_row.pack(anchor="w")

        for site_name, url in movie["links"]:
            btn = tk.Button(links_row, text=site_name,
                            font=("Georgia", 8, "bold"),
                            bg=COLORS["tag_bg"], fg=COLORS["accent_rose"],
                            activebackground=COLORS["accent_rose"],
                            activeforeground=COLORS["bg"],
                            relief="flat", bd=0, cursor="hand2",
                            padx=8, pady=3,
                            command=lambda u=url: webbrowser.open(u))
            btn.pack(side="left", padx=(0, 6))
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg=COLORS["accent_rose"], fg=COLORS["bg"]))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg=COLORS["tag_bg"], fg=COLORS["accent_rose"]))

    # ── вспомогательные ───────────────────

    def _clear_results(self):
        for w in self.results_frame.winfo_children():
            w.destroy()

    def _set_status(self, text):
        self.lbl_status.config(text=text)
        self.update_idletasks()


# ─────────────────────────────────────────
#  Точка входа
# ─────────────────────────────────────────
if __name__ == "__main__":
    app = VintageMovieFinder()
    app.mainloop()
