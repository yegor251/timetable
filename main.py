import os
import json


def find_date_in_jsons(date_input, directory="jsons"):
    clean_date_input = date_input.replace(" ", "")

    found_objects = []

    if not os.path.exists(directory):
        return found_objects

    for filename in os.listdir(directory):
        if filename.endswith('.json'):
            file_path = os.path.join(directory, filename)

            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    data = json.load(file)

                subject_name = filename[:-5]

                def find_date(obj, path=""):
                    if isinstance(obj, dict):
                        for key, value in obj.items():
                            current_path = f"{path}.{key}" if path else key

                            if key.lower() == "дата":
                                if isinstance(value, str):
                                    clean_value = value.replace(" ", "")
                                    if clean_value == clean_date_input:
                                        result_obj = obj.copy()
                                        result_obj["предмет"] = subject_name

                                        found_objects.append(result_obj)

                            find_date(value, current_path)

                    elif isinstance(obj, list):
                        for i, item in enumerate(obj):
                            find_date(item, f"{path}[{i}]")

                find_date(data)

            except Exception as e:
                print(f"Ошибка при обработке файла {filename}: {e}")

    return found_objects


if __name__ == "__main__":
    result = find_date_in_jsons("06.8")