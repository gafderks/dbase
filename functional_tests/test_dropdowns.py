from django.urls import reverse
from selenium.webdriver.common.by import By

from booking.tests.factories import CategoryFactory, EventFactory, MaterialFactory
from users.tests.factories import SuperUserFactory, UserFactory
from .base import FunctionalTest


class DropdownTest(FunctionalTest):
    """
    If a page loads Bootstrap twice, every click is handled twice. Dropdowns then close
    right after they open.
    """

    def setUp(self):
        super().setUp()
        self.browser.set_window_size(1400, 900)
        self.event = EventFactory()
        self.user = SuperUserFactory()

    def open_page(self, url):
        self.browser.get(self.live_server_url + url)

    def check_dropdown(self, toggle_selector):
        toggle = self.browser.find_element(By.CSS_SELECTOR, toggle_selector)
        menu = toggle.find_element(
            By.XPATH, "following-sibling::*[contains(@class, 'dropdown-menu')]"
        )
        self.assertFalse(menu.is_displayed())
        toggle.click()
        self.wait_for(
            lambda: self.assertTrue(menu.is_displayed(), "the dropdown did not open")
        )
        toggle.click()
        self.wait_for(
            lambda: self.assertFalse(menu.is_displayed(), "the dropdown did not close")
        )

    def test_event_picker(self):
        MaterialFactory()
        self.create_pre_authenticated_session(self.user)
        for url in [
            reverse(
                "booking:event_games_group",
                args=[self.event.slug, self.user.group.slug],
            ),
            reverse("booking:event_list_group", args=[self.event.slug, "all"]),
            reverse("catalog:catalog"),
            reverse("camera:index"),
        ]:
            with self.subTest(url=url):
                self.open_page(url)
                self.check_dropdown("#navbarDropdown")

    def test_event_picker_on_alert_page(self):
        # A user without a group sees an alert instead of the event
        self.create_pre_authenticated_session(UserFactory(group=None))
        self.open_page(self.event.get_absolute_url())
        self.assertCSSElementExists(".alert")
        self.check_dropdown("#navbarDropdown")

    def test_group_picker(self):
        self.create_pre_authenticated_session(self.user)
        for view, group in [
            ("booking:event_games_group", self.user.group.slug),
            ("booking:event_list_group", "all"),
        ]:
            with self.subTest(view=view):
                self.open_page(reverse(view, args=[self.event.slug, group]))
                self.check_dropdown("#dropdownMenuButton")

    def test_excel_export(self):
        self.create_pre_authenticated_session(self.user)
        for view in ["booking:event_games_group", "booking:event_list_group"]:
            with self.subTest(view=view):
                self.open_page(
                    reverse(view, args=[self.event.slug, self.user.group.slug])
                )
                self.check_dropdown("#excelExportButton")

    def test_category_picker(self):
        CategoryFactory(parent=CategoryFactory())
        self.create_pre_authenticated_session(self.user)
        self.open_page(reverse("catalog:catalog"))
        self.check_dropdown(".dropdown-toggle-split")

    def test_filter_panel(self):
        self.create_pre_authenticated_session(self.user)
        self.open_page(
            reverse("booking:event_list_group", args=[self.event.slug, "all"])
        )
        button = self.browser.find_element(
            By.CSS_SELECTOR, ".btn-group [data-bs-target='#collapseFilters']"
        )
        panel = self.browser.find_element(By.ID, "collapseFilters")
        for is_open in [True, False]:
            button.click()
            # Bootstrap ignores clicks during the animation, so wait until it is done
            self.wait_for(
                lambda: self.assertNotIn("collapsing", panel.get_attribute("class"))
            )
            self.assertEqual(panel.is_displayed(), is_open)
