from datetime import timedelta

from django.urls import reverse
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from booking.models import PartOfDay
from booking.tests.factories import BookingFactory, EventFactory
from functional_tests.base import FunctionalTest
from functional_tests.list_view_page import ListViewPage
from tests.utils import english
from users.tests.factories import SuperUserFactory


@english
class EditBookingTest(FunctionalTest):
    """The form of a booking is loaded when the user edits the booking."""

    def setUp(self):
        super().setUp()
        self.browser.set_window_size(1400, 900)
        event = EventFactory()
        self.booking = BookingFactory(
            game__event=event,
            game__day=event.event_start + timedelta(days=1),
            game__part_of_day=PartOfDay.MORNING,
            amount="12",
        )
        self.row = f'tr.booking[data-id="{self.booking.pk}"]'
        self.create_pre_authenticated_session(SuperUserFactory())
        self.browser.get(
            self.live_server_url
            + reverse("booking:event_list_group", args=[event.slug, "all"])
        )
        self.check_if_materials_loaded()

    def find(self, selector):
        return self.browser.find_element(By.CSS_SELECTOR, f"{self.row} {selector}")

    def click_edit(self):
        ListViewPage(self).hover_then_click(
            self.browser.find_element(By.CSS_SELECTOR, self.row),
            self.find(".show-md .edit-booking"),
        )

    def open_form(self):
        self.click_edit()
        self.wait_for(
            lambda: self.assertTrue(self.find("[name=amount]").is_displayed())
        )

    def submit_amount(self, amount):
        field = self.find("[name=amount]")
        field.clear()
        field.send_keys(amount, Keys.ENTER)

    def wait_for_amount(self, amount):
        self.wait_for(
            lambda: self.assertEqual(self.find(".booking-amount").text, amount)
        )

    def test_cancel_and_open_again(self):
        self.open_form()
        self.assertEqual(
            self.find("[name=material]").get_attribute("value"),
            self.booking.material.name,
        )
        self.find("[type=reset]").click()
        self.assertFalse(self.find("[name=amount]").is_displayed())
        self.open_form()
        self.assertCSSElementExists(f"{self.row} form.booking-form")
        self.assertEqual(
            len(self.browser.find_elements(By.CSS_SELECTOR, f"{self.row} form")), 1
        )

    def test_edit_twice_with_rejected_form(self):
        self.open_form()
        self.submit_amount(" ")
        self.wait_for(lambda: self.find(".invalid-feedback"))
        self.submit_amount("3")
        self.wait_for_amount("3")
        # The columns for all groups are still there
        self.assertEqual(
            self.find("[data-group-id] > div").text, self.booking.game.group.name
        )

        self.open_form()
        self.submit_amount("4")
        self.wait_for_amount("4")
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.amount, "4")

    def test_message_if_form_cannot_be_loaded(self):
        self.booking.delete()
        self.click_edit()
        alert = self.wait_for(lambda: Alert(self.browser))
        self.assertIn("could not be loaded", self.wait_for(lambda: alert.text))
        alert.accept()
        self.wait_for(
            lambda: self.assertNotIn(
                "disabled",
                self.find(".show-md .edit-booking").get_attribute("class"),
            )
        )

    def test_checkbox_keeps_status(self):
        checkbox = f"#check-booking-{self.booking.pk}"
        self.find(checkbox).click()
        self.open_form()
        self.submit_amount("5")
        self.wait_for_amount("5")
        self.assertTrue(self.find(checkbox).is_selected())
        self.find(checkbox).click()
        self.browser.refresh()
        self.assertFalse(self.find(checkbox).is_selected())

    def test_comment_has_own_row(self):
        for width in [1400, 500]:
            with self.subTest(width=width):
                self.browser.set_window_size(width, 900)
                self.browser.refresh()
                # The buttons for small screens are only visible after selecting a booking
                self.browser.execute_script(
                    "arguments[0].click()", self.find(".edit-booking")
                )
                self.wait_for(
                    lambda: self.assertTrue(self.find("[name=comment]").is_displayed())
                )
                form = self.find("form").rect
                comment = self.find("[name=comment]").rect
                self.assertGreater(comment["width"], 0.9 * form["width"])
                for name in ["material", "amount"]:
                    field = self.find(f"[name={name}]").rect
                    self.assertLessEqual(field["y"] + field["height"], comment["y"])
                button = self.find("[type=submit]").rect
                self.assertGreaterEqual(button["y"], comment["y"] + comment["height"])
