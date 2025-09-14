from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager
from kivymd.app import MDApp
import os
import yaml
from app.data_manager import DataManager

# Import screen classes from the screens module
from app.screens import (
    LoginScreen,
    SignUpScreen,
    DetailsScreen,
    TermsScreen,
    PrivacyScreen,
    ForgotPasswordScreen,
    GuestScreen,
    HomeScreen,
    SettingsScreen,
    ReligionScreen,
    HelpScreen,
    MapsScreen,
    SiteDetailScreen,
    SiteListScreen,
    TempleSelectionScreen,
    ActivityLogScreen,
    FavoritesScreen
)

class DivineMapsApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.locale = 'en'
        self.translations = {}
        self.current_user_id = None
        self.load_translations()
        self.data_manager = DataManager()

    def email_filter(self, substring, from_undo):
        allowed = set(
            "abcdefghijklmnopqrstuvwxyz"
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "0123456789@.-_"
        )
        return ''.join(ch for ch in substring if ch in allowed)

    def load_translations(self):
        # Locate the translations directory relative to this file
        base_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..', 'translations')
        )
        for loc in ('en', 'hi', 'kn'):
            path = os.path.join(base_dir, f"{loc}.yml")
            try:
                with open(path, encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    self.translations[loc] = data or {}
            except Exception as e:
                print(f"Error loading translations for {loc}: {e}")
                self.translations[loc] = {}

    def get_translation(self, key: str) -> str:
        # Fetch text for current locale, fallback to English
        texts = self.translations.get(self.locale, {})
        return texts.get(key, self.translations.get('en', {}).get(key, key))

    def set_locale(self, locale_code: str):
        if locale_code in self.translations:
            self.locale = locale_code
        else:
            self.locale = 'en'
        # Re-call on_pre_enter for screens that define it
        if hasattr(self, 'root') and self.root:
            for screen in self.root.screens:
                on_pre = getattr(screen, 'on_pre_enter', None)
                if callable(on_pre):
                    try:
                        on_pre()
                    except Exception:
                        pass

    def build(self) -> ScreenManager:
        # Path to the directory containing .kv files
        kv_dir = os.path.join(os.path.dirname(__file__), '..', 'ui')

        # Load all your KV layout files
        kv_files = [
            'login', 'signup', 'details', 'terms', 'privacy',
            'forgot', 'home', 'guest', 'settings', 'religion',
            'help', 'maps', 'site_detail', 'site_list',
            'temple_selection', 'activity_log', 'favorites'
        ]
        for name in kv_files:
            try:
                Builder.load_file(os.path.join(kv_dir, f"{name}.kv"))
            except Exception as e:
                print(f"Warning: failed to load KV {name}.kv: {e}")

        # Create screen manager and add screens
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(SignUpScreen(name='signup'))
        sm.add_widget(DetailsScreen(name='details'))
        sm.add_widget(TermsScreen(name='terms'))
        sm.add_widget(PrivacyScreen(name='privacy'))
        sm.add_widget(ForgotPasswordScreen(name='forgot'))
        sm.add_widget(GuestScreen(name='guest'))
        sm.add_widget(HomeScreen(name='home'))
        sm.add_widget(SettingsScreen(name='settings'))
        sm.add_widget(ReligionScreen(name='religion'))
        sm.add_widget(HelpScreen(name='help'))
        sm.add_widget(MapsScreen(name='maps'))
        sm.add_widget(SiteDetailScreen(name='site_detail'))
        sm.add_widget(SiteListScreen(name='site_list'))
        sm.add_widget(TempleSelectionScreen(name='temple_selection'))
        sm.add_widget(ActivityLogScreen(name='activity_log'))
        sm.add_widget(FavoritesScreen(name='favorites'))

        return sm


if __name__ == '__main__':
    DivineMapsApp().run()
