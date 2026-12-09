import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Gym, DB
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.checkbox import CheckBox
from kivy.clock import Clock

app = Gym()
with tempfile.TemporaryDirectory() as folder:
    app.db = DB(str(Path(folder) / 'test.sqlite3'))
    cid = app.db.run('INSERT INTO categories(name) VALUES(?)', ('Тест',))
    exercises = []
    for i in range(6):
        eid = app.db.run('INSERT INTO exercises(category_id,name) VALUES(?,?)', (cid, f'Упражнение {i}'))
        exercises.append(app.db.one('SELECT * FROM exercises WHERE id=?', (eid,)))
        app.db.run('INSERT INTO entries(exercise_id,workout_date,weight,sets,reps) VALUES(?,?,?,?,?)', (eid,'2026-12-04',40,3,12))
    scroll = ScrollView(size_hint=(None,None),size=(360,300),do_scroll_x=True)
    table = GridLayout(cols=1,size_hint=(None,None))
    table.bind(minimum_height=table.setter('height'))
    scroll.add_widget(table)
    checks = GridLayout(cols=1)
    checks.items = [(e,CheckBox(active=True)) for e in exercises]
    app.render(table,'2026-12-01','2026-12-04',checks)
    for _ in range(4): Clock.tick()
    assert table.width > scroll.width
    assert len(table.children) == 14
    assert min(w.width for w in table.children) >= 120
    scroll.scroll_x = 1
    Clock.tick()
    assert scroll.scroll_x == 1
    print('TABLE_OK: 6 exercises, fixed columns, horizontal scrolling')

# Regression check: Kivy ScrollView must receive its child via add_widget().
form = app.exercise_form(cid)
form_scroll = next(child for child in form.children if isinstance(child, ScrollView))
assert form_scroll.children and form_scroll.children[0].parent is form_scroll
print('EXERCISE_FORM_OK: ScrollView child attached with add_widget')
