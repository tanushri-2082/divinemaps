# app/screens.py

import hashlib
from datetime import datetime
import os

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.resources import resource_find
from kivy.clock import Clock
from kivy.properties import BooleanProperty, ListProperty

from kivy_garden.mapview import MapView, MapMarkerPopup

from kivymd.app import MDApp
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.pickers import MDDatePicker
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.list import OneLineListItem
from kivymd.uix.label import MDIcon
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.label import MDLabel

from app.religion_data import RELIGION_CONTENT

from app.data_manager import (
    validate_user_credentials, register_user, get_user_by_email,
    update_password, update_user_details, update_user_religion,
    fetch_sites_by_religion, fetch_all_sites,
    submit_rating, submit_feedback, get_user_by_id,
    toggle_explore_mode, update_user_address,
    add_favorite, remove_favorite, fetch_favorites,
    update_username, fetch_combined_user_activity
)


# Small helpers
def get_favorites():
    app = App.get_running_app()
    return fetch_favorites(app.current_user_id)


def add_to_favorites(site_name, parent_layout):
    app = App.get_running_app()
    add_favorite(app.current_user_id, site_name)

    content = BoxLayout(orientation='vertical', spacing=10, padding=10)
    content.add_widget(Label(
        text=f"{site_name} has been added to your favorites",
        color=(0, 0, 0, 1),
        halign='center',
        valign='middle'
    ))

    btn_layout = BoxLayout(size_hint_y=None, height=40, spacing=10)
    undo_btn = MDRaisedButton(text="Undo")
    view_btn = MDRaisedButton(text="View Favorites")

    btn_layout.add_widget(undo_btn)
    btn_layout.add_widget(view_btn)
    content.add_widget(btn_layout)

    popup = Popup(title="Added to Favorites", content=content, size_hint=(0.6, 0.3))

    def undo_action(instance):
        remove_favorite(app.current_user_id, site_name)
        popup.dismiss()

    def go_to_favs(instance):
        popup.dismiss()
        try:
            parent_layout.manager.current = 'favorites'
        except Exception:
            pass

    undo_btn.bind(on_release=undo_action)
    view_btn.bind(on_release=go_to_favs)
    popup.open()


# Screens
class FavoritesScreen(Screen):
    def on_pre_enter(self):
        self.refresh_favorites()

    def refresh_favorites(self):
        try:
            self.ids.fav_list.clear_widgets()
        except Exception:
            return

        app = App.get_running_app()
        favs = []
        try:
            favs = fetch_favorites(app.current_user_id) or []
        except Exception:
            favs = []

        for site in favs:
            item = BoxLayout(orientation='horizontal', size_hint_y=None, height=60, spacing=10,
                             padding=[10, 10, 10, 10])

            site_label = Label(text=site, color=(0, 0, 0, 1), halign='left', valign='middle', size_hint=(0.7, 1))
            site_label.bind(size=site_label.setter('text_size'))

            delete_btn = MDRaisedButton(text="Delete", size_hint=(0.3, 1))
            delete_btn.bind(on_release=lambda btn, s=site: self.remove_fav(s))

            item.add_widget(site_label)
            item.add_widget(delete_btn)
            try:
                self.ids.fav_list.add_widget(item)
            except Exception:
                pass

    def remove_fav(self, site):
        app = App.get_running_app()
        remove_favorite(app.current_user_id, site)
        self.refresh_favorites()

    def clear_all(self):
        app = App.get_running_app()
        for site in fetch_favorites(app.current_user_id):
            remove_favorite(app.current_user_id, site)
        self.refresh_favorites()


class LoginScreen(Screen):
    def on_pre_enter(self):
        self.update_translations()

    def update_translations(self):
        app = App.get_running_app()
        try:
            lang = app.locale
        except AttributeError:
            lang = 'en'

        hi = resource_find('data/fonts/NotoSansDevanagari-Regular.ttf')
        kn = resource_find('data/fonts/NotoSansKannada-Regular.ttf')
        en = resource_find('data/fonts/Roboto-Regular.ttf')
        font = {'hi': hi, 'kn': kn}.get(lang, en)

        try:
            if 'username_input' in self.ids:
                self.ids.username_input.hint_text = app.get_translation('Enter username')
                self.ids.username_input.font_name = font
            if 'password_input' in self.ids:
                self.ids.password_input.hint_text = app.get_translation('Enter password')
                self.ids.password_input.font_name = font
            if 'login_button' in self.ids:
                self.ids.login_button.text = app.get_translation('Login')
        except Exception:
            pass

    def do_login(self, username, password):
        app = App.get_running_app()
        if not username or not password:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('All fields required')),
                size_hint=(0.6, 0.4)
            ).open()
            return

        pw_hash = hashlib.sha256((password or '').encode()).hexdigest()
        user = validate_user_credentials(username, pw_hash)
        if user:
            app.current_user_id = user['user_id']
            self.manager.current = 'home'
        else:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('Invalid credentials')),
                size_hint=(0.6, 0.4)
            ).open()

    def go_to_signup(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'signup'

    def go_to_forgot(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'forgot'

    def continue_as_guest(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'guest'

    def open_terms(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'terms'

    def open_privacy(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'privacy'


class TermsScreen(Screen):
    def go_back(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'login'


class PrivacyScreen(Screen):
    def go_back(self):
        self.manager.transition.direction = 'right'
        self.manager.current = 'login'


class SignUpScreen(Screen):
    question_list = ListProperty([
        "What is your mother's maiden name?",
        "What was your first pet’s name?",
        "What is your favorite teacher’s name?"
    ])

    def on_pre_enter(self):
        app = App.get_running_app()
        try:
            if 'signup_title' in self.ids:
                self.ids.signup_title.text = app.get_translation('Sign Up')
            if 'username_input' in self.ids:
                self.ids.username_input.hint_text = app.get_translation('Enter username')
            if 'email_input' in self.ids:
                self.ids.email_input.hint_text = app.get_translation('Enter email')
            if 'password_input' in self.ids:
                self.ids.password_input.hint_text = app.get_translation('Enter password')
            if 'confirm_password_input' in self.ids:
                self.ids.confirm_password_input.hint_text = app.get_translation('Re-enter password')
            if 'signup_button' in self.ids:
                self.ids.signup_button.text = app.get_translation('Sign Up')
            if 'security_question_spinner' in self.ids:
                questions = [
                    'What was the name of your first pet?',
                    'What was your childhood nickname?',
                    'On which street did you grow up?',
                    'What was the name of your elementary school?',
                    'Where did you go on your first vacation?',
                    'What is the name of your best friend from childhood?',
                    'What was the name of your favorite teacher?'
                ]
                self.ids.security_question_spinner.values = questions
                self.ids.security_question_spinner.text = questions[0] if questions else ''
        except Exception:
            pass

    def go_back(self):
        self.manager.transition.direction = 'right'
        self.manager.current = 'login'

    def on_signup_button(self):
        app = App.get_running_app()
        username = (self.ids.username_input.text or '').strip()
        email = (self.ids.email_input.text or '').strip()
        password = self.ids.password_input.text or ''
        confirm = self.ids.confirm_password_input.text or ''
        security_question = (self.ids.security_question_spinner.text or '').strip()
        security_answer = (self.ids.security_answer_input.text or '').strip()

        if not (username and email and password and confirm):
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('All fields required')),
                size_hint=(0.6, 0.4)
            ).open()
            return
        if password != confirm:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('Passwords do not match')),
                size_hint=(0.6, 0.4)
            ).open()
            return
        if len(password) < 6:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('Password must be at least 6 characters.')),
                size_hint=(0.6, 0.4)
            ).open()
            return
        if not security_answer:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('Security answer required')),
                size_hint=(0.6, 0.4)
            ).open()
            return

        pw_hash = hashlib.sha256(password.encode()).hexdigest()

        res = register_user(username, email, pw_hash, security_question, security_answer)
        if res.get('success'):
            app.current_user_id = res['user_id']
            self.manager.transition.direction = 'left'
            self.manager.current = 'details'
        else:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=res.get('error', '')),
                size_hint=(0.6, 0.4)
            ).open()


class ForgotPasswordScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_user = None
        self.step = 1

    def on_reset_button(self):
        app = App.get_running_app()

        if not hasattr(self, 'step') or self.step == 1:
            email = (self.ids.email_input.text or '').strip()
            if not email:
                Popup(
                    title=app.get_translation('Error'),
                    content=Label(text=app.get_translation('Email is required')),
                    size_hint=(0.6, 0.4)
                ).open()
                return

            user = get_user_by_email(email)
            if not user:
                Popup(
                    title=app.get_translation('Error'),
                    content=Label(text=app.get_translation('Email not found')),
                    size_hint=(0.6, 0.4)
                ).open()
                return

            self.current_user = user
            self.step = 2
            try:
                self.ids.security_question_label.text = user.get('security_question', '')
                self.ids.security_question_label.opacity = 1
                self.ids.security_answer_input.opacity = 1
                self.ids.security_answer_input.disabled = False
            except Exception:
                pass
            return

        if self.step == 2:
            user_answer = (self.ids.security_answer_input.text or '').strip().lower()
            stored_answer = (self.current_user.get('security_answer') or '').lower()

            if user_answer != stored_answer:
                Popup(
                    title=app.get_translation('Error'),
                    content=Label(text=app.get_translation('Security answer incorrect')),
                    size_hint=(0.6, 0.4)
                ).open()
                return

            self.step = 3
            try:
                self.ids.new_password_input.opacity = 1
                self.ids.new_password_input.disabled = False
                self.ids.confirm_new_password_input.opacity = 1
                self.ids.confirm_new_password_input.disabled = False
                self.ids.reset_button.text = app.get_translation('Reset Password')
            except Exception:
                pass
            return

        if self.step == 3:
            new_password = self.ids.new_password_input.text or ''
            confirm_new_password = self.ids.confirm_new_password_input.text or ''

            if not new_password:
                Popup(
                    title=app.get_translation('Error'),
                    content=Label(text=app.get_translation('Password is required')),
                    size_hint=(0.6, 0.4)
                ).open()
                return

            if new_password != confirm_new_password:
                Popup(
                    title=app.get_translation('Error'),
                    content=Label(text=app.get_translation('Passwords do not match')),
                    size_hint=(0.6, 0.4)
                ).open()
                return

            if len(new_password) < 6:
                Popup(
                    title=app.get_translation('Error'),
                    content=Label(text=app.get_translation('Password must be at least 6 characters')),
                    size_hint=(0.6, 0.4)
                ).open()
                return

            pw_hash = hashlib.sha256(new_password.encode()).hexdigest()
            result = update_password(self.current_user.get('email'), pw_hash)

            if result.get("success"):
                Popup(
                    title=app.get_translation('Success'),
                    content=Label(text=app.get_translation('Password reset successful')),
                    size_hint=(0.6, 0.4)
                ).open()
                self.manager.transition.direction = 'right'
                self.manager.current = 'login'
            else:
                Popup(
                    title=app.get_translation('Error'),
                    content=Label(text=app.get_translation('Password reset failed: ') + result.get('error', '')),
                    size_hint=(0.6, 0.4)
                ).open()

    def go_back(self):
        self.manager.transition.direction = 'right'
        self.manager.current = 'login'


class DetailsScreen(Screen):
    available_religions = ListProperty([
        "Hinduism", "Christianity", "Islam", "Buddhism", "Jainism", "Sikhism"
    ])

    def on_pre_enter(self):
        app = App.get_running_app()
        try:
            self.ids.address_input.text = ''
            self.ids.address_input.hint_text = app.get_translation('Enter address')
            self.ids.dob_input.text = ''
            self.ids.dob_input.hint_text = app.get_translation('YYYY-MM-DD')
            self.ids.dob_input.readonly = False
            religions = [
                'Sikhism', 'Islam', 'Christianity',
                'Jainism', 'Hinduism', 'Buddhism',
                'Atheist', 'No Preference'
            ]
            spinner = self.ids.religion_spinner
            spinner.values = [app.get_translation(r) for r in religions]
            spinner.text = app.get_translation('Select Religion')
            if hasattr(self, '_bind_form_fields'):
                Clock.schedule_once(lambda dt: self._bind_form_fields())
            else:
                Clock.schedule_once(lambda dt: self._bind_form_fields())
        except Exception:
            pass

    def _bind_form_fields(self):
        try:
            if 'address_input' in self.ids:
                self.ids.address_input.bind(text=self.check_form)
            if 'dob_input' in self.ids:
                self.ids.dob_input.bind(text=self.check_form)
            if 'religion_spinner' in self.ids:
                self.ids.religion_spinner.bind(text=self.check_form)
            self.check_form()
        except Exception:
            pass

    def check_form(self, *args):
        app = MDApp.get_running_app()
        address = (self.ids.address_input.text or '').strip()
        dob = (self.ids.dob_input.text or '').strip()
        religion = (self.ids.religion_spinner.text or '').strip()
        select_religion_text = app.get_translation('Select Religion')
        valid = False
        if address and dob and religion and religion != select_religion_text:
            try:
                datetime.strptime(dob, '%Y-%m-%d')
                valid = True
            except Exception:
                valid = False

        btn = self.ids.get('continue_button')
        if not btn:
            return

        btn.disabled = not valid
        try:
            if valid:
                btn.md_bg_color = [0.9, 0.5, 0.2, 1]
            else:
                btn.md_bg_color = [0.5, 0.5, 0.5, 1]
        except Exception:
            try:
                if valid:
                    btn.background_color = [0.9, 0.5, 0.2, 1]
                else:
                    btn.background_color = [0.5, 0.5, 0.5, 1]
            except Exception:
                pass

    def open_date_picker(self):
        today = datetime.today()
        date_dialog = MDDatePicker(
            year=today.year,
            month=today.month,
            day=today.day
        )
        date_dialog.bind(on_save=self.on_save, on_cancel=self.on_cancel)
        date_dialog.open()

    def on_save(self, instance, value, date_range):
        try:
            self.ids.dob_input.text = value.strftime('%Y-%m-%d')
        except Exception:
            pass

    def on_cancel(self, instance, value):
        pass

    def submit_form(self):
        app = App.get_running_app()
        address = (self.ids.address_input.text or '').strip()
        raw_dob = (self.ids.dob_input.text or '').strip()
        dob = raw_dob.replace('/', '-')
        religion = (self.ids.religion_spinner.text or '').strip()

        if not (address and dob and religion and religion != app.get_translation('Select Religion')):
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('All fields required')),
                size_hint=(0.6, 0.4)
            ).open()
            return

        try:
            datetime.strptime(dob, '%Y-%m-%d')
        except ValueError:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('Invalid date format. Use YYYY-MM-DD or YYYY/MM/DD')),
                size_hint=(0.6, 0.4)
            ).open()
            return

        if not getattr(app, 'current_user_id', None):
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('User not found. Please login again.')),
                size_hint=(0.6, 0.4)
            ).open()
            self.manager.current = 'login'
            return

        user_id = app.current_user_id
        res = update_user_details(user_id, address, dob, religion)
        if res.get('success'):
            Popup(
                title=app.get_translation('Success'),
                content=Label(text=app.get_translation('Details saved!')),
                size_hint=(0.6, 0.4)
            ).open()
            self.manager.current = 'home'
        else:
            Popup(
                title=app.get_translation('Error'),
                content=Label(text=app.get_translation('Could not save details: ') + res.get('error', '')),
                size_hint=(0.6, 0.4)
            ).open()

    def go_back(self):
        self.manager.transition.direction = 'right'
        self.manager.current = 'signup'


class GuestScreen(Screen):
    def explore_as_guest(self):
        app = App.get_running_app()
        app.is_guest = True
        self.manager.current = 'home'
        Popup(
            title=app.get_translation('Guest Mode'),
            content=Label(text=app.get_translation('Exploring in guest mode with limited features')),
            size_hint=(0.7, 0.2)
        ).open()

    def go_to_signup(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'signup'

    def go_back(self):
        self.manager.transition.direction = 'right'
        self.manager.current = 'login'


class HomeScreen(Screen):
    def get_translation(self, key):
        app = App.get_running_app()
        try:
            return app.get_translation(key)
        except Exception:
            return key

    def go_to_settings(self, *args):
        # Navigate to settings if possible
        try:
            if getattr(self, 'manager', None):
                self.manager.transition.direction = 'left'
                self.manager.current = 'settings'
                return
        except Exception as e:
            print("HomeScreen.go_to_settings: manager navigation failed:", e)

        # fallback
        app = App.get_running_app()
        if getattr(app, 'root', None) and hasattr(app.root, 'current'):
            try:
                app.root.current = 'settings'
            except Exception as e:
                print("HomeScreen.go_to_settings fallback failed:", e)

    def go_to_favorites(self, *args):
        # Only allow if logged-in
        app = App.get_running_app()
        if not getattr(app, 'current_user_id', None):
            self.show_popup("Error", "Please login to view favorites")
            return
        try:
            if getattr(self, 'manager', None):
                self.manager.transition.direction = 'left'
                self.manager.current = 'favorites'
                return
        except Exception as e:
            print("HomeScreen.go_to_favorites: manager navigation failed:", e)

        if getattr(app, 'root', None) and hasattr(app.root, 'current'):
            try:
                app.root.current = 'favorites'
            except Exception as e:
                print("HomeScreen.go_to_favorites fallback failed:", e)

    def go_to_planner(self, *args):
        """
        Called from KV when planner button tapped.
        If you have a 'planner' screen in your ScreenManager this will navigate there.
        If not present, it will print a debug message.
        """
        try:
            print("HomeScreen: go_to_planner called")
            if getattr(self, 'manager', None):
                # change direction and screen if planner exists
                try:
                    if 'planner' in [s.name for s in self.manager.screens]:
                        self.manager.transition.direction = 'left'
                        self.manager.current = 'planner'
                    else:
                        print("HomeScreen.go_to_planner: 'planner' screen not found.")
                except Exception as e:
                    print("HomeScreen.go_to_planner manager error:", e)
            else:
                print("HomeScreen.go_to_planner: no manager, cannot navigate.")
        except Exception as e:
            print("HomeScreen.go_to_planner unexpected error:", e)

    def go_to_log(self, *args):
        """
        Navigate to the Activity / Log screen. KV expects this method.
        This navigates to a screen named 'activity_log' — change the name if your app uses a different one.
        """
        try:
            print("HomeScreen: go_to_log called")
            if getattr(self, 'manager', None):
                # prefer manager-based navigation
                if 'activity_log' in [s.name for s in self.manager.screens]:
                    self.manager.transition.direction = 'left'
                    self.manager.current = 'activity_log'
                else:
                    # fallback: directly set root if it contains the screen
                    print("HomeScreen.go_to_log: 'activity_log' not found in this manager.")
                    app = App.get_running_app()
                    if getattr(app, 'root', None) and hasattr(app.root, 'current'):
                        try:
                            app.root.current = 'activity_log'
                        except Exception as e:
                            print("HomeScreen.go_to_log fallback failed:", e)
            else:
                print("HomeScreen.go_to_log: no manager available for navigation.")
        except Exception as e:
            print("HomeScreen.go_to_log unexpected error:", e)

    def show_user_profile(self):
        app = App.get_running_app()

        if not getattr(app, 'current_user_id', None):
            self.show_popup("Error", "User not logged in")
            return

        user = get_user_by_id(app.current_user_id)
        if not user:
            self.show_popup("Error", "Could not fetch user info")
            return

        scroll = ScrollView(size_hint=(1, 1))
        inner = BoxLayout(orientation='vertical', size_hint_y=None, padding=[30, 20, 30, 20], spacing=20)
        inner.bind(minimum_height=inner.setter('height'))

        details = [
            f"Username: {user.get('username')}",
            f"Email: {user.get('email')}",
            f"Address: {user.get('address') or 'N/A'}",
            f"DOB: {user.get('dob') or 'N/A'}",
            f"Religion: {user.get('religion') or 'N/A'}",
            f"Role: {user.get('role') or 'User'}",
        ]

        for line in details:
            lbl = Label(
                text=line,
                size_hint_y=None,
                height=40,
                halign='left',
                valign='middle',
                font_size='18sp'
            )
            lbl.bind(size=lambda label, _: setattr(label, 'text_size', (label.width, None)))
            inner.add_widget(lbl)

        scroll.add_widget(inner)

        avatar = MDIcon(
            icon="account-circle",
            halign="center",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            font_size="96sp",
            size_hint=(1, None),
            height=120
        )

        close_btn = Button(
            text="Close",
            size_hint=(None, None),
            size=(200, 50),
            pos_hint={'center_x': 0.5},
            font_size='18sp'
        )

        main = BoxLayout(orientation='vertical', spacing=10, padding=10)
        main.add_widget(avatar)
        main.add_widget(scroll)
        main.add_widget(close_btn)

        popup = Popup(
            title="User Profile",
            content=main,
            size_hint=(0.7, 0.7),
            auto_dismiss=False
        )

        close_btn.bind(on_release=popup.dismiss)
        popup.open()

    def go_back(self):
        # Robust back navigation — send to home
        try:
            if getattr(self, 'manager', None):
                self.manager.transition.direction = 'right'
                self.manager.current = 'home'
                return
        except Exception as e:
            print("HomeScreen.go_back manager navigation failed:", e)

        app = App.get_running_app()
        if getattr(app, 'root', None) and hasattr(app.root, 'current'):
            try:
                app.root.current = 'home'
            except Exception as e:
                print("HomeScreen.go_back fallback failed:", e)

    def show_popup(self, title, message):
        Popup(title=title, content=Label(text=message), size_hint=(0.6, 0.4)).open()


class ReligionScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_religion = 'No Preference'
        self.menu = None

    def on_pre_enter(self, *args):
        app = App.get_running_app()
        try:
            if getattr(app, 'current_user_id', None):
                user = get_user_by_id(app.current_user_id)
                if user:
                    self.current_religion = user.get('religion', 'No Preference')
        except Exception:
            pass
        self.update_content()
        self.update_translations()

    def update_translations(self):
        app = App.get_running_app()
        try:
            if 'title_label' in self.ids:
                self.ids.title_label.text = app.get_translation('Religious Information')
            if 'change_button' in self.ids:
                self.ids.change_button.text = app.get_translation('Change Religion')
            if 'settings_button' in self.ids:
                self.ids.settings_button.text = app.get_translation('Settings')
        except Exception:
            pass

    def update_content(self):
        app = App.get_running_app()
        content = RELIGION_CONTENT.get(self.current_religion,
            f"Information for {self.current_religion} is not available."
        )
        try:
            sites = fetch_sites_by_religion(self.current_religion) or []
        except Exception:
            sites = []

        if sites:
            content += "\n\n[b]Nearby Places of Worship:[/b]\n"
            for s in sites:
                content += f"\n• [b]{s.get('name', '')}[/b]\n"
                content += f"  {s.get('location', '')}\n"
                content += f"  {s.get('description', '')}\n"
                if s.get('entry_fee'):
                    content += f"  Entry: {s.get('entry_fee')}\n"

        try:
            self.ids.content_label.text = content
        except Exception:
            pass

    def open_religion_menu(self):
        app = App.get_running_app()
        religions = [
            'Sikhism', 'Islam', 'Christianity',
            'Jainism', 'Hinduism', 'Buddhism',
            'Atheist', 'No Preference'
        ]

        menu_items = [
            {
                "text": app.get_translation(religion),
                "viewclass": "OneLineListItem",
                "on_release": lambda x=religion: self.change_religion(x),
            } for religion in religions
        ]

        if self.menu:
            try:
                self.menu.dismiss()
            except Exception:
                pass

        caller = self.ids.get('change_button')
        if not caller:
            return

        self.menu = MDDropdownMenu(
            caller=caller,
            items=menu_items,
            width_mult=4,
        )
        self.menu.open()

    def change_religion(self, new_religion):
        app = App.get_running_app()
        if getattr(app, 'current_user_id', None):
            result = update_user_religion(app.current_user_id, new_religion)
            if result.get('success'):
                self.current_religion = new_religion
                self.update_content()
                self.show_popup(
                    app.get_translation('Success'),
                    app.get_translation('Religion updated')
                )
            else:
                self.show_popup(
                    app.get_translation('Error'),
                    app.get_translation('Failed to update religion')
                )

    def show_popup(self, title, message):
        Popup(
            title=title,
            content=Label(text=message),
            size_hint=(0.6, 0.4)
        ).open()

    def go_back(self):
        self.manager.transition.direction = 'left'
        self.manager.current = 'settings'


class SettingsScreen(Screen):
    explore_mode = BooleanProperty(False)

    def on_pre_enter(self):
        app = App.get_running_app()
        try:
            if getattr(app, 'current_user_id', None):
                user = get_user_by_id(app.current_user_id)
                if user:
                    self.explore_mode = user.get('explore_mode', False)
                    if 'explore_mode_toggle' in self.ids:
                        self.ids.explore_mode_toggle.state = 'down' if self.explore_mode else 'normal'
                        self.ids.explore_mode_toggle.text = f'Explore Mode: {"ON" if self.explore_mode else "OFF"}'
        except Exception:
            pass

    def toggle_explore_mode(self, state):
        self.explore_mode = state == 'down'
        if 'explore_mode_toggle' in self.ids:
            self.ids.explore_mode_toggle.text = f'Explore Mode: {"ON" if self.explore_mode else "OFF"}'

        app = App.get_running_app()
        if getattr(app, 'current_user_id', None):
            result = toggle_explore_mode(app.current_user_id, self.explore_mode)
            if not result.get('success'):
                self.show_popup("Error", result.get('error', 'Failed to update explore mode'))

    def show_address_dialog(self):
        app = App.get_running_app()
        current_address = ""
        try:
            if getattr(app, 'current_user_id', None):
                user = get_user_by_id(app.current_user_id)
                if user:
                    current_address = user.get('address') or ''
        except Exception:
            current_address = ""

        content = BoxLayout(orientation='vertical', spacing=10, padding=10)
        address_input = TextInput(
            hint_text='Enter your full address',
            text=current_address or '',
            multiline=True,
            size_hint_y=0.7
        )

        content.add_widget(address_input)

        dialog = Popup(
            title='Change Address',
            content=content,
            size_hint=(0.8, 0.5)
        )

        def save_address(instance):
            new_address = (address_input.text or '').strip()
            if not new_address:
                self.show_popup("Error", "Address cannot be empty")
                return

            if getattr(app, 'current_user_id', None):
                result = update_user_address(app.current_user_id, new_address)
                if result.get('success'):
                    self.show_popup("Success", "Address updated successfully")
                    dialog.dismiss()
                else:
                    self.show_popup("Error", result.get('error', 'Failed to update address'))

        buttons = BoxLayout(spacing=5, size_hint_y=0.2)
        buttons.add_widget(Button(text='Cancel', on_release=dialog.dismiss))
        buttons.add_widget(Button(text='Save', on_release=save_address))

        content.add_widget(buttons)
        dialog.open()

    def show_username_dialog(self):
        app = App.get_running_app()
        user = None
        try:
            if getattr(app, 'current_user_id', None):
                user = get_user_by_id(app.current_user_id)
        except Exception:
            user = None

        if not user:
            self.show_popup("Error", "User not found")
            return

        content = BoxLayout(orientation='vertical', spacing=10, padding=10)
        content.add_widget(Label(text=user.get('security_question', ''), size_hint_y=None, height=30))
        answer_input = TextInput(hint_text='Your answer', multiline=False, size_hint_y=None, height=40)
        username_input = TextInput(hint_text='New username', multiline=False, size_hint_y=None, height=40,
                                   disabled=True)
        content.add_widget(answer_input)
        content.add_widget(Label(text='New Username:', size_hint_y=None, height=30))
        content.add_widget(username_input)

        verify_button = Button(text='Verify', size_hint_y=None, height=40)
        save_button = Button(text='Save', size_hint_y=None, height=40, disabled=True)
        cancel_button = Button(text='Cancel', size_hint_y=None, height=40)

        button_row = BoxLayout(spacing=10, size_hint_y=None, height=40)
        button_row.add_widget(cancel_button)
        button_row.add_widget(verify_button)
        button_row.add_widget(save_button)

        content.add_widget(button_row)
        dialog = Popup(title='Change Username', content=content, size_hint=(0.8, 0.6))

        def verify_answer(instance):
            if (answer_input.text or '').strip().lower() == (user.get('security_answer') or '').lower():
                username_input.disabled = False
                save_button.disabled = False
                verify_button.disabled = True
            else:
                self.show_popup("Error", "Incorrect security answer")

        def save_username(instance):
            new_username = (username_input.text or '').strip()
            if not new_username:
                self.show_popup("Error", "Username cannot be empty")
                return

            try:
                res = update_username(app.current_user_id, new_username)
                if res.get('success'):
                    self.show_popup("Success", "Username updated")
                    dialog.dismiss()
                else:
                    self.show_popup("Error", res.get('error', 'Failed to update username'))
            except Exception as e:
                self.show_popup("Error", str(e))

        verify_button.bind(on_release=verify_answer)
        save_button.bind(on_release=save_username)
        cancel_button.bind(on_release=dialog.dismiss)
        dialog.open()

    def show_password_dialog(self):
        app = App.get_running_app()
        user = None
        try:
            if getattr(app, 'current_user_id', None):
                user = get_user_by_id(app.current_user_id)
        except Exception:
            user = None

        if not user:
            self.show_popup("Error", "User not found")
            return

        content = BoxLayout(orientation='vertical', spacing=10, padding=10)
        content.add_widget(Label(text=user.get('security_question', ''), size_hint_y=None, height=30))
        answer_input = TextInput(hint_text='Your answer', multiline=False, size_hint_y=None, height=40)

        current_pw = TextInput(password=True, hint_text='Current Password', multiline=False, size_hint_y=None,
                               height=40, disabled=True)
        new_pw = TextInput(password=True, hint_text='New Password', multiline=False, size_hint_y=None, height=40,
                           disabled=True)
        confirm_pw = TextInput(password=True, hint_text='Confirm New Password', multiline=False, size_hint_y=None,
                               height=40, disabled=True)

        content.add_widget(answer_input)
        content.add_widget(current_pw)
        content.add_widget(new_pw)
        content.add_widget(confirm_pw)

        verify_button = Button(text='Verify', size_hint_y=None, height=40)
        update_button = Button(text='Update', size_hint_y=None, height=40, disabled=True)
        cancel_button = Button(text='Cancel', size_hint_y=None, height=40)

        button_row = BoxLayout(spacing=10, size_hint_y=None, height=40)
        button_row.add_widget(cancel_button)
        button_row.add_widget(verify_button)
        button_row.add_widget(update_button)

        content.add_widget(button_row)
        dialog = Popup(title='Change Password', content=content, size_hint=(0.8, 0.75))

        def verify_answer(instance):
            if (answer_input.text or '').strip().lower() == (user.get('security_answer') or '').lower():
                current_pw.disabled = False
                new_pw.disabled = False
                confirm_pw.disabled = False
                update_button.disabled = False
                verify_button.disabled = True
            else:
                self.show_popup("Error", "Incorrect security answer")

        def update_password_fn(instance):
            curr_hash = hashlib.sha256((current_pw.text or '').encode()).hexdigest()
            valid_current = validate_user_credentials(user.get('username'), curr_hash)
            if not valid_current:
                self.show_popup("Error", "Current password incorrect")
                return
            if len(new_pw.text or '') < 6 or (new_pw.text or '') != (confirm_pw.text or ''):
                self.show_popup("Error", "New passwords must match and be ≥6 characters")
                return
            new_hash = hashlib.sha256((new_pw.text or '').encode()).hexdigest()
            res = update_password(user.get('email'), new_hash)
            if res.get('success'):
                self.show_popup("Success", "Password updated")
                dialog.dismiss()
            else:
                self.show_popup("Error", res.get('error', 'Failed to update password'))

        verify_button.bind(on_release=verify_answer)
        update_button.bind(on_release=update_password_fn)
        cancel_button.bind(on_release=dialog.dismiss)

        dialog.open()

    def rate_app(self, stars):
        app = App.get_running_app()
        if not getattr(app, 'current_user_id', None):
            self.show_popup("Error", "Please login to rate the app")
            return

        result = submit_rating(app.current_user_id, stars)
        if result.get('success'):
            self.show_popup("Thank You!", f"Thanks for your {stars} star rating!")
        else:
            self.show_popup("Error", "Failed to submit rating. Please try again.")

    def submit_feedback(self):
        feedback = (self.ids.feedback_input.text or '').strip() if 'feedback_input' in self.ids else ''
        if not feedback:
            self.show_popup("Error", "Please enter feedback text")
            return

        app = App.get_running_app()
        if not getattr(app, 'current_user_id', None):
            self.show_popup("Error", "Please login to submit feedback")
            return

        result = submit_feedback(app.current_user_id, feedback)
        if result.get('success'):
            if 'feedback_input' in self.ids:
                self.ids.feedback_input.text = ''
            self.show_popup("Thank You!", "Your feedback has been submitted.")
        else:
            self.show_popup("Error", "Failed to submit feedback. Please try again.")

    def show_popup(self, title, message):
        Popup(
            title=title,
            content=Label(text=message),
            size_hint=(0.6, 0.4)
        ).open()

    def go_back(self):
        self.manager.transition.direction = 'right'
        self.manager.current = 'home'


# === Activity Log Screen (added so app.app_main can import it) ===
class ActivityLogScreen(Screen):
    def on_pre_enter(self):
        self.populate_logs()

    def populate_logs(self):
        app = App.get_running_app()
        uid = getattr(app, 'current_user_id', None)

        container = None
        try:
            container = self.ids.get('log_container')
        except Exception:
            container = None

        if container is None:
            # If KV is missing the id, nothing to render
            return

        container.clear_widgets()

        if not uid:
            container.add_widget(MDLabel(text="No user logged in.", theme_text_color="Secondary", halign='left'))
            return

        # fetch combined activity fresh from DB
        try:
            entries = fetch_combined_user_activity(uid, limit=500) or []
        except Exception as e:
            entries = []
            container.add_widget(MDLabel(text="Failed to load activity. Check app logs.", theme_text_color="Error", halign='left'))
            return

        if not entries:
            container.add_widget(MDLabel(text="No activity found.", theme_text_color="Secondary", halign='left'))
            return

        # Render items
        for e in entries:
            ts = e.get('timestamp', '')
            action = e.get('action', '')
            meta = e.get('metadata') or {}

            if action == 'signup':
                text = f"{ts}\nAccount created"
            elif action == 'feedback':
                preview = (meta.get('text') or '')[:120]
                text = f"{ts}\nFeedback submitted: {preview}"
            elif action == 'rating':
                text = f"{ts}\nRating submitted: {meta.get('rating')}"
            elif action == 'review':
                preview = (meta.get('text') or '')[:120]
                site = meta.get('site_id') or ''
                text = f"{ts}\nReview on site {site}: {preview}"
            else:
                text = f"{ts}\n{action} {meta}"

            lbl = MDLabel(
                text=text,
                size_hint_y=None,
                height=dp(72),
                halign='left',
                theme_text_color="Primary",
                font_style="Body1",
            )
            lbl.bind(size=lambda label, _: setattr(label, 'text_size', (label.width - dp(10), None)))
            container.add_widget(lbl)

    def refresh(self):
        self.populate_logs()

    def clear_logs(self):
        self.show_popup("Not supported", "Clearing logs is not supported for signup/feedback/ratings view.")

    def go_back(self):
        self.manager.transition.direction = 'right'
        self.manager.current = 'home'

    def show_popup(self, title, text):
        Popup(title=title, content=Label(text=text), size_hint=(0.6, 0.4)).open()


class HelpScreen(Screen):
    def on_pre_enter(self, *args):
        help_text = (
            "Welcome to DivineMaps!\n\n"
            "• Login or Sign Up to access all features.\n"
            "• Use the Home screen to explore sites.\n"
            "• Add sites to Favorites to access them quickly.\n"
            "• Update your details in Settings.\n"
            "• Explore religious info in the Religion section.\n"
            "• Use Maps to view temple locations.\n\n"
            "For any issues, please contact our support team at support@example.com."
        )

        try:
            if 'help_label' in self.ids:
                self.ids.help_label.text = help_text
        except Exception:
            pass

        Clock.schedule_once(self._update_label_height, 0)

    def _update_label_height(self, dt):
        lbl = self.ids.get('help_label')
        if lbl:
            try:
                lbl.height = lbl.texture_size[1]
            except Exception:
                pass


class TempleSelectionScreen(Screen):
    def on_enter(self):
        self.load_temples()

    def load_temples(self):
        try:
            app = App.get_running_app()
            user = None
            if getattr(app, 'current_user_id', None):
                user = get_user_by_id(app.current_user_id)
            religion = user.get('religion', 'No Preference') if user else 'No Preference'
            sites = fetch_sites_by_religion(religion) or []
            temples = sites[:4] if sites else []
        except Exception:
            temples = []
        self.display_temples(temples)

    def display_temples(self, temples):
        grid = self.ids.get('temple_grid')
        if not grid:
            return
        grid.clear_widgets()
        for temple in temples:
            btn = MDRaisedButton(
                text=temple.get('name', ''),
                size_hint=(None, None),
                size=(200, 80),
                on_release=lambda _, t=temple: self.go_to_details(t)
            )
            grid.add_widget(btn)

    def go_to_details(self, temple):
        App.get_running_app().selected_site = temple
        self.manager.current = 'site_detail'


class SiteListScreen(Screen):
    def on_pre_enter(self):
        app = App.get_running_app()
        try:
            user = get_user_by_id(app.current_user_id) if getattr(app, 'current_user_id', None) else None
            religion = user.get('religion', 'No Preference') if user else 'No Preference'
            self.sites = fetch_sites_by_religion(religion) or []
        except Exception:
            self.sites = []
        self.populate_list()

    def populate_list(self):
        container = self.ids.get('site_list_container')
        if not container:
            return
        container.clear_widgets()

        if not self.sites:
            container.add_widget(Label(text="No sites found for your religion."))
            return

        for site in self.sites:
            btn = Button(
                text=site.get('name', 'Unknown'),
                size_hint_y=None,
                height=dp(50),
                on_release=lambda btn, s=site: self.go_to_detail(s)
            )
            container.add_widget(btn)

    def go_to_detail(self, site):
        App.get_running_app().selected_site = site
        self.manager.current = 'site_detail'


class SiteDetailScreen(Screen):
    def on_enter(self):
        self.display_details()
        self.update_favorite_button()

    def display_details(self):
        app = App.get_running_app()
        site = getattr(app, 'selected_site', {}) or {}
        details = (
            f"[b]Name:[/b] {site.get('name', 'N/A')}\n"
            f"[b]Religion:[/b] {site.get('religion', 'N/A')}\n"
            f"[b]Address:[/b] {site.get('address', 'N/A')}\n"
            f"[b]District:[/b] {site.get('district', 'N/A')}\n"
            f"[b]Description:[/b] {site.get('description', 'N/A')}\n"
            f"[b]Latitude:[/b] {site.get('latitude', 'N/A')}\n"
            f"[b]Longitude:[/b] {site.get('longitude', 'N/A')}\n"
            f"[b]Built in:[/b] {site.get('built_in_year', 'N/A')}\n"
            f"[b]Deity or Figure:[/b] {site.get('diety_or_figure', 'N/A')}\n"
            f"[b]Architectural Style:[/b] {site.get('architecture_style', 'N/A')}\n"
            f"[b]History:[/b] {site.get('history', 'N/A')}\n"
            f"[b]Entry Fee:[/b] {site.get('entry_fee', 'N/A')}\n"
            f"[b]Timings:[/b] {site.get('timings', 'N/A')}\n"
            f"[b]Additional Information:[/b] {site.get('additionals', 'N/A')}"
        )
        try:
            if 'site_content' in self.ids:
                self.ids.site_content.text = details
        except Exception:
            pass

    def update_favorite_button(self):
        app = App.get_running_app()
        site = getattr(app, 'selected_site', {}) or {}
        site_name = site.get('name', '')

        if getattr(app, 'current_user_id', None):
            try:
                favorites = fetch_favorites(app.current_user_id) or []
            except Exception:
                favorites = []
            is_favorite = site_name in favorites

            try:
                if is_favorite:
                    self.ids.favorite_button.text = "Remove from Favorites"
                else:
                    self.ids.favorite_button.text = "Add to Favorites"
            except Exception:
                pass
        else:
            try:
                self.ids.favorite_button.text = "Login to Add Favorites"
            except Exception:
                pass

    def toggle_favorite(self):
        app = App.get_running_app()
        site = getattr(app, 'selected_site', {}) or {}
        site_name = site.get('name', '')

        if not site_name:
            return

        if not getattr(app, 'current_user_id', None):
            self.show_popup("Error", "Please login to add favorites")
            return

        try:
            favorites = fetch_favorites(app.current_user_id) or []
        except Exception:
            favorites = []

        is_favorite = site_name in favorites

        if is_favorite:
            remove_favorite(app.current_user_id, site_name)
        else:
            add_to_favorites(site_name, self)

        self.update_favorite_button()

    def show_popup(self, title, message):
        Popup(
            title=title,
            content=Label(text=message),
            size_hint=(0.6, 0.4)
        ).open()

    def navigate_to_map(self):
        self.manager.current = 'maps'


class MapsScreen(Screen):
    def on_pre_enter(self):
        app = App.get_running_app()
        site = getattr(app, 'selected_site', None)
        mv = self.ids.get('map_view')
        if not mv:
            return

        try:
            for child in list(mv.children):
                if isinstance(child, MapMarkerPopup):
                    mv.remove_widget(child)
        except Exception:
            pass

        if not site:
            try:
                mv.center_on(15.3173, 75.7139)
                mv.zoom = 7
            except Exception:
                pass
            return

        try:
            lat = float(site.get('latitude', 15.3173))
            lon = float(site.get('longitude', 75.7139))
        except Exception:
            lat, lon = 15.3173, 75.7139

        Clock.schedule_once(lambda dt: self._show_site_on_map(mv, lat, lon), 0)

    def _show_site_on_map(self, mv, lat, lon):
        try:
            mv.center_on(lat, lon)
            mv.zoom = 10
            mv.add_widget(MapMarkerPopup(lat=lat, lon=lon))
        except Exception:
            pass

    def go_back(self, *args):
        self.manager.transition.direction = 'right'
        self.manager.current = 'site_detail'
