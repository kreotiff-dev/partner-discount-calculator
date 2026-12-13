# Наполнение интерфейса и стресс-тестирование

[Условие задания в LMS](https://mdl.hexly.ru/mod/assign/view.php?id=68801)

[Интерфейс Tkinter](partner_list_ui.py) загружает данные партнёров из PostgreSQL через [сервис скидок](partner_discount_service.py). Для партнёра без продаж сервис возвращает объём 0 и скидку 0%. Кнопка «Обновить» повторно читает актуальные данные.

## Воспроизведение проверки

1. Создайте пустую базу `piv_demo` и примените [схему отгрузок](../../%D0%A3%D1%87%D0%B5%D0%B1%D0%BD%D0%B0%D1%8F_%D0%BF%D1%80%D0%B0%D0%BA%D1%82%D0%B8%D0%BA%D0%B0_07.09.2026/02_%D0%9D%D0%B0%D0%BF%D0%B8%D1%81%D0%B0%D0%BD%D0%B8%D0%B5_DDL_%D1%81%D0%BA%D1%80%D0%B8%D0%BF%D1%82%D0%B0/schema.sql).
2. В этой базе выполните [validation_seed.sql](validation_seed.sql). Он добавляет четыре тестовых профиля. У одного профиля нет продаж, у остальных скидки 5%, 10% и 15%.
3. Укажите параметры PostgreSQL по [примеру](.env.example), выбрав базу `piv_demo`.
4. Выполните в этой папке

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python verify_demo.py
python partner_list_ui.py
```

[verify_demo.py](verify_demo.py) проверяет результаты для всех четырёх партнёров, 100 повторных чтений из БД и скидки, отрисованные в карточках Tkinter.
