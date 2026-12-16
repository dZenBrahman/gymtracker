# nuitka-project: --include-package=xlwt

import os, shutil, sqlite3
from calendar import monthrange
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from kivy.app import App
from kivy.clock import Clock
from kivy.effects.scroll import ScrollEffect
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.utils import platform
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.checkbox import CheckBox
import xlwt

class DB:
    def __init__(self, path):
        self.c=sqlite3.connect(path); self.c.row_factory=sqlite3.Row
        self.c.executescript('''PRAGMA foreign_keys=ON; CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,image TEXT); CREATE TABLE IF NOT EXISTS exercises(id INTEGER PRIMARY KEY,category_id INTEGER NOT NULL,name TEXT NOT NULL,image TEXT,FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE); CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY,exercise_id INTEGER NOT NULL,workout_date TEXT NOT NULL,weight REAL NOT NULL,sets INTEGER NOT NULL,reps INTEGER NOT NULL,FOREIGN KEY(exercise_id) REFERENCES exercises(id) ON DELETE CASCADE);'''); self.c.commit()
    def q(self,s,a=()): return self.c.execute(s,a).fetchall()
    def one(self,s,a=()): return self.c.execute(s,a).fetchone()
    def run(self,s,a=()): r=self.c.execute(s,a); self.c.commit(); return r.lastrowid

class Gym(App):
    IMAGE_REQUEST = 701
    EXPORT_REQUEST = 702

    def build(self):
        self.db=DB(os.path.join(self.user_data_dir,'gym.sqlite3'))
        self.selected_category_id=None
        root=BoxLayout(orientation='vertical',padding=dp(8),spacing=dp(6))
        self.category_root=root
        scroll=ScrollView(do_scroll_x=False, always_overscroll=False, effect_cls=ScrollEffect)
        self.category_list=BoxLayout(orientation='vertical',size_hint_y=None,spacing=dp(6))
        self.category_list.bind(minimum_height=self.category_list.setter('height'))
        scroll.add_widget(self.category_list)
        root.add_widget(scroll)
        self.refresh()
        return root

    def on_start(self):
        if platform == 'android':
            from kivy.core.window import Window

            update = Clock.create_trigger(self.update_android_inset, 0)
            Window.bind(size=update)
            update()

    def on_resume(self):
        if platform == 'android':
            Clock.schedule_once(self.update_android_inset)

    def update_android_inset(self, _dt):
        from android.config import ACTIVITY_CLASS_NAME
        from jnius import autoclass

        activity = autoclass(ACTIVITY_CLASS_NAME)
        surface = activity.getSurface()
        if surface is None:
            return
        insets = surface.getRootWindowInsets()
        if insets is None:
            return
        if surface.getHeight():
            location = [0, 0]
            surface.getLocationOnScreen(location)
            safe_top = insets.getSystemWindowInsetTop()
            cutout = insets.getDisplayCutout()
            if cutout is not None:
                safe_top = max(safe_top, cutout.getSafeInsetTop())
            overlap = max(0, safe_top - location[1])
            scale = self.category_root.height / surface.getHeight()
            self.category_root.padding = (dp(8), dp(8) + overlap * scale, dp(8), dp(8))

    def on_pause(self):
        return platform == 'android'

    def refresh(self):
        content=self.category_list
        content.clear_widgets()
        for c in self.db.q('SELECT * FROM categories ORDER BY name'):
            selected=c['id']==self.selected_category_id
            button=Button(text=('›  ' if selected else '')+c['name'],size_hint_y=None,height=dp(48),halign='left')
            button.bind(on_release=lambda _,category_id=c['id']:self.select_category(category_id))
            content.add_widget(button)
            if selected:
                content.add_widget(self.category(c))
        add=Button(text='+ Категория',size_hint_y=None,height=dp(48))
        add.bind(on_release=lambda *_:self.popup('Категория',self.category_form()))
        content.add_widget(add)
        grid=Button(text='Сетка',size_hint_y=None,height=dp(48))
        grid.bind(on_release=lambda *_:self.popup('Сетка',self.grid()))
        content.add_widget(grid)
    def select_category(self,category_id):
        self.selected_category_id=category_id
        self.refresh()
    def category(self,c):
        root=BoxLayout(orientation='vertical',padding=[dp(22),dp(8),dp(8),dp(8)],spacing=dp(6),size_hint_y=None)
        root.bind(minimum_height=root.setter('height'))
        actions=BoxLayout(size_hint_y=None,height=dp(46),spacing=dp(6))
        edit=Button(text='Изменить')
        edit.bind(on_release=lambda *_:self.popup('Категория',self.category_form(c)))
        remove=Button(text='Удалить')
        remove.bind(on_release=lambda *_:self.delete('категорию',lambda:self.db.run('DELETE FROM categories WHERE id=?',(c['id'],))))
        actions.add_widget(edit)
        actions.add_widget(remove)
        root.add_widget(actions)
        if c['image'] and os.path.exists(c['image']): root.add_widget(Image(source=c['image'],size_hint_y=None,height=dp(100)))
        a=Button(text='+ Добавить упражнение',size_hint_y=None,height=dp(44)); a.bind(on_release=lambda *_:self.popup('Упражнение',self.exercise_form(c['id']))); root.add_widget(a)
        for e in self.db.q('SELECT * FROM exercises WHERE category_id=? ORDER BY name',(c['id'],)):
            r=BoxLayout(size_hint_y=None,height=dp(62),spacing=dp(6))
            if e['image'] and os.path.exists(e['image']):
                r.add_widget(Image(source=e['image'],size_hint_x=None,width=dp(54),allow_stretch=True,keep_ratio=True))
            else:
                r.add_widget(Label(text='📷',size_hint_x=None,width=dp(54),font_size='24sp'))
            r.add_widget(Label(text=e['name'],halign='left'))
            b=Button(text='Открыть',size_hint_x=None,width=dp(95)); b.bind(on_release=lambda _,e=e:self.popup('Упражнение',self.exercise_form(c['id'],e))); r.add_widget(b); root.add_widget(r)
        return root
    def inp(self,label,val=''):
        r=BoxLayout(size_hint_y=None,height=dp(42)); r.add_widget(Label(text=label,size_hint_x=.38)); x=TextInput(text=val,multiline=False); r.add_widget(x); r.field=x; return r
    def category_form(self,c=None):
        root=BoxLayout(orientation='vertical',padding=dp(12),spacing=dp(6)); n=self.inp('Название',c['name'] if c else ''); root.add_widget(n); im=Label(text=c['image'] if c and c['image'] else ''); root.add_widget(im); b=Button(text='Выбрать картинку',size_hint_y=None,height=dp(42)); b.bind(on_release=lambda *_:self.choose(im)); root.add_widget(b); save=Button(text='Сохранить',size_hint_y=None,height=dp(45)); save.bind(on_release=lambda *_:self.save_cat(n.field.text,im.text,c)); root.add_widget(save); return root
    def save_cat(self,name,img,c):
        if not name.strip(): return
        image=img if os.path.isfile(img) else None
        try:
            if c:
                self.db.run('UPDATE categories SET name=?,image=? WHERE id=?',(name.strip(),image,c['id']))
            else:
                self.db.run('INSERT INTO categories(name,image) VALUES(?,?)',(name.strip(),image))
        except sqlite3.IntegrityError:
            self.msg('Такое название уже есть')
            return
        self.close_modal()
        self.refresh()
    def exercise_form(self,cid,e=None):
        view=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(5))
        view.add_widget(self.back_toolbar())
        root=BoxLayout(orientation='vertical',spacing=dp(5),size_hint_y=None)
        root.bind(minimum_height=root.setter('height'))
        n=self.inp('Название',e['name'] if e else ''); root.add_widget(n)
        image_path=e['image'] if e and e['image'] else ''
        im=Label(text=image_path,opacity=0,size_hint_y=None,height=dp(1))
        root.add_widget(im)
        preview=Image(source=image_path if image_path and os.path.exists(image_path) else '',size_hint_y=None,height=dp(120),allow_stretch=True,keep_ratio=True)
        root.add_widget(preview)
        b=Button(text='Выбрать картинку',size_hint_y=None,height=dp(40)); b.bind(on_release=lambda *_:self.choose(im,preview)); root.add_widget(b)
        sv=Button(text='Сохранить упражнение',size_hint_y=None,height=dp(42)); sv.bind(on_release=lambda *_:self.save_ex(cid,n.field.text,im.text,e)); root.add_widget(sv)
        if e:
            last=Label(size_hint_y=None,height=dp(32))
            root.add_widget(last)
            date_field=self.inp('Дата',date.today().isoformat())
            calendar_button=Button(text='Календарь', size_hint_x=None, width=dp(94))
            calendar_button.bind(on_release=lambda *_: self.calendar_popup(date_field.field))
            date_field.add_widget(calendar_button)
            fields=[date_field,self.inp('Вес','0'),
                    self.inp('Подходы','3'),self.inp('Повторы','10')]
            for field in fields:
                root.add_widget(field)
            records_box=BoxLayout(orientation='vertical',spacing=dp(3),size_hint_y=None)
            records_box.bind(minimum_height=records_box.setter('height'))
            def refresh_records():
                self.refresh_entries(e['id'], records_box, last, refresh_records)

            save_record=Button(text='Сохранить запись',size_hint_y=None,height=dp(42))
            save_record.bind(on_release=lambda *_:self.entry(e['id'],[field.field.text for field in fields],refresh_records))
            root.add_widget(save_record)
            root.add_widget(Label(text='Сохранённые записи',bold=True,size_hint_y=None,height=dp(30)))
            root.add_widget(records_box)
            refresh_records()
            de=Button(text='Удалить упражнение',size_hint_y=None,height=dp(40)); de.bind(on_release=lambda *_:self.delete('упражнение',lambda:self.db.run('DELETE FROM exercises WHERE id=?',(e['id'],)))); root.add_widget(de)
        # ScrollView принимает дочерний виджет через add_widget(); параметра
        # content в Kivy нет.
        scroll = ScrollView(do_scroll_x=False)
        scroll.add_widget(root)
        view.add_widget(scroll)
        return view
    def save_ex(self,cid,name,img,e):
        if not name.strip(): return
        image=img if os.path.isfile(img) else None
        if e:
            self.db.run('UPDATE exercises SET name=?,image=? WHERE id=?',(name.strip(),image,e['id']))
        else:
            self.db.run('INSERT INTO exercises(category_id,name,image) VALUES(?,?,?)',(cid,name.strip(),image))
        self.close_modal()
        self.selected_category_id=cid
        self.refresh()
    def refresh_entries(self, eid, records_box, last, refresh):
        records=self.db.q('SELECT * FROM entries WHERE exercise_id=? ORDER BY workout_date DESC,id DESC',(eid,))
        last.text='Последняя запись: '+(self.et(records[0]) if records else 'нет')
        records_box.clear_widgets()
        for record in records:
            row=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(4))
            row.add_widget(Label(text=f"{record['workout_date']}  {self.et(record)}",halign='left'))
            remove=Button(text='✕',size_hint_x=None,width=dp(44))
            remove.bind(on_release=lambda _,record_id=record['id']:self.confirm_delete_entry(record_id,refresh))
            row.add_widget(remove)
            records_box.add_widget(row)

    def entry(self, eid, values, refresh):
        try:
            day, weight, sets, reps=values
            parameters=(eid,date.fromisoformat(day).isoformat(),float(weight),int(sets),int(reps))
        except ValueError:
            self.msg('Проверьте значения')
            return
        self.db.run('INSERT INTO entries(exercise_id,workout_date,weight,sets,reps) VALUES(?,?,?,?,?)',parameters)
        notice=self.msg('Запись сохранена', auto_dismiss=False)

        def finish(_dt):
            notice.dismiss(animation=False)
            refresh()

        Clock.schedule_once(finish, 3)
    def et(self,r): return f"{r['weight']} кг · {r['sets']} × {r['reps']}"
    def calendar_popup(self, target):
        try:
            selected = date.fromisoformat(target.text)
        except ValueError:
            selected = date.today()
        state = {'year': selected.year, 'month': selected.month}
        box = BoxLayout(orientation='vertical', padding=dp(8), spacing=dp(5))
        toolbar = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
        previous = Button(text='‹')
        title = Label()
        following = Button(text='›')
        toolbar.add_widget(previous); toolbar.add_widget(title); toolbar.add_widget(following)
        days = GridLayout(cols=7, spacing=dp(2), size_hint_y=None)
        days.bind(minimum_height=days.setter('height'))
        scroll = ScrollView(do_scroll_x=False, always_overscroll=False)
        scroll.add_widget(days)
        box.add_widget(toolbar)
        box.add_widget(scroll)
        popup = Popup(title='Выберите дату', content=box, size_hint=(.94, .8))

        def render(*_):
            days.clear_widgets()
            title.text = f'{state["year"]:04d}-{state["month"]:02d}'
            for name in ('Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'):
                days.add_widget(Label(text=name, size_hint_y=None, height=dp(28)))
            first = date(state['year'], state['month'], 1).weekday()
            for _ in range(first):
                days.add_widget(Label(text='', size_hint_y=None, height=dp(38)))
            for number in range(1, monthrange(state['year'], state['month'])[1] + 1):
                button = Button(text=str(number), size_hint_y=None, height=dp(38))
                button.bind(on_release=lambda _, day=number: choose(day))
                days.add_widget(button)

        def choose(day):
            target.text = date(state['year'], state['month'], day).isoformat()
            popup.dismiss()

        def shift(delta):
            if (state['year'], state['month'], delta) in ((1, 1, -1), (9999, 12, 1)):
                return
            state['month'] += delta
            if state['month'] == 0:
                state['month'], state['year'] = 12, state['year'] - 1
            elif state['month'] == 13:
                state['month'], state['year'] = 1, state['year'] + 1
            render()

        previous.bind(on_release=lambda *_: shift(-1))
        following.bind(on_release=lambda *_: shift(1))
        render(); popup.open()
        return popup
    def grid(self):
        root=BoxLayout(orientation='vertical',padding=dp(7),spacing=dp(5))
        root.add_widget(self.back_toolbar())
        dates=BoxLayout(size_hint_y=None,height=dp(42))
        st=self.inp('С',(date.today()-timedelta(days=30)).isoformat())
        en=self.inp('По',date.today().isoformat())
        dates.add_widget(st); dates.add_widget(en); root.add_widget(dates)
        checks=BoxLayout(orientation='vertical',size_hint_y=None,spacing=dp(3))
        checks.bind(minimum_height=checks.setter('height'))
        checks.items=[]
        for category in self.db.q('SELECT * FROM categories ORDER BY name'):
            heading=Label(text=category['name'],bold=True,size_hint_y=None,height=dp(30))
            checks.add_widget(heading)
            for exercise in self.db.q('SELECT * FROM exercises WHERE category_id=? ORDER BY name',(category['id'],)):
                row=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(5))
                cb=CheckBox(active=True,size_hint_x=None,width=dp(42))
                row.add_widget(cb)
                label=Label(text=exercise['name'],halign='left',valign='middle')
                label.bind(size=lambda w,size:setattr(w,'text_size',size))
                row.add_widget(label); checks.add_widget(row)
                checks.items.append((exercise,cb))
        ex_scroll=ScrollView(size_hint_y=None,height=dp(180),do_scroll_x=False,bar_width=dp(6))
        ex_scroll.add_widget(checks); root.add_widget(ex_scroll)
        apply=Button(text='Применить фильтр',size_hint_y=None,height=dp(44))
        actions=BoxLayout(size_hint_y=None,height=dp(44),spacing=dp(6))
        export=Button(text='Экспорт всех записей XLS')
        export.bind(on_release=lambda *_: self.export_xls())
        actions.add_widget(apply)
        actions.add_widget(export)
        root.add_widget(actions)
        out=GridLayout(cols=1,size_hint=(None,None))
        out.bind(minimum_height=out.setter('height'))
        table_scroll=ScrollView(do_scroll_x=True,do_scroll_y=True,bar_width=dp(8),
                                scroll_type=['content','bars'])
        table_scroll.add_widget(out); root.add_widget(table_scroll)
        apply.bind(on_release=lambda *_:self.render(out,st.field.text,en.field.text,checks))
        return root
    def render(self,out,st,en,checks):
        selected=[e for e,cb in getattr(checks,'items',[]) if cb.active]
        out.clear_widgets()
        out.cols=len(selected)+1
        out.col_default_width=dp(120)
        out.col_force_default=True
        out.cols_minimum={i:dp(185) for i in range(1,len(selected)+1)}
        out.width=dp(120+185*len(selected))
        def cell(text,height,bold=False):
            label=Label(text=text,bold=bold,size_hint_y=None,height=height,
                        halign='center',valign='middle')
            label.bind(size=lambda w,size:setattr(w,'text_size',(size[0]-dp(12),size[1]-dp(8))))
            out.add_widget(label)
        for title in ['Дата']+[e['name'] for e in selected]: cell(title,dp(80),True)
        if selected:
            ids=[e['id'] for e in selected]
            rows=self.db.q('SELECT * FROM entries WHERE workout_date BETWEEN ? AND ? AND exercise_id IN ('+','.join('?' for _ in ids)+') ORDER BY workout_date DESC,id',(st,en,*ids))
            grouped={}
            for row in rows:
                grouped.setdefault(row['workout_date'],{}).setdefault(row['exercise_id'],[]).append(row)
            for day,exercises in grouped.items():
                height=dp(max(56,28*max(len(x) for x in exercises.values())))
                cell(day,height)
                for e in selected:
                    cell('\n'.join(self.et(x) for x in exercises.get(e['id'],[])) or '—',height)
        if out.parent:
            out.parent.scroll_x=0
            out.parent.scroll_y=1

    def records_xls(self):
        rows = self.db.q('''SELECT c.name AS category, x.name AS exercise,
                   e.workout_date, e.weight, e.sets, e.reps
                   FROM entries e JOIN exercises x ON x.id=e.exercise_id
                   JOIN categories c ON c.id=x.category_id
                   ORDER BY e.workout_date, c.name, x.name, e.id''')
        headings = ('Категория', 'Упражнение', 'Дата', 'Вес, кг', 'Подходы', 'Повторы')
        book = xlwt.Workbook()
        header = xlwt.easyxf('font: bold on')
        for offset in range(0, max(1, len(rows)), 65535):
            sheet = book.add_sheet(f'Записи {offset // 65535 + 1}')
            for column, (title, width) in enumerate(zip(headings, (24, 32, 14, 12, 12, 12))):
                sheet.write(0, column, title, header)
                sheet.col(column).width = width * 256
            for index, row in enumerate(rows[offset:offset + 65535], 1):
                for column, value in enumerate(row):
                    sheet.write(index, column, value)
        stream = BytesIO()
        book.save(stream)
        return stream.getvalue()

    def export_xls(self):
        if getattr(self, '_export_pending', False):
            return
        try:
            payload = self.records_xls()
        except Exception:
            Logger.exception('XLS: Could not create workbook')
            self.msg('Не удалось подготовить XLS')
            return

        name = f'gym_records_{date.today().isoformat()}.xls'
        if platform == 'android':
            self.export_android(name, payload)
            return

        content = BoxLayout(orientation='vertical', spacing=dp(5))
        chooser = FileChooserListView(path=str(Path.home()), dirselect=True)
        content.add_widget(chooser)
        filename = TextInput(text=name, multiline=False, size_hint_y=None, height=dp(42))
        content.add_widget(filename)
        button = Button(text='Сохранить XLS', size_hint_y=None, height=dp(44))
        content.add_widget(button)
        dialog = Popup(title='Куда сохранить XLS', content=content, size_hint=(.94,.9))

        def save(_button):
            chosen = filename.text.strip()
            if not chosen or Path(chosen).name != chosen or chosen in {'.', '..'}:
                self.msg('Введите имя файла')
                return
            if not chosen.lower().endswith('.xls'):
                chosen += '.xls'
            path = Path(chooser.path) / chosen
            try:
                with path.open('xb') as stream:
                    try:
                        stream.write(payload)
                        stream.flush()
                    except OSError:
                        path.unlink(missing_ok=True)
                        raise
            except FileExistsError:
                self.msg('Файл уже существует. Выберите другое имя.')
                return
            except OSError:
                Logger.exception('XLS: Could not write desktop file')
                self.msg('Не удалось сохранить XLS')
                return
            dialog.dismiss()
            self.msg('Файл XLS сохранён')

        button.bind(on_release=save)
        dialog.open()

    def export_android(self, name, payload):
        from android import activity
        from android.config import ACTIVITY_CLASS_NAME
        from android.runnable import Runnable
        from jnius import autoclass

        current_activity = autoclass(ACTIVITY_CLASS_NAME).mActivity
        Intent = autoclass('android.content.Intent')
        result_ok = autoclass('android.app.Activity').RESULT_OK

        def finish(result, data):
            activity.unbind(on_activity_result=on_result)
            self._export_pending = False
            if result is None:
                self.msg('Не удалось открыть окно сохранения XLS')
                return
            if result != result_ok:
                return
            try:
                uri = data.getData() if data is not None else None
                if uri is None:
                    raise OSError('No export destination')
                descriptor = current_activity.getContentResolver().openFileDescriptor(uri, 'wt')
                if descriptor is None:
                    raise OSError('Could not open export destination')
                try:
                    with os.fdopen(os.dup(descriptor.getFd()), 'wb') as stream:
                        stream.write(payload)
                finally:
                    descriptor.close()
            except Exception:
                Logger.exception('XLS: Could not write Android document')
                self.msg('Не удалось сохранить XLS')
            else:
                self.msg('Файл XLS сохранён')

        def on_result(request_code, result, data):
            if request_code == self.EXPORT_REQUEST:
                Clock.schedule_once(lambda _dt: finish(result, data))

        def launch():
            try:
                intent = Intent(Intent.ACTION_CREATE_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType('application/vnd.ms-excel')
                intent.putExtra(Intent.EXTRA_TITLE, name)
                current_activity.startActivityForResult(intent, self.EXPORT_REQUEST)
            except Exception:
                Logger.exception('XLS: Could not open Android document picker')
                Clock.schedule_once(lambda _dt: finish(None, None))

        activity.bind(on_activity_result=on_result)
        self._export_pending = True
        Runnable(launch)()
    def choose(self,label,preview=None):
        if platform == 'android':
            self.choose_android(label,preview)
            return
        f=FileChooserListView(filters=['*.png','*.jpg','*.jpeg','*.webp']); p=Popup(title='Картинка',content=f,size_hint=(.95,.9)); f.bind(on_submit=lambda _,s,__ : self.copy(s,label,p,preview)); p.open()

    def choose_android(self, label, preview):
        from android import activity
        from android.config import ACTIVITY_CLASS_NAME
        from android.runnable import Runnable
        from jnius import autoclass

        if getattr(self, '_image_picker_pending', False):
            return

        current_activity = autoclass(ACTIVITY_CLASS_NAME).mActivity
        Intent = autoclass('android.content.Intent')
        result_ok = autoclass('android.app.Activity').RESULT_OK
        editor = self.editor

        def finish(result, data):
            activity.unbind(on_activity_result=on_result)
            self._image_picker_pending = False
            if self.editor is not editor:
                return
            if result is None:
                self.msg('Не удалось открыть выбор картинки')
                return
            if result != result_ok or data is None:
                return
            try:
                uri = data.getData()
                if uri is None:
                    raise OSError('The picker returned no image URI')
                resolver = current_activity.getContentResolver()
                path = self.import_android_image(resolver, uri)
            except (ValueError, OSError):
                Logger.exception('Image picker: Could not import the selected image')
                self.msg('Не удалось открыть картинку. Выберите PNG, JPEG или WebP.')
            except Exception:
                Logger.exception('Image picker: Could not read the selected URI')
                self.msg('Не удалось прочитать выбранную картинку')
            else:
                self.set_image(path, label, preview)

        def on_result(request_code, result, data):
            if request_code == self.IMAGE_REQUEST:
                # Unbind after Android has finished dispatching the result.
                Clock.schedule_once(lambda _dt: finish(result, data))

        def launch():
            try:
                intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType('image/*')
                current_activity.startActivityForResult(intent, self.IMAGE_REQUEST)
            except Exception:
                Logger.exception('Image picker: Could not open the Android file picker')
                Clock.schedule_once(lambda _dt: finish(None, None))

        activity.bind(on_activity_result=on_result)
        self._image_picker_pending = True
        Runnable(launch)()

    def import_android_image(self, resolver, uri):
        import filetype

        descriptor = resolver.openFileDescriptor(uri, 'r')
        if descriptor is None:
            raise OSError('The content provider returned no file descriptor')
        try:
            with os.fdopen(os.dup(descriptor.getFd()), 'rb') as source:
                header = source.read(512)
                kind = filetype.guess(header)
                if kind is None or kind.extension not in {'png', 'jpg', 'webp'}:
                    raise ValueError('Unsupported image format')

                directory = os.path.join(self.user_data_dir, 'images')
                os.makedirs(directory, exist_ok=True)
                path = os.path.join(directory, f'{uuid4().hex}.{kind.extension}')
                try:
                    with open(path, 'wb') as destination:
                        destination.write(header)
                        shutil.copyfileobj(source, destination)
                except OSError:
                    if os.path.exists(path):
                        os.unlink(path)
                    raise
        finally:
            descriptor.close()
        return path

    def copy(self,s,label,p,preview=None):
        if s:
            directory = os.path.join(self.user_data_dir, 'images')
            os.makedirs(directory, exist_ok=True)
            path = os.path.join(directory, os.path.basename(s[0]))
            shutil.copy2(s[0], path)
            self.set_image(path, label, preview)
            p.dismiss()

    def set_image(self, path, label, preview):
        label.text = path
        if preview is not None:
            preview.source = path
            preview.reload()
    def popup(self,title,w):
        self.editor=Popup(title=title,content=w,size_hint=(.94,.9)); self.editor.open()
    def close_modal(self):
        if getattr(self,'editor',None): self.editor.dismiss(); self.editor=None
    def delete(self,what,fn):
        b=BoxLayout(orientation='vertical',padding=dp(10)); b.add_widget(Label(text='Удалить '+what+'?')); p=Popup(title='Подтвердить',content=b,size_hint=(.75,.3)); x=Button(text='Удалить',size_hint_y=None,height=dp(42)); x.bind(on_release=lambda *_:(p.dismiss(),fn(),self.refresh())); b.add_widget(x); p.open()
    def back_toolbar(self):
        toolbar=BoxLayout(size_hint_y=None,height=dp(44))
        back=Button(text='←',size_hint_x=None,width=dp(52),font_size='24sp')
        back.bind(on_release=lambda *_:self.close_modal())
        toolbar.add_widget(back)
        return toolbar

    def confirm_delete_entry(self,entry_id,refresh):
        box=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(8))
        box.add_widget(Label(text='Удалить эту запись тренировки?'))
        popup=Popup(title='Подтвердить удаление',content=box,size_hint=(.8,.3))
        button=Button(text='Удалить',size_hint_y=None,height=dp(42))
        def remove(_):
            self.db.run('DELETE FROM entries WHERE id=?',(entry_id,))
            popup.dismiss()
            refresh()
        button.bind(on_release=remove); box.add_widget(button); popup.open()
    def msg(self,text,auto_dismiss=True):
        popup=Popup(title='Сообщение',content=Label(text=text),size_hint=(.75,.25),auto_dismiss=auto_dismiss)
        popup.open()
        return popup
if __name__=='__main__': Gym().run()
