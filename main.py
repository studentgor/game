import traceback
from kivy.app import App
from kivy.uix.label import Label

class TestApp(App):
    def build(self):
        try:
            import game_core
            msg = "OK! game_core завантажено успішно."
        except Exception:
            msg = traceback.format_exc()
        return Label(text=msg, text_size=(700, None))

if __name__ == "__main__":
    TestApp().run()
