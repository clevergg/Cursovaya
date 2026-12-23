import sqlite3
from datetime import datetime, date

DB_NAME = "tasks.db"

STATUSES = ["Новая", "В процессе", "Выполнена"]
PRIORITIES = ["Низкий", "Средний", "Высокий"]


def connect_db():
    return sqlite3.connect(DB_NAME)


def init_db():
    with connect_db() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                deadline TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()


def log_action(task_id, action, details):
    with connect_db() as conn:
        conn.execute("""
            INSERT INTO activity_log
            (task_id, action, details, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            task_id,
            action,
            details,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()


def get_task(task_id):
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return cursor.fetchone()


def add_task():
    print("\n--- Добавление задачи ---")
    title = input("Название задачи: ").strip()

    if not title:
        print("Название не может быть пустым!")
        return

    description = input("Описание: ")

    print("Приоритет:")
    for i, priority in enumerate(PRIORITIES, 1):
        print(f"{i}. {priority}")

    try:
        choice = int(input("Выберите приоритет: "))
        if choice not in range(1, 4):
            raise ValueError
        priority = PRIORITIES[choice - 1]
    except ValueError:
        print("Некорректный приоритет!")
        return

    deadline = input(
        "Срок выполнения (ГГГГ-ММ-ДД, Enter — пропустить): "
    ).strip()

    if deadline:
        try:
            date.fromisoformat(deadline)
        except ValueError:
            print("Неверный формат даты!")
            return
    else:
        deadline = None

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks
            (title, description, priority, status, created_at, deadline)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            title, description, priority, STATUSES[0], created_at, deadline
        ))
        task_id = cursor.lastrowid
        conn.commit()

    log_action(task_id, "Создание задачи", f"Создана задача: {title}")
    print("Задача успешно создана!")


def show_tasks():
    print("\n--- Список задач ---")

    with connect_db() as conn:
        tasks = conn.execute(
            "SELECT * FROM tasks ORDER BY id"
        ).fetchall()

    if not tasks:
        print("Список задач пуст.")
        return

    for task in tasks:
        print("-" * 45)
        print(f"ID: {task[0]}")
        print(f"Название: {task[1]}")
        print(f"Описание: {task[2]}")
        print(f"Приоритет: {task[3]}")
        print(f"Статус: {task[4]}")
        print(f"Дата создания: {task[5]}")
        print(f"Срок выполнения: {task[6] or 'Не указан'}")

    print("-" * 45)


def edit_task():
    print("\n--- Редактирование задачи ---")

    try:
        task_id = int(input("Введите ID задачи: "))
    except ValueError:
        print("ID должен быть числом!")
        return

    task = get_task(task_id)
    if not task:
        print("Задача не найдена!")
        return

    print(f"Текущее название: {task[1]}")
    title = input("Новое название (Enter — оставить): ").strip()
    if not title:
        title = task[1]

    print(f"Текущее описание: {task[2]}")
    description = input("Новое описание (Enter — оставить): ")
    if not description:
        description = task[2]

    print("Выберите новый приоритет:")
    for i, priority_item in enumerate(PRIORITIES, 1):
        print(f"{i}. {priority_item}")

    choice = input("Номер приоритета (Enter — оставить): ").strip()
    if choice:
        try:
            choice = int(choice)
            if choice not in range(1, 4):
                raise ValueError
            priority = PRIORITIES[choice - 1]
        except ValueError:
            print("Некорректный приоритет!")
            return
    else:
        priority = task[3]

    deadline = input(
        "Новый срок (ГГГГ-ММ-ДД, Enter — оставить): "
    ).strip()

    if deadline:
        try:
            date.fromisoformat(deadline)
        except ValueError:
            print("Неверный формат даты!")
            return
    else:
        deadline = task[6]

    with connect_db() as conn:
        conn.execute("""
            UPDATE tasks
            SET title = ?, description = ?, priority = ?, deadline = ?
            WHERE id = ?
        """, (title, description, priority, deadline, task_id))
        conn.commit()

    log_action(task_id, "Редактирование задачи",
               f"Обновлена задача: {title}")
    print("Задача успешно обновлена!")


def delete_task():
    print("\n--- Удаление задачи ---")

    try:
        task_id = int(input("Введите ID задачи: "))
    except ValueError:
        print("ID должен быть числом!")
        return

    task = get_task(task_id)
    if not task:
        print("Задача не найдена!")
        return

    confirmation = input(
        f"Удалить задачу '{task[1]}'? (да/нет): "
    ).strip().lower()

    if confirmation != "да":
        print("Удаление отменено.")
        return

    with connect_db() as conn:
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()

    # Запись в журнал сохраняется даже после удаления задачи.
    log_action(task_id, "Удаление задачи", f"Удалена задача: {task[1]}")
    print("Задача успешно удалена!")


def change_status():
    print("\n--- Изменение статуса ---")

    try:
        task_id = int(input("Введите ID задачи: "))
    except ValueError:
        print("ID должен быть числом!")
        return

    task = get_task(task_id)
    if not task:
        print("Задача не найдена!")
        return

    print("Выберите статус:")
    for i, status in enumerate(STATUSES, 1):
        print(f"{i}. {status}")

    try:
        choice = int(input("Ваш выбор: "))
        if choice not in range(1, 4):
            raise ValueError
        new_status = STATUSES[choice - 1]
    except ValueError:
        print("Некорректный статус!")
        return

    old_status = task[4]

    with connect_db() as conn:
        conn.execute(
            "UPDATE tasks SET status = ? WHERE id = ?",
            (new_status, task_id)
        )
        conn.commit()

    log_action(
        task_id,
        "Изменение статуса",
        f"{old_status} -> {new_status}"
    )
    print("Статус успешно изменён!")


def show_log():
    print("\n--- Журнал действий ---")

    with connect_db() as conn:
        logs = conn.execute("""
            SELECT id, task_id, action, details, created_at
            FROM activity_log
            ORDER BY id DESC
        """).fetchall()

    if not logs:
        print("Журнал пуст.")
        return

    for log in logs:
        print("-" * 45)
        print(f"Запись: {log[0]}")
        print(f"ID задачи: {log[1]}")
        print(f"Действие: {log[2]}")
        print(f"Описание: {log[3]}")
        print(f"Дата: {log[4]}")

    print("-" * 45)


def main():
    init_db()

    while True:
        print("\n========== МЕНЕДЖЕР ЗАДАЧ ==========")
        print("1. Добавить задачу")
        print("2. Показать все задачи")
        print("3. Редактировать задачу")
        print("4. Удалить задачу")
        print("5. Изменить статус задачи")
        print("6. Просмотреть журнал действий")
        print("0. Выход")
        print("====================================")

        choice = input("Выберите действие: ").strip()

        if choice == "1":
            add_task()
        elif choice == "2":
            show_tasks()
        elif choice == "3":
            edit_task()
        elif choice == "4":
            delete_task()
        elif choice == "5":
            change_status()
        elif choice == "6":
            show_log()
        elif choice == "0":
            print("Завершение работы программы.")
            break
        else:
            print("Некорректный пункт меню!")


if __name__ == "__main__":
    main()
