from typing import Any, List, Type, TypeVar, Union, Optional
from pydantic import BaseModel, EmailStr

T = TypeVar("T", bound=BaseModel)  # Любая модель Pydantic


class UserOut(BaseModel):  # Выходная модель пользователя
    id: int
    user: str
    email: EmailStr
    role: Optional[str] = None  # Роль может быть None


    # ORM модель - строка или набор строк, выдаваемых из базы данных
    model_config = {"from_attributes": True}  # Позволяет создавать из ORM объектов


def to_pydantic(obj: Any, model: Type[T]) -> Union[T, List[T], None]:
    if obj is None:  # Обработка None
        return None

    if isinstance(obj, (list, tuple, set)):  # Обработка набора строк таблицы
        return [to_pydantic(o, model) for o in obj]  # Рекурсивный вызов для каждого элемента

    try:
        return model.model_validate(obj)  # Пробуем создать модель напрямую
    except Exception:  # Если не получилось, пробуем другой способ
        data = {}
        for name in getattr(model, "__fields__", {}).keys():  # Проходим по полям модели
            if isinstance(obj, dict) and name in obj:  # Если obj - словарь и содержит поле
                data[name] = obj[name]
            elif hasattr(obj, name):  # Если obj - объект с атрибутом
                data[name] = getattr(obj, name)
        return model.model_validate(data)

# Пример использования:
# from fastapi import FastAPI
# app = FastAPI()

# @app.get("/users/{id}", response_model=UserOut)
# def read_user(id: int):
#     sa_user = ...  # ORM объект или dict
#     return to_pydantic(sa_user, UserOut)    # FastAPI вернёт JSON по полям UserOut
# # или
# out = to_pydantic(sa_user, UserOut)
# json_dict = out.model_dump()  # получить dict перед отправкой