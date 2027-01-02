from django.urls import reverse
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options

from booking.tests.factories import EventFactory
from functional_tests.base import FunctionalTest
from users.tests.factories import SuperUserFactory


class ColorModeTest(FunctionalTest):
    def start_browser(self, prefers_dark):
        self.browser.quit()
        options = Options()
        options.add_argument("-headless")
        # 0 is dark and 1 is light
        options.set_preference(
            "layout.css.prefers-color-scheme.content-override", 0 if prefers_dark else 1
        )
        self.browser = webdriver.Firefox(options=options)
        self.browser.set_window_size(1400, 900)

    def open_catalog(self):
        EventFactory()
        self.create_pre_authenticated_session(SuperUserFactory())
        self.browser.get(self.live_server_url + reverse("catalog:catalog"))

    def choose(self, mode):
        self.browser.find_element(By.ID, "colorModeDropdown").click()
        button = self.browser.find_element(
            By.CSS_SELECTOR, f"[data-color-mode='{mode}']"
        )
        self.wait_for(lambda: self.assertTrue(button.is_displayed()))
        button.click()

    def assertTheme(self, theme):
        self.assertEqual(
            self.browser.execute_script(
                "return document.documentElement.dataset.bsTheme"
            ),
            theme,
        )

    def assertChosen(self, mode):
        active = self.browser.find_elements(By.CSS_SELECTOR, "[data-color-mode].active")
        self.assertEqual([e.get_attribute("data-color-mode") for e in active], [mode])

    def test_follows_system_by_default(self):
        for prefers_dark, theme in [(True, "dark"), (False, "light")]:
            with self.subTest(theme=theme):
                self.start_browser(prefers_dark)
                self.browser.get(self.live_server_url + reverse("users:login"))
                self.assertTheme(theme)

    def test_choice_is_remembered(self):
        self.start_browser(prefers_dark=False)
        self.open_catalog()
        self.assertTheme("light")
        self.assertChosen("auto")

        self.choose("dark")
        self.assertTheme("dark")
        self.browser.refresh()
        self.assertTheme("dark")
        self.assertChosen("dark")

        self.choose("auto")
        self.assertTheme("light")
        self.assertChosen("auto")

    def test_prints_in_light_mode(self):
        self.start_browser(prefers_dark=True)
        self.open_catalog()
        self.assertTheme("dark")
        self.browser.execute_script("window.dispatchEvent(new Event('beforeprint'))")
        self.assertTheme("light")
        self.browser.execute_script("window.dispatchEvent(new Event('afterprint'))")
        self.assertTheme("dark")
