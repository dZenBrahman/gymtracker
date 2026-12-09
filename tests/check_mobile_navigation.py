import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kivy.clock import Clock
from kivy.resources import resource_find
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.textinput import TextInput

from main import Gym


def press(widget, text):
    button = next(w for w in widget.walk() if isinstance(w, Button) and w.text == text)
    button.dispatch('on_release')


def set_name(form, name):
    next(w for w in form.walk() if isinstance(w, TextInput)).text = name


def settle_layout():
    for _ in range(5):
        Clock.tick()


with TemporaryDirectory() as folder:
    class TestGym(Gym):
        @property
        def user_data_dir(self):
            return folder

    app = TestGym()
    screen = app.build()
    screen.size = (360, 640)
    image = resource_find('data/logo/kivy-icon-32.png')
    assert image
    cid = app.db.run('INSERT INTO categories(name,image) VALUES(?,?)', ('A', image))
    app.db.run('INSERT INTO categories(name) VALUES(?)', ('B',))
    app.refresh()
    settle_layout()
    buttons = list(reversed(app.category_list.children))
    assert [button.text for button in buttons] == ['A', 'B', '+ Категория', 'Сетка']
    assert all(top.y > bottom.y and top.x == bottom.x for top, bottom in zip(buttons, buttons[1:]))

    press(screen, 'A')
    settle_layout()
    selected, section, following, *_ = reversed(app.category_list.children)
    assert selected.text == '›  A' and following.text == 'B'
    assert selected.y >= section.top and section.y >= following.top
    assert section.children[0].x > selected.x
    assert any(isinstance(w, Image) and w.source == image for w in section.children)

    press(screen, '+ Добавить упражнение')
    set_name(app.editor.content, 'Discard me')
    press(app.editor, '←')
    assert app.editor is None and not app.db.q('SELECT * FROM exercises')

    press(screen, '+ Добавить упражнение')
    press(app.editor, 'Сохранить упражнение')
    assert app.editor is not None
    set_name(app.editor.content, 'Press')
    press(app.editor, 'Сохранить упражнение')
    assert app.editor is None
    assert any(getattr(w, 'text', None) == 'Press' for w in screen.walk())

    press(screen, 'Открыть')
    set_name(app.editor.content, 'Discard edit')
    press(app.editor, '←')
    assert app.editor is None and app.db.one('SELECT name FROM exercises')['name'] == 'Press'

    press(screen, 'Открыть')
    set_name(app.editor.content, 'Bench press')
    press(app.editor, 'Сохранить упражнение')
    assert app.editor is None and app.selected_category_id == cid
    names = {getattr(w, 'text', None) for w in screen.walk()}
    assert 'Bench press' in names and 'Press' not in names
    assert app.db.one('SELECT name FROM exercises')['name'] == 'Bench press'

print('MOBILE_NAVIGATION_OK: vertical list, inline category, and exercise back/save')
