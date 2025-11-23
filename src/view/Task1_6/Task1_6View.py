import flet as ft
from view.BaseView import BaseView
from Core import System
from Events import AppEvents

import multiprocessing
import threading
import time
import os
import sys
import random
from datetime import datetime

# Общие ресурсы
buffer = []
BUFFER_SIZE = 0
buffer_lock = threading.Lock()
buffer_not_full = threading.Condition(buffer_lock)
buffer_not_empty = threading.Condition(buffer_lock)


class Task1_6:
    def __init__(self, events: AppEvents):
        self.events = events
        self.stop_event = threading.Event()

    def task_print(self, message: str):
        self.events.task1_6_message.trigger(message)

    def calculate_buffer_size(self, pipe_conn):
        """
        Функция для расчёта размера буфера.
        Размер = (минуты от начала дня) * 2.
        """
        # Указать приоритет процесса (рекомендуемые значения: от -20 до 19, меньше число - больше приоритет)
        try:
            # По умолчанию 0, если не указано
            priority = int(sys.argv[1]) if len(sys.argv) > 1 else 0
            os.nice(priority)
            self.task_print(f"ID процесса: {os.getpid()}, Приоритет: {os.nice(0)}")
        except Exception as e:
            self.task_print(f"Не удалось выставить приоритет: {e}")

        now = datetime.now()
        minutes_passed = now.hour * 60 + now.minute
        size = minutes_passed * 2

        self.task_print(f"Время: {now.strftime('%H:%M')}, Минуты: {minutes_passed}")
        self.task_print(f"Рассчитанный размер буфера: {size}")

        pipe_conn.send(size)
        pipe_conn.close()

    def producer(self, priority_delay):
        """
        Функция потока производителя.
        """
        global buffer
        while not self.stop_event.is_set():
            # Симулировать приоритет потока
            time.sleep(priority_delay)

            if self.stop_event.is_set():
                return

            item = random.randint(1, 100)

            with buffer_not_full:
                while len(buffer) >= BUFFER_SIZE:
                    if self.stop_event.is_set():
                        return
                    self.task_print(f"Поток переполнен ({len(buffer)}). Ожидание...")
                    buffer_not_full.wait()

                buffer.append(item)
                self.task_print(
                    f"Произведено {item}. Буфер: {buffer} (Размер: {len(buffer)})"
                )
                buffer_not_empty.notify()

    def consumer(self, priority_delay):
        """
        Функция потока потребителя.
        """
        global buffer
        while not self.stop_event.is_set():
            # Симулировать приоритет потока
            time.sleep(priority_delay)

            with buffer_not_empty:
                while len(buffer) == 0:
                    if self.stop_event.is_set():
                        return
                    self.task_print(f"Буфер пуст. Ожидание...")
                    buffer_not_empty.wait()

                item = buffer.pop(0)
                self.task_print(
                    f"Потреблено {item}. Буфер: {buffer} (Размер: {len(buffer)})"
                )
                buffer_not_full.notify()

    def launch_task(self, calc_prio=0, prod_prio=1.0, cons_prio=1.0):
        global BUFFER_SIZE

        self.task_print("--- Начало работы системы ---")

        # Рассчитать размер буфера в новом процессе
        parent_conn, child_conn = multiprocessing.Pipe()

        # Передача приоритета в качестве аргумента не является стандартом для os.nice,
        # в связи с чем необходимо логически это обработать или передать, если процесс был обёрнут иначе.
        # Здесь лишь запускается процесс.
        calc_process = multiprocessing.Process(
            target=self.calculate_buffer_size, args=(child_conn,)
        )

        calc_process.start()

        # В Linux существует возможность изменять значение приоритета запущенного процесса
        try:
            os.sched_setaffinity(calc_process.pid, {0})
            # Увеличение приоритета (отрицательное значение) требует запуска в режиме sudo
            os.nice(calc_prio)
        except Exception:
            pass  # Игнорировать ошибки, связанные с правами, для пользователей без root

        BUFFER_SIZE = parent_conn.recv()
        calc_process.join()

        if BUFFER_SIZE == 0:
            self.task_print("Размер буфера = 0. Выставить минимальное значение в 1.")
            BUFFER_SIZE = 1

        self.task_print(f"\n--- Запуск потоков (Размер буфера: {BUFFER_SIZE}) ---")

        # Явно создать потоки
        self.t_producer = threading.Thread(
            target=self.producer, args=(prod_prio,), name="ProducerThread"
        )
        self.t_consumer = threading.Thread(
            target=self.consumer, args=(cons_prio,), name="ConsumerThread"
        )

        self.t_producer.start()
        self.t_consumer.start()

    def stop_task(self):
        self.task_print("\nНачало прекращения работы...")

        self.stop_event.set()
        self.task_print("\nРабота прекращена")


class Task1_6View(BaseView):
    def __init__(self, page: ft.Page, system: System, events: AppEvents):
        super().__init__(page=page, system=system, events=events)

        self.title = "Задание 1.6"
        self.launched = False

    def on_mounted(self):
        self.build_view()
        self.events.task1_6_message.subscribe(self.append_message)
        pass

    def on_unmount(self):
        self.task_launcher.stop_task()
        self.events.task1_6_message.unsubscribe(self.append_message)
        pass

    def build_view(self):
        self.calc_prio_input = ft.TextField(
            label="Приоритет расчёта размера буфера (от -20 до 19, по умолчанию 0)",
            on_change=lambda e: self.on_input_change(self.calc_prio_input),
        )
        self.prod_prio_input = ft.TextField(
            label="Задержка для производителя (секунды, например, 0.5)",
            on_change=lambda e: self.on_input_change(self.prod_prio_input),
        )
        self.cons_prio_input = ft.TextField(
            label="Задержка для потребителя (секунды, например, 0.5)",
            on_change=lambda e: self.on_input_change(self.cons_prio_input),
        )

        self.submit_button = ft.Button("Запустить", on_click=self.on_submit)

        self.output_text_block = ft.Text("")
        self.output_text_container = ft.Container(self.output_text_block)

        self.view = ft.Container(
            content=ft.Column(
                [
                    self.calc_prio_input,
                    self.prod_prio_input,
                    self.cons_prio_input,
                    self.submit_button,
                    self.output_text_container,
                ]
            )
        )

    def append_message(self, message: str):
        self.output_text_block.value += f"\n{message}"
        self.page.update()

    def on_submit(self, event: ft.ControlEvent):
        if self.launched:
            self.stop()
        else:
            self.try_to_launch()

    def on_input_change(self, input: ft.TextField):
        input.error_text = ""
        self.page.update()

    def try_to_launch(self):
        all_valid = True
        error_msg = "Некорректное значение (должно быть числом с точкой)"

        try:
            calc_prio = float(self.calc_prio_input.value)
        except ValueError:
            all_valid = False
            self.calc_prio_input.error_text = error_msg

        try:

            prod_prio = float(self.prod_prio_input.value)
        except ValueError:
            all_valid = False
            self.prod_prio_input.error_text = error_msg

        try:

            cons_prio = float(self.cons_prio_input.value)
        except ValueError:
            all_valid = False
            self.cons_prio_input.error_text = error_msg

        self.page.update()

        if all_valid:
            self.task_launcher = Task1_6(self.events)
            self.launched = True
            self.submit_button.content = ft.Text("Остановить")
            self.task_launcher.launch_task(calc_prio, prod_prio, cons_prio)

    def stop(self):
        self.launched = False
        self.submit_button.content = ft.Text("Запустить")
        self.task_launcher.stop_task()
        self.task_launcher = None
