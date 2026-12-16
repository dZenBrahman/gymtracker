import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import xlrd
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput

from main import Gym


def press(root, text):
    next(w for w in root.walk() if isinstance(w, Button) and w.text == text).dispatch('on_release')


with TemporaryDirectory() as folder:
    class TestGym(Gym):
        @property
        def user_data_dir(self):
            return folder

    app = TestGym()
    screen = app.build()
    screen.size = (360, 640)
    category = app.db.run('INSERT INTO categories(name) VALUES(?)', ('00 Сила',))
    for number in range(20):
        app.db.run('INSERT INTO categories(name) VALUES(?)', (f'Категория {number}',))
    exercise = app.db.run('INSERT INTO exercises(category_id,name) VALUES(?,?)', (category, 'Жим'))
    app.refresh()
    for _ in range(5):
        Clock.tick()
    viewport = screen.children[0]
    first = app.category_list.children[-1]
    assert app.category_list.height > viewport.height
    assert viewport.y <= viewport.to_parent(first.x, first.y)[1]
    assert viewport.to_parent(first.x, first.top)[1] <= viewport.top + 0.01

    press(screen, '00 Сила')
    press(screen, 'Открыть')
    form = app.editor
    date_field = next(w.field for w in form.walk() if hasattr(w, 'field') and
                      isinstance(w.field, TextInput) and any(getattr(c, 'text', None) == 'Дата' for c in w.children))
    date_field.text = '2024-01-31'
    press(form, 'Календарь')
    calendar = next(w for w in Window.children if getattr(w, 'title', '') == 'Выберите дату')
    press(calendar, '›')
    press(calendar, '29')
    assert date_field.text == '2024-02-29'
    with patch('main.Clock'):
        press(form, 'Сохранить запись')
    assert app.db.one('SELECT workout_date FROM entries')[0] == '2024-02-29'

    sheet = xlrd.open_workbook(file_contents=app.records_xls()).sheet_by_index(0)
    assert sheet.row_values(0) == ['Категория', 'Упражнение', 'Дата', 'Вес, кг', 'Подходы', 'Повторы']
    assert sheet.row_values(1) == ['00 Сила', 'Жим', '2024-02-29', 0.0, 3.0, 10.0]
    assert sheet.nrows == 2

print('ANDROID_CALENDAR_XLS_OK')
