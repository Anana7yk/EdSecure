from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from .utils import json_to_dict_list, dict_list_to_json
import os


# Путь к директории скрипта
script_dir = os.path.dirname(os.path.abspath(__file__))

# Путь на уровень выше
parent_dir = os.path.dirname(script_dir)

# Путь к json файлу
path_to_json = os.path.join(parent_dir, 'students.json')


# Создаем экземпляр приложения FastAPI
app = FastAPI()


# Ручка 1: GET /hello
@app.get("/hello")
async def say_hello():
    return {"message": "Hello, welcome to FastAPI!"}


# Ручка 2: GET /students
@app.get("/students")
def get_all_students():
    students = json_to_dict_list(path_to_json)
    print(f"Список студентов: {students}")
    return students


# Ручка 3: PUT /students/{student_id}
# Для проверки работоспособности нужен front-end или Swagger UI
@app.put("/students/{student_id}")
def update_student(student_id: int, updated_data: dict):
    students = json_to_dict_list(path_to_json)

    # Найти студента по ID
    for student in students:
        if student["student_id"] == student_id:
            student.update(updated_data)
            dict_list_to_json(students, path_to_json)
            return {"message": "Студент обновлен", "student": student}

    # Если студент не найден
    raise HTTPException(status_code=404, detail="Студент не найден")


# Ручка 4: GET /favicon.ico
# Возвращает иконку сайта
@app.get("/favicon.ico")
async def favicon():
    return FileResponse("app/favicon.ico")