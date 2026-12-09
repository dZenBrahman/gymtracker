import os, shutil, sqlite3
from datetime import date, timedelta
from kivy.app import App
from kivy.metrics import dp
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

class DB:
    def __init__(self, path):
        self.c=sqlite3.connect(path); self.c.row_factory=sqlite3.Row
        self.c.executescript('''PRAGMA foreign_keys=ON; CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,image TEXT); CREATE TABLE IF NOT EXISTS exercises(id INTEGER PRIMARY KEY,category_id INTEGER NOT NULL,name TEXT NOT NULL,image TEXT,FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE); CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY,exercise_id INTEGER NOT NULL,workout_date TEXT NOT NULL,weight REAL NOT NULL,sets INTEGER NOT NULL,reps INTEGER NOT NULL,FOREIGN KEY(exercise_id) REFERENCES exercises(id) ON DELETE CASCADE);'''); self.c.commit()
    def q(self,s,a=()): return self.c.execute(s,a).fetchall()
    def one(self,s,a=()): return self.c.execute(s,a).fetchone()
    def run(self,s,a=()): r=self.c.execute(s,a); self.c.commit(); return r.lastrowid

class Gym(App):
    def build(self):
        self.db=DB(os.path.join(self.user_data_dir,'gym.sqlite3'))
        self.selected_category_id=None
        root=BoxLayout(orientation='vertical',padding=dp(8),spacing=dp(6))
        scroll=ScrollView(do_scroll_x=False)
        self.category_list=BoxLayout(orientation='vertical',size_hint_y=None,spacing=dp(6))
        self.category_list.bind(minimum_height=self.category_list.setter('height'))
        scroll.add_widget(self.category_list)
        root.add_widget(scroll)
        self.refresh()
        return root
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
        toolbar=BoxLayout(size_hint_y=None,height=dp(44),spacing=dp(6))
        close=Button(text='←',size_hint_x=None,width=dp(52),font_size='24sp')
        close.bind(on_release=lambda *_:self.close_modal())
        toolbar.add_widget(close)
        view.add_widget(toolbar)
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
            last=self.db.one('SELECT * FROM entries WHERE exercise_id=? ORDER BY workout_date DESC,id DESC LIMIT 1',(e['id'],)); root.add_widget(Label(text='Последняя запись: '+(self.et(last) if last else 'нет'),size_hint_y=None,height=dp(32))); fs=[self.inp('Дата',date.today().isoformat()),self.inp('Вес','0'),self.inp('Подходы','3'),self.inp('Повторы','10')]; [root.add_widget(x) for x in fs]; se=Button(text='Сохранить запись',size_hint_y=None,height=dp(42)); se.bind(on_release=lambda *_:self.entry(e['id'],[x.field.text for x in fs])); root.add_widget(se)
            records_box=BoxLayout(orientation='vertical',spacing=dp(3),size_hint_y=None)
            records_box.bind(minimum_height=records_box.setter('height'))
            root.add_widget(Label(text='Сохранённые записи',bold=True,size_hint_y=None,height=dp(30)))
            for record in self.db.q('SELECT * FROM entries WHERE exercise_id=? ORDER BY workout_date DESC,id DESC',(e['id'],)):
                row=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(4))
                row.add_widget(Label(text=f"{record['workout_date']}  {self.et(record)}",halign='left'))
                remove=Button(text='✕',size_hint_x=None,width=dp(44))
                remove.bind(on_release=lambda _,r=record,container=records_box:self.confirm_delete_entry(r['id'],container))
                row.add_widget(remove); records_box.add_widget(row)
            root.add_widget(records_box)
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
    def entry(self,eid,v):
        try: date.fromisoformat(v[0]); self.db.run('INSERT INTO entries(exercise_id,workout_date,weight,sets,reps) VALUES(?,?,?,?,?)',(eid,v[0],float(v[1]),int(v[2]),int(v[3]))); self.msg('Запись сохранена')
        except ValueError:self.msg('Проверьте значения')
    def et(self,r): return f"{r['weight']} кг · {r['sets']} × {r['reps']}"
    def grid(self):
        root=BoxLayout(orientation='vertical',padding=dp(7),spacing=dp(5))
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
        root.add_widget(apply)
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
    def choose(self,label,preview=None):
        f=FileChooserListView(filters=['*.png','*.jpg','*.jpeg','*.webp']); p=Popup(title='Картинка',content=f,size_hint=(.95,.9)); f.bind(on_submit=lambda _,s,__ : self.copy(s,label,p,preview)); p.open()
    def copy(self,s,label,p,preview=None):
        if s:
            os.makedirs(os.path.join(self.user_data_dir,'images'),exist_ok=True); d=os.path.join(self.user_data_dir,'images',os.path.basename(s[0])); shutil.copy2(s[0],d); label.text=d
            if preview is not None: preview.source=d; preview.reload()
            p.dismiss()
    def popup(self,title,w):
        self.editor=Popup(title=title,content=w,size_hint=(.94,.9)); self.editor.open()
    def close_modal(self):
        if getattr(self,'editor',None): self.editor.dismiss(); self.editor=None
    def delete(self,what,fn):
        b=BoxLayout(orientation='vertical',padding=dp(10)); b.add_widget(Label(text='Удалить '+what+'?')); p=Popup(title='Подтвердить',content=b,size_hint=(.75,.3)); x=Button(text='Удалить',size_hint_y=None,height=dp(42)); x.bind(on_release=lambda *_:(p.dismiss(),fn(),self.refresh())); b.add_widget(x); p.open()
    def confirm_delete_entry(self,entry_id,container):
        box=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(8))
        box.add_widget(Label(text='Удалить эту запись тренировки?'))
        popup=Popup(title='Подтвердить удаление',content=box,size_hint=(.8,.3))
        button=Button(text='Удалить',size_hint_y=None,height=dp(42))
        def remove(_):
            self.db.run('DELETE FROM entries WHERE id=?',(entry_id,))
            popup.dismiss()
            for child in list(container.children):
                if child.children and any(getattr(item,'text','') == '✕' for item in child.children):
                    container.remove_widget(child)
                    break
        button.bind(on_release=remove); box.add_widget(button); popup.open()
    def msg(self,t): Popup(title='Сообщение',content=Label(text=t),size_hint=(.75,.25)).open()
if __name__=='__main__': Gym().run()
