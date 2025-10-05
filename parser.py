from docx import Document
import json
import os
import glob


def parse_docx_table(file_path):
    doc = Document(file_path)
    data = []

    for table in doc.tables:
        # Определяем заголовки таблицы из первой строки
        headers = []
        header_row_found = False

        for i, row in enumerate(table.rows):
            cells = row.cells
            cell_texts = [cell.text.strip() for cell in cells]

            # Первая непустая строка считается заголовком
            if not header_row_found and any(cell_texts):
                headers = cell_texts  # Используем оригинальные названия колонок
                header_row_found = True
                continue

            # Обрабатываем строки с данными только после нахождения заголовков
            if header_row_found and len(cells) >= len(headers):
                record = {}

                for j, cell in enumerate(cells):
                    if j < len(headers) and headers[j]:
                        value = cell.text.strip()
                        if value:
                            # Используем оригинальное название колонки как ключ
                            record[headers[j]] = value

                # Добавляем запись только если есть данные
                if record:
                    data.append(record)

    return data


def find_docx_files(directory="."):
    """Находит все .docx файлы в указанной директории"""
    pattern = os.path.join(directory, "*.docx")
    docx_files = glob.glob(pattern)
    return docx_files


def process_all_docx_files():
    """Обрабатывает все .docx файлы в текущей директории"""
    docx_files = find_docx_files()

    if not docx_files:
        print("В текущей директории не найдено .docx файлов")
        return

    print(f"Найдено .docx файлов: {len(docx_files)}")

    for file_path in docx_files:
        print(f"\nОбработка файла: {os.path.basename(file_path)}")

        try:
            parsed_data = parse_docx_table(file_path)

            # Создаем имя для JSON файла
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            json_filename = f"{base_name}.json"

            # Сохраняем в JSON
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(parsed_data, f, ensure_ascii=False, indent=2)

            print(f"Успешно обработано: {len(parsed_data)} записей")
            print(f"Результат сохранен в: {json_filename}")

            # Выводим краткую информацию о первых нескольких записях
            if parsed_data:
                print("Первые 3 записи:")
                for i, item in enumerate(parsed_data[:3]):
                    print(f"  {i + 1}.")
                    # Выводим все поля записи
                    for key, value in item.items():
                        value_preview = value[:50] + '...' if len(value) > 50 else value
                        print(f"     {key}: {value_preview}")
                    print()
            else:
                print("В файле не найдено данных для обработки")

        except Exception as e:
            print(f"Ошибка при обработке файла {file_path}: {str(e)}")


# Использование
if __name__ == "__main__":
    # Обрабатываем все файлы
    print("=== Обработка всех .docx файлов в текущей директории ===")
    process_all_docx_files()