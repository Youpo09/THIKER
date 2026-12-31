# -*- coding: utf-8 -*-
"""
THIKER | ذِكْر
تطبيق أذكار وقرآن للأندرويد باستخدام Kivy.
"""
import json
import os
import sqlite3
import threading
from kivy.app import App
from kivy.lang import Builder
from kivy.clock import Clock
from kivy.properties import StringProperty, NumericProperty, ListProperty
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.metrics import dp
from kivy.utils import platform

try:
    import requests
except Exception:
    requests = None

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def ar(text):
        return get_display(arabic_reshaper.reshape(str(text)))
except Exception:
    def ar(text):
        return str(text)

BG = (0.035, 0.075, 0.065, 1)
PANEL = (0.07, 0.14, 0.12, 1)
GREEN = (0.10, 0.34, 0.25, 1)
GOLD = (0.84, 0.68, 0.36, 1)
WHITE = (0.96, 0.95, 0.89, 1)
MUTED = (0.70, 0.75, 0.70, 1)

KV = r"""
#:import dp kivy.metrics.dp
<GoldButton@Button>:
    background_normal: ''
    background_color: .10, .34, .25, 1
    color: .96, .95, .89, 1
    font_size: '16sp'
    size_hint_y: None
    height: dp(48)
    bold: True
<PanelLabel@Label>:
    color: .96, .95, .89, 1
    halign: 'right'
    valign: 'middle'
    text_size: self.size
<HomeScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: dp(16)
        spacing: dp(12)
        canvas.before:
            Color:
                rgba: .035, .075, .065, 1
            Rectangle:
                pos: self.pos
                size: self.size
        Label:
            text: app.ar('ذِكْر')
            color: .84, .68, .36, 1
            font_size: '38sp'
            bold: True
            size_hint_y: None
            height: dp(65)
        Label:
            text: app.ar('طمأنينةٌ في كل يوم')
            color: .70, .75, .70, 1
            font_size: '16sp'
            size_hint_y: None
            height: dp(30)
        BoxLayout:
            orientation: 'vertical'
            spacing: dp(10)
            GoldButton:
                text: app.ar('أذكار الصباح')
                on_release: app.open_adhkar('أذكار الصباح')
            GoldButton:
                text: app.ar('أذكار المساء')
                on_release: app.open_adhkar('أذكار المساء')
            GoldButton:
                text: app.ar('حصن المسلم - أذكار متنوعة')
                on_release: app.open_adhkar('أذكار متنوعة')
            GoldButton:
                text: app.ar('القرآن الكريم')
                on_release: app.load_surahs()
            GoldButton:
                text: app.ar('متابعة آخر قراءة محفوظة')
                on_release: app.resume_reading()
            GoldButton:
                text: app.ar('المفضلة')
                on_release: app.show_favorites()
        Widget:
            size_hint_y: 1
        Label:
            text: app.ar('اللهم اجعل القرآن ربيع قلوبنا')
            color: .84, .68, .36, 1
            font_size: '14sp'
            size_hint_y: None
            height: dp(35)
<AdhkarScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: dp(14)
        spacing: dp(10)
        canvas.before:
            Color:
                rgba: .035, .075, .065, 1
            Rectangle:
                pos: self.pos
                size: self.size
        BoxLayout:
            size_hint_y: None
            height: dp(48)
            GoldButton:
                text: app.ar('الرئيسية')
                size_hint_x: .32
                on_release: app.go_home()
            Label:
                text: root.category
                color: .84, .68, .36, 1
                font_size: '20sp'
                bold: True
        ScrollView:
            do_scroll_x: False
            GridLayout:
                id: adhkar_list
                cols: 1
                spacing: dp(12)
                size_hint_y: None
                height: self.minimum_height
<ReaderScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: dp(12)
        spacing: dp(10)
        canvas.before:
            Color:
                rgba: .035, .075, .065, 1
            Rectangle:
                pos: self.pos
                size: self.size
        BoxLayout:
            size_hint_y: None
            height: dp(48)
            GoldButton:
                text: app.ar('رجوع')
                size_hint_x: .25
                on_release: app.go_home()
            Label:
                text: root.heading
                color: .84, .68, .36, 1
                font_size: '18sp'
        BoxLayout:
            size_hint_y: None
            height: dp(44)
            spacing: dp(8)
            GoldButton:
                text: app.ar('حفظ موضع القراءة')
                on_release: app.save_reading_position()
            GoldButton:
                text: app.ar('متابعة القراءة')
                on_release: app.resume_reading()
        ScrollView:
            do_scroll_x: False
            GridLayout:
                id: reader_list
                cols: 1
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
"""

class HomeScreen(Screen):
    pass

class AdhkarScreen(Screen):
    category = StringProperty("")

class ReaderScreen(Screen):
    heading = StringProperty("القرآن الكريم")

class ThikerApp(App):
    def build(self):
        self.title = "THIKER - ذِكْر"
        self.db_path = os.path.join(self.user_data_dir, "thiker.db")
        self.init_db()
        Builder.load_string(KV)
        self.sm = ScreenManager()
        self.sm.add_widget(HomeScreen(name="home"))
        self.sm.add_widget(AdhkarScreen(name="adhkar"))
        self.sm.add_widget(ReaderScreen(name="reader"))
        self.adhkar = self.read_adhkar()
        self.current_surah_number = None
        self.current_surah_name = ""
        self.current_ayah_number = 1
        return self.sm

    def ar(self, value):
        return ar(value)

    def init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with sqlite3.connect(self.db_path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS favorites
                          (text TEXT PRIMARY KEY, category TEXT, source TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS progress
                          (key TEXT PRIMARY KEY, value TEXT)""")

    def read_adhkar(self):
        path = os.path.join(os.path.dirname(__file__), "data", "adhkar.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def go_home(self):
        self.sm.current = "home"

    def open_adhkar(self, category):
        screen = self.sm.get_screen("adhkar")
        screen.category = self.ar(category)
        box = screen.ids.adhkar_list
        box.clear_widgets()
        items = self.adhkar.get(category, [])
        for item in items:
            self.add_dhikr_card(box, item, category)
        self.sm.current = "adhkar"

    def add_dhikr_card(self, parent, item, category):
        card = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8),
                         size_hint_y=None, height=dp(220))
        with card.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(*PANEL)
            card.bg = RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(14)])
        def update_bg(*_):
            card.bg.pos, card.bg.size = card.pos, card.size
        card.bind(pos=update_bg, size=update_bg)
        txt = Label(text=self.ar(item["text"]), color=WHITE, halign="right",
                    valign="middle", text_size=(None, None), font_size="18sp")
        txt.bind(size=lambda w, s: setattr(w, "text_size", (s[0]-dp(8), None)))
        card.add_widget(txt)
        source = Label(text=self.ar("المصدر: " + item.get("source", "يرجى التحقق")) +
                       "   |   " + self.ar("التكرار: ") + str(item.get("count", 1)),
                       color=GOLD, font_size="12sp", size_hint_y=None, height=dp(25))
        card.add_widget(source)
        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        count = {"value": 0}
        counter = Button(text="0 / " + str(item.get("count", 1)),
                         background_normal="", background_color=GREEN, color=WHITE)
        def tap(*_):
            count["value"] = min(count["value"] + 1, int(item.get("count", 1)))
            counter.text = f'{count["value"]} / {item.get("count", 1)}'
            if count["value"] >= int(item.get("count", 1)):
                counter.text = self.ar("اكتمل ✓")
        counter.bind(on_release=tap)
        fav = Button(text=self.ar("☆ حفظ"), background_normal="",
                     background_color=(0.35, 0.25, 0.10, 1), color=WHITE)
        fav.bind(on_release=lambda *_: self.add_favorite(item, category))
        row.add_widget(counter)
        row.add_widget(fav)
        card.add_widget(row)
        parent.add_widget(card)

    def add_favorite(self, item, category):
        with sqlite3.connect(self.db_path) as db:
            db.execute("INSERT OR REPLACE INTO favorites VALUES (?, ?, ?)",
                       (item["text"], category, item.get("source", "")))
        self.popup("تم الحفظ", "أُضيف الذكر إلى المفضلة.")

    def show_favorites(self):
        screen = self.sm.get_screen("reader")
        screen.heading = self.ar("الأذكار المحفوظة")
        box = screen.ids.reader_list
        box.clear_widgets()
        with sqlite3.connect(self.db_path) as db:
            rows = db.execute("SELECT text, category, source FROM favorites").fetchall()
        if not rows:
            self.add_text(box, "لا توجد أذكار محفوظة حتى الآن.")
        for text, category, source in rows:
            self.add_text(box, text + "\n\n" + category + " | " + source)
        self.sm.current = "reader"

    def load_surahs(self):
        screen = self.sm.get_screen("reader")
        screen.heading = self.ar("سور القرآن الكريم")
        box = screen.ids.reader_list
        box.clear_widgets()
        self.add_text(box, "جارٍ تحميل فهرس السور...")
        self.sm.current = "reader"
        threading.Thread(target=self.fetch_surahs, daemon=True).start()

    def fetch_surahs(self):
        try:
            if requests is None:
                raise RuntimeError("مكتبة requests غير مثبتة")
            response = requests.get("https://api.alquran.cloud/v1/surah", timeout=20)
            response.raise_for_status()
            data = response.json()["data"]
            Clock.schedule_once(lambda dt: self.render_surahs(data), 0)
        except Exception as exc:
            Clock.schedule_once(lambda dt: self.show_network_error(str(exc)), 0)

    def render_surahs(self, surahs):
        box = self.sm.get_screen("reader").ids.reader_list
        box.clear_widgets()
        for s in surahs:
            btn = Button(
                text=self.ar(f'{s["number"]}. {s["name"]}   •   {s["numberOfAyahs"]} آية'),
                size_hint_y=None, height=dp(52), background_normal="",
                background_color=PANEL, color=WHITE, font_size="16sp")
            btn.bind(on_release=lambda _, n=s["number"], name=s["name"]: self.load_surah(n, name))
            box.add_widget(btn)

    def load_surah(self, number, name, start_ayah=1):
        self.current_surah_number = int(number)
        self.current_surah_name = str(name)
        self.current_ayah_number = max(1, int(start_ayah))
        screen = self.sm.get_screen("reader")
        screen.heading = self.ar(name)
        box = screen.ids.reader_list
        box.clear_widgets()
        self.add_text(box, "جارٍ تحميل السورة...")
        threading.Thread(target=self.fetch_surah, args=(number,), daemon=True).start()

    def save_reading_position(self):
        if not self.current_surah_number:
            self.popup("لا يوجد موضع قراءة", "افتح سورة وحدد آية أولاً، ثم احفظ موضع القراءة.")
            return
        payload = {
            "surah_number": self.current_surah_number,
            "surah_name": self.current_surah_name,
            "ayah_number": self.current_ayah_number
        }
        with sqlite3.connect(self.db_path) as db:
            db.execute("INSERT OR REPLACE INTO progress (key, value) VALUES (?, ?)",
                       ("quran_position", json.dumps(payload, ensure_ascii=False)))
        self.popup("تم حفظ موضع القراءة", f"{self.current_surah_name} - الآية {self.current_ayah_number}")

    def resume_reading(self):
        with sqlite3.connect(self.db_path) as db:
            row = db.execute("SELECT value FROM progress WHERE key=?", ("quran_position",)).fetchone()
        if not row:
            self.popup("لا يوجد حفظ سابق", "اقرأ آية ثم اضغط حفظ موضع القراءة.")
            return
        try:
            position = json.loads(row[0])
            self.load_surah(position["surah_number"], position["surah_name"], position["ayah_number"])
            self.sm.current = "reader"
        except (ValueError, KeyError, TypeError):
            self.popup("تعذر استعادة الموضع", "بيانات الحفظ غير صالحة. احفظ موضعاً جديداً.")

    def fetch_surah(self, number):
        try:
            response = requests.get(f"https://api.alquran.cloud/v1/surah/{number}/quran-uthmani", timeout=25)
            response.raise_for_status()
            ayahs = response.json()["data"]["ayahs"]
            Clock.schedule_once(lambda dt: self.render_ayahs(ayahs), 0)
        except Exception as exc:
            Clock.schedule_once(lambda dt: self.show_network_error(str(exc)), 0)

    def render_ayahs(self, ayahs):
        box = self.sm.get_screen("reader").ids.reader_list
        box.clear_widgets()
        saved = self.get_saved_position()
        for a in ayahs:
            ayah_no = int(a["numberInSurah"])
            marker = "  ★" if (saved and saved.get("surah_number") == self.current_surah_number
                                 and saved.get("ayah_number") == ayah_no) else ""
            row = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(125),
                            spacing=dp(4), padding=(dp(6), dp(4)))
            verse = Button(text=self.ar(a["text"] + f'  ﴿{ayah_no}﴾' + marker),
                           size_hint_y=None, height=dp(82), background_normal="",
                           background_color=PANEL, color=WHITE, font_size="22sp",
                           halign="right", valign="middle")
            verse.bind(size=lambda w, size: setattr(w, "text_size", (size[0]-dp(18), None)))
            verse.bind(on_release=lambda _, n=ayah_no: self.select_ayah(n))
            hint = Label(text=self.ar("اضغط على الآية لتحديد موضع الحفظ"),
                         color=GOLD, font_size="11sp", size_hint_y=None, height=dp(25))
            row.add_widget(verse)
            row.add_widget(hint)
            box.add_widget(row)

    def select_ayah(self, ayah_number):
        self.current_ayah_number = int(ayah_number)
        self.popup("تم تحديد الآية", f"الآية {self.current_ayah_number}. اضغط حفظ موضع القراءة لتخزينها.")

    def get_saved_position(self):
        with sqlite3.connect(self.db_path) as db:
            row = db.execute("SELECT value FROM progress WHERE key=?", ("quran_position",)).fetchone()
        if not row:
            return None
        try:
            return json.loads(row[0])
        except (ValueError, TypeError):
            return None

    def add_text(self, parent, text, font_size="17sp"):
        lbl = Label(text=self.ar(text), color=WHITE, font_size=font_size,
                    halign="right", valign="middle", size_hint_y=None,
                    height=dp(110), padding=(dp(10), dp(8)))
        lbl.bind(width=lambda w, v: setattr(w, "text_size", (v-dp(20), None)))
        lbl.bind(texture_size=lambda w, v: setattr(w, "height", max(dp(75), v[1]+dp(25))))
        parent.add_widget(lbl)

    def show_network_error(self, message):
        self.popup("تعذر الاتصال", "تحقق من الإنترنت ثم حاول مجدداً.\n" + message[:180])

    def popup(self, title, message):
        content = BoxLayout(orientation="vertical", padding=dp(15), spacing=dp(10))
        content.add_widget(Label(text=self.ar(message), color=WHITE, halign="center"))
        btn = Button(text=self.ar("حسناً"), size_hint_y=None, height=dp(45),
                     background_normal="", background_color=GREEN)
        content.add_widget(btn)
        pop = Popup(title=self.ar(title), content=content, size_hint=(.85, .4))
        btn.bind(on_release=pop.dismiss)
        pop.open()

if __name__ == "__main__":
    ThikerApp().run()
