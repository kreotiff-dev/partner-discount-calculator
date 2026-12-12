from decimal import Decimal, InvalidOperation
import logging
import tkinter as tk
from tkinter import messagebox, ttk

import psycopg2

from material_calculator import calculate_material
from practice_data import (
    PARTNER_TYPES,
    PartnerNotFound,
    get_calculator_choices,
    get_partner_history,
    save_partner,
    validate_partner,
)


BACKGROUND = "#ffffff"
TEXT = "#1f1f1f"
FONT = ("Arial", 10)
LOG = logging.getLogger(__name__)


def show_error(parent, message, error):
    LOG.error("%s [%s]", message, type(error).__name__)
    messagebox.showerror("Ошибка", message, parent=parent)


class PracticeWindow(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.title(title)
        self.transient(parent)
        self.configure(background=BACKGROUND)
        self.iconphoto(False, parent.logo_icon)
        self.geometry("650x470")
        self.minsize(580, 420)
        self.body = tk.Frame(self, background=BACKGROUND, padx=22, pady=14)
        self.body.pack(fill="both", expand=True)
        header = tk.Frame(self.body, background=BACKGROUND)
        header.pack(fill="x", pady=(0, 14))
        tk.Label(header, image=parent.logo_small, background=BACKGROUND).pack(side="left")
        tk.Label(
            header, text=title.removeprefix("CRM: "), font=("Arial", 14, "bold"),
            foreground=TEXT, background=BACKGROUND, wraplength=480, justify="left",
        ).pack(side="left", padx=12)


class PartnerEditWindow(PracticeWindow):
    FIELDS = (
        ("name", "Наименование"), ("partner_type", "Тип партнёра"),
        ("rating", "Рейтинг"), ("address", "Адрес"), ("director", "ФИО директора"),
        ("phone", "Телефон"), ("email", "Email"), ("inn", "ИНН"),
    )
    HINTS = {"phone": "Например, +7 900 123-45-67", "email": "Например, office@example.ru"}

    def __init__(self, parent, partner_id, initial, on_saved):
        mode = "Создание" if partner_id is None else "Редактирование"
        super().__init__(parent, f"CRM: Карточка партнёра [{mode}]")
        self.partner_id = partner_id
        self.on_saved = on_saved
        self.protocol("WM_DELETE_WINDOW", self.go_back)
        self.fields = {}
        form = tk.Frame(self.body, background=BACKGROUND)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        for row, (key, label) in enumerate(self.FIELDS):
            default = "0" if key == "rating" else ""
            value = tk.StringVar(self, initial.get(key, default))
            self.fields[key] = value
            tk.Label(form, text=label, background=BACKGROUND, font=FONT).grid(
                row=row, column=0, sticky="w", pady=5, padx=(0, 12),
            )
            if key == "partner_type":
                # Read-only selection keeps the labels aligned with the database domain.
                control = ttk.Combobox(form, values=PARTNER_TYPES, state="readonly", textvariable=value)
            else:
                control = ttk.Entry(form, textvariable=value)
            control.grid(row=row, column=1, sticky="ew", pady=5)
            if key in self.HINTS:
                tk.Label(form, text=self.HINTS[key], background=BACKGROUND, foreground="#5f5f5f").grid(
                    row=row, column=2, sticky="w", padx=(8, 0),
                )
        self.initial = self.values()
        buttons = ttk.Frame(self.body)
        buttons.pack(fill="x", side="bottom", pady=(10, 0))
        ttk.Button(buttons, text="Назад", command=self.go_back).pack(side="left")
        ttk.Button(buttons, text="Сохранить", command=self.save).pack(side="right")

    def values(self):
        return {key: value.get() for key, value in self.fields.items()}

    def go_back(self):
        if self.values() != self.initial and not messagebox.askyesno(
            "Предупреждение", "Несохранённые изменения будут потеряны. Вернуться без сохранения?",
            icon="warning", default="no", parent=self,
        ):
            return
        self.destroy()

    def save(self):
        try:
            values = validate_partner(self.values())
            partner_id = save_partner(values, self.partner_id)
        except ValueError as error:
            show_error(self, str(error), error)
            return
        except PartnerNotFound as error:
            show_error(self, "Запись больше недоступна. Закройте карточку и обновите список.", error)
            return
        except psycopg2.errors.UniqueViolation as error:
            show_error(self, "Партнёр с таким ИНН или email уже есть. Проверьте поля и повторите.", error)
            return
        except psycopg2.Error as error:
            show_error(self, "Не удалось сохранить данные. Проверьте соединение с БД и повторите.", error)
            return
        messagebox.showinfo("Информация", "Данные партнёра сохранены.", parent=self)
        self.destroy()
        self.on_saved(partner_id)


class PartnerHistoryWindow(PracticeWindow):
    def __init__(self, parent, partner_id, name):
        super().__init__(parent, f"CRM: История реализации продукции — {name}")
        table = tk.Frame(self.body, background=BACKGROUND)
        table.pack(fill="both", expand=True)
        tree = ttk.Treeview(table, columns=("name", "quantity", "date"), show="headings", selectmode="none")
        for key, title, width in (
            ("name", "Наименование продукции", 290), ("quantity", "Количество (шт.)", 125),
            ("date", "Дата продажи", 105),
        ):
            tree.heading(key, text=title)
            tree.column(key, width=width, anchor="w" if key == "name" else "center")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree = tree
        status = ttk.Label(self.body)
        status.pack(anchor="w", pady=(7, 0))
        ttk.Button(self.body, text="Назад", command=self.destroy).pack(anchor="w", pady=(8, 0))
        try:
            rows = get_partner_history(partner_id)
        except psycopg2.Error as error:
            status.configure(text="Не удалось загрузить отгрузки.")
            show_error(self, "Проверьте соединение с БД. Закройте и снова откройте историю.", error)
            return
        for product, quantity, sale_date in rows:
            quantity_text = format(Decimal(quantity).normalize(), "f")
            tree.insert("", "end", values=(product, quantity_text, sale_date.strftime("%d.%m.%Y")))
        status.configure(text=f"Записей: {len(rows)}" if rows else "Отгрузок нет.")


class MaterialWindow(PracticeWindow):
    def __init__(self, parent):
        super().__init__(parent, "CRM: Расчёт расхода материалов")
        try:
            products, materials = get_calculator_choices()
        except psycopg2.Error as error:
            show_error(self, "Не удалось загрузить справочники. Проверьте соединение с БД и повторите.", error)
            self.destroy()
            return
        self.products = {f"{key} — {name}": key for key, name in products}
        self.materials = {f"{key} — {name}": key for key, name in materials}
        form = ttk.Frame(self.body)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        self.inputs = {}
        for row, (label, choices) in enumerate((
            ("Тип продукции", self.products), ("Тип материала", self.materials),
            ("Количество изделий", None), ("Параметр 1", None), ("Параметр 2", None),
        )):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=6)
            value = tk.StringVar(self)
            self.inputs[label] = value
            if choices is None:
                control = ttk.Entry(form, textvariable=value)
            else:
                control = ttk.Combobox(form, state="readonly", textvariable=value, values=tuple(choices))
            control.grid(row=row, column=1, sticky="ew", pady=6)
        self.result = ttk.Label(self.body, text="Расход: —")
        self.result.pack(anchor="w", pady=14)
        ttk.Button(self.body, text="Рассчитать", command=self.compute).pack(anchor="w")
        ttk.Button(self.body, text="Назад", command=self.destroy).pack(side="bottom", anchor="w")

    def compute(self):
        self.result.configure(text="Расход: —")
        try:
            quantity = int(self.inputs["Количество изделий"].get())
            first = Decimal(self.inputs["Параметр 1"].get().strip().replace(",", "."))
            second = Decimal(self.inputs["Параметр 2"].get().strip().replace(",", "."))
            product = self.products.get(self.inputs["Тип продукции"].get(), -1)
            material = self.materials.get(self.inputs["Тип материала"].get(), -1)
            total = calculate_material(product, material, quantity, first, second)
            if total == -1:
                raise ValueError("Недопустимые параметры расчёта")
        except (ValueError, InvalidOperation) as error:
            show_error(self, "Выберите оба типа. Введите целое количество больше нуля и два положительных размера.", error)
            return
        except psycopg2.Error as error:
            show_error(self, "Не удалось выполнить расчёт. Проверьте соединение с БД и повторите.", error)
            return
        self.result.configure(text=f"Расход: {total} ед.")
