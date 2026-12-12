import logging
from pathlib import Path
import tkinter as tk
from tkinter import ttk

import psycopg2

from partner_discount_service import get_all_partners_with_discounts
from practice_data import PartnerNotFound, get_partner
from practice_windows import (
    BACKGROUND, FONT, TEXT, MaterialWindow, PartnerEditWindow, PartnerHistoryWindow, show_error,
)


BORDER = "#909090"
SELECTED = "#3e6789"


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CRM: Реестр партнёров")
        self.geometry("920x640")
        self.minsize(720, 480)
        self.configure(background=BACKGROUND)
        self.logo_image = tk.PhotoImage(file=str(Path(__file__).parent / "resources" / "partner_logo.png"))
        self.logo_small = self.logo_image.subsample(14, 14)
        self.logo_icon = self.logo_image.subsample(32, 32)
        self.iconphoto(True, self.logo_icon)
        self.selected_id = None
        self.cards = {}
        self.partner_names = {}
        self.search = tk.StringVar(self)
        self.build_header()
        self.build_cards()
        self.load_partners()

    def build_header(self):
        header = tk.Frame(self, background=BACKGROUND, padx=24, pady=15)
        header.pack(fill="x")
        tk.Label(header, image=self.logo_small, background=BACKGROUND).pack(side="left")
        tk.Label(
            header, text="CRM: Реестр партнёров", font=("Arial", 18, "bold"),
            foreground=TEXT, background=BACKGROUND,
        ).pack(side="left", padx=14)
        ttk.Button(header, text="Расчёт материалов", command=lambda: MaterialWindow(self)).pack(side="right")

        tools = tk.Frame(self, background=BACKGROUND, padx=24)
        tools.pack(fill="x", pady=(0, 8))
        ttk.Button(tools, text="Добавить партнёра", command=self.open_editor).pack(side="left")
        self.edit_action = ttk.Button(tools, text="Редактировать", command=self.edit_selected)
        self.edit_action.pack(side="left", padx=6)
        self.history_action = ttk.Button(tools, text="История продаж", command=self.open_history)
        self.history_action.pack(side="left")
        ttk.Button(tools, text="Обновить", command=self.load_partners).pack(side="right", padx=(6, 0))
        search = ttk.Entry(tools, textvariable=self.search, width=22)
        search.pack(side="right")
        search.bind("<Return>", lambda event: self.load_partners())
        tk.Label(tools, text="Поиск по названию", background=BACKGROUND).pack(side="right", padx=6)
        self.set_actions()

    def build_cards(self):
        area = tk.Frame(self, background=BACKGROUND, padx=20, pady=12)
        area.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(area, background=BACKGROUND, highlightthickness=0)
        scrollbar = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        self.cards_frame = tk.Frame(self.canvas, background=BACKGROUND)
        self.cards_window = self.canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.cards_frame.bind("<Configure>", lambda event: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(self.cards_window, width=event.width))
        self.cards_frame.grid_columnconfigure(0, weight=1)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def set_actions(self):
        state = "normal" if self.selected_id is not None else "disabled"
        self.edit_action.configure(state=state)
        self.history_action.configure(state=state)

    def set_selection(self, partner_id):
        self.selected_id = partner_id if partner_id in self.cards else None
        for key, card in self.cards.items():
            color = SELECTED if key == self.selected_id else BORDER
            card.configure(highlightbackground=color, highlightcolor=color)
        self.set_actions()

    def load_partners(self, selected_id=None):
        try:
            partners = get_all_partners_with_discounts(search=self.search.get())
        except psycopg2.Error as error:
            show_error(self, "Не удалось загрузить партнёров. Проверьте соединение с БД и нажмите «Обновить».", error)
            return
        previous = self.selected_id if selected_id is None else selected_id
        scroll = self.canvas.yview()[0]
        for widget in self.cards_frame.winfo_children():
            widget.destroy()
        self.cards.clear()
        self.partner_names.clear()
        for row, partner in enumerate(partners):
            self.create_card(partner, row)
        if not partners:
            tk.Label(self.cards_frame, text="Партнёры не найдены.", background=BACKGROUND).grid(pady=25)
        self.update_idletasks()
        self.canvas.yview_moveto(scroll)
        self.set_selection(previous)

    def create_card(self, partner, row):
        card = tk.Frame(
            self.cards_frame, background=BACKGROUND, highlightbackground=BORDER,
            highlightthickness=1, padx=23, pady=14, takefocus=True,
        )
        card.grid(row=row, column=0, sticky="ew", padx=18, pady=7)
        data = tk.Frame(card, background=BACKGROUND)
        data.pack(side="left", fill="x", expand=True)
        partner_id = partner["partner_id"]
        self.cards[partner_id] = card
        self.partner_names[partner_id] = str(partner["partner_name"])
        name = self.partner_names[partner_id]
        kind = str(partner["partner_type"])
        display_name = name.removeprefix(kind + " ")
        display = f"{kind} | {display_name}"
        rating = partner["rating"]
        director = partner["director"] or "не указан"
        captions = [
            display, f"Директор: {director}", f"Телефон: {partner['phone']}",
            f"Рейтинг: {rating if rating is not None else 'не указан'}",
        ]
        widgets = [card, data]
        for i, caption in enumerate(captions):
            label = tk.Label(data, text=caption, font=("Arial", 12) if i == 0 else FONT, background=BACKGROUND, foreground=TEXT)
            label.pack(anchor="w")
            widgets.append(label)
        discount = tk.Label(card, text=f"{partner['discount_percent']}%", font=("Arial", 12), background=BACKGROUND, foreground=TEXT)
        discount.pack(side="right", padx=10)
        widgets.append(discount)
        for widget in widgets:
            widget.bind("<Button-1>", lambda event, key=partner_id: self.set_selection(key))
            widget.bind("<Double-1>", lambda event, key=partner_id: self.open_editor(key))
        card.bind("<FocusIn>", lambda event, key=partner_id: self.set_selection(key))
        card.bind("<Return>", lambda event, key=partner_id: self.open_editor(key))

    def edit_selected(self):
        if self.selected_id is not None:
            self.open_editor(self.selected_id)

    def open_editor(self, partner_id=None):
        try:
            initial = {} if partner_id is None else get_partner(partner_id)
        except PartnerNotFound as error:
            show_error(self, "Запись больше недоступна. Обновите список.", error)
            return
        except psycopg2.Error as error:
            show_error(self, "Карточка недоступна. Проверьте соединение с БД и повторите.", error)
            return
        window = PartnerEditWindow(self, partner_id, initial, self.load_partners)
        window.grab_set()

    def open_history(self):
        if self.selected_id is not None:
            PartnerHistoryWindow(self, self.selected_id, self.partner_names[self.selected_id])


PartnerListApplication = MainWindow


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    MainWindow().mainloop()
