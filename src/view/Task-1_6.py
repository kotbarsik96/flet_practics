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


def calculate_buffer_size(pipe_conn):
    """
    Функция для расчёта размера буфера.
    Размер = (минуты от начала дня) * 2.
    """
    # Указать приоритет процесса (рекомендуемые значения: от -20 до 19, меньше - больше приоритет)
    try:
        # По умолчанию 0, если не указано
        priority = int(sys.argv[1]) if len(sys.argv) > 1 else 0
        os.nice(priority)
        print(f"ID процесса: {os.getpid()}, Приоритет: {os.nice(0)}")
    except Exception as e:
        print(f"Не удалось выставить приоритет: {e}")

    now = datetime.now()
    minutes_passed = now.hour * 60 + now.minute
    size = minutes_passed * 2

    print(f"Время: {now.strftime('%H:%M')}, Минуты: {minutes_passed}")
    print(f"Рассчитанный размер буфера: {size}")

    pipe_conn.send(size)
    pipe_conn.close()


def producer(priority_delay):
    """
    Функция потока производителя.
    """
    global buffer
    while True:
        # Симулировать приоритет потока
        time.sleep(priority_delay)

        item = random.randint(1, 100)

        with buffer_not_full:
            while len(buffer) >= BUFFER_SIZE:
                print(f"Поток переполнен ({len(buffer)}). Ожидание...")
                buffer_not_full.wait()

            buffer.append(item)
            print(f"Произведено {item}. Буфер: {buffer} (Размер: {len(buffer)})")
            buffer_not_empty.notify()


def consumer(priority_delay):
    """
    Функция потока потребителя.
    """
    global buffer
    while True:
        # Симулировать приоритет потока
        time.sleep(priority_delay)

        with buffer_not_empty:
            while len(buffer) == 0:
                print(f"Буфер пуст. Ожидание...")
                buffer_not_empty.wait()

            item = buffer.pop(0)
            print(f"Потреблено {item}. Буфер: {buffer} (Размер: {len(buffer)})")
            buffer_not_full.notify()


def main():
    global BUFFER_SIZE

    print("--- Начало работы системы ---")

    # 1. Пользователь задаёт приоритет
    try:
        calc_prio = int(
            input(
                "Введите приоритет для расчёта размера буфера (от -20 до 19, по умолчанию 0): "
            )
            or 0
        )
        # Приоритеты потока симулируются задержками (меньше задержка = больше приоритет)
        prod_prio = float(
            input("Укажите задержку для производителя (секунды, например, 0.5): ")
            or 1.0
        )
        cons_prio = float(
            input("Укажите задержку для потребителя (секунды, например, 0.5): ") or 1.0
        )
    except ValueError:
        print("Некорректный ввод, будут использованы значения по умолчанию")
        calc_prio = 0
        prod_prio = 1.0
        cons_prio = 1.0

    # 2. Рассчитать размер буфера в новом процессе
    parent_conn, child_conn = multiprocessing.Pipe()

    # Передача приоритета в качестве аргумента не является стандартом для os.nice,
    # в связи с чем необходимо логически это обработать или передать, если процесс был обёрнут иначе.
    # Здесь лишь запускается процесс.
    calc_process = multiprocessing.Process(
        target=calculate_buffer_size, args=(child_conn,)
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
        print("Размер буфера = 0. Выставить минимальное значение в 1.")
        BUFFER_SIZE = 1

    print(f"\n--- Запуск потоков (Размер буфера: {BUFFER_SIZE}) ---")

    # 3. Явно создать потоки
    t_producer = threading.Thread(
        target=producer, args=(prod_prio,), name="ProducerThread"
    )
    t_consumer = threading.Thread(
        target=consumer, args=(cons_prio,), name="ConsumerThread"
    )

    t_producer.start()
    t_consumer.start()

    try:
        t_producer.join()
        t_consumer.join()
    except KeyboardInterrupt:
        print("\nПрекращение работы...")


if __name__ == "__main__":
    main()
