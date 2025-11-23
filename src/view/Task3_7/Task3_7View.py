import flet as ft
import os
from pathlib import Path
from view.BaseView import BaseView


class Task3_7View(BaseView):
    def __init__(self, page, system, events):
        super().__init__(page, system, events)

        self.title = "Задание 3.7"
        self.view = ft.Container()

    def on_mounted(self):
        self.create_dialog()

    def create_dialog(self):
        checkbox = ft.Checkbox("Проверять выполнение условия", value=True)
        text_field = ft.TextField(
            label="Путь к папке",
            on_change=lambda e: self.on_dlg_input_change(text_field, checkbox),
            value="/var/www/psuti/practics/task3_7",
        )
        submit_btn = ft.Button(
            "Продолжить",
            on_click=lambda e: self.on_submit_btn_click(text_field, dlg, checkbox),
        )

        dlg = ft.AlertDialog(
            modal=True,
            title="Укажите путь к папке",
            content=ft.Container(
                ft.Column(
                    [
                        ft.Text(
                            "Условие, которому должна соответствовать папка: файлы с одинаковым расширением должны располагаться в папке с именем соответствующего расширения"
                        ),
                        text_field,
                        checkbox,
                        submit_btn,
                    ]
                )
            ),
        )

        self.page.open(dlg)

    def on_submit_btn_click(
        self, text_field: ft.TextField, dlg: ft.AlertDialog, checkbox: ft.Checkbox
    ):
        path = Path(text_field.value)
        if path.is_dir():
            self.page.close(dlg)
            self.path = path
            self.build_view(checkbox)
        else:
            text_field.error_text = "Путь не ведёт к папке"
            self.page.update()

    def on_dlg_input_change(self, text_field: ft.TextField, checkbox: ft.Checkbox):
        text_field.error_text = ""
        self.page.update()

    def on_unmount(self):
        pass

    def build_view(self, checkbox: ft.Checkbox):
        valid = True
        was_checked = False

        if checkbox.value == True:
            was_checked = True
            for root, dirs, files in os.walk(self.path):
                extension = Path(root).name
                for file_name in files:
                    file_extension = Path(file_name).suffix[1:]
                    if file_extension != extension:
                        valid = False
                        break

        if valid == True and was_checked == True:
            self.view.content = ft.Text(
                "Папка соответствует условию (файлы с одинаковым расширением располагаются в папке с именем соответствующего расширения)",
                size=21,
            )
        elif was_checked != True:
            self.view.content = ft.Text(
                "Условие не было проверено",
                size=21,
            )
        else:
            self.view.content = ft.Text(
                "Папка не соответствует условию (не все файлы с одинаковым расширением располагаются в папке с именем соответствующего расширения)",
                size=21,
            )

        self.page.update()
