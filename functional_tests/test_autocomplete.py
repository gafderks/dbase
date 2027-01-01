from datetime import timedelta

from django.urls import reverse
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from booking.models import Booking, PartOfDay
from booking.tests.factories import BookingFactory, EventFactory, GameFactory
from booking.tests.factories import MaterialFactory
from functional_tests.base import FunctionalTest
from tests.utils import english
from users.tests.factories import SuperUserFactory


@english
class AutocompleteTest(FunctionalTest):
    """The material that is saved needs to be the material that is shown."""

    def setUp(self):
        super().setUp()
        self.browser.set_window_size(1400, 900)
        self.rope = MaterialFactory(name="rope", aliases=[])
        self.tent = MaterialFactory(name="tent (large)", aliases=[])
        user = SuperUserFactory()
        event = EventFactory()
        self.game = GameFactory(
            event=event,
            creator=user,
            day=event.event_start + timedelta(days=1),
            part_of_day=PartOfDay.MORNING,
        )
        self.booking = BookingFactory(game=self.game, material=self.rope, amount="1")
        self.create_pre_authenticated_session(user)
        self.browser.get(
            self.live_server_url
            + reverse("booking:event_games_group", args=[event.slug, user.group.slug])
        )
        self.check_if_typeahead_loaded()

    def open_edit_form(self):
        """Opens the form of the existing booking."""
        row = f'tr.booking[data-id="{self.booking.pk}"]'
        self.browser.execute_script(
            "document.querySelector(arguments[0]).click()",
            f"{row} .show-md .edit-booking",
        )
        self.form = f"{row} form"
        self.wait_for(lambda: self.assertTrue(self.field("material").is_displayed()))
        self.assertEqual(self.field("material").get_attribute("value"), "rope")

    def use_create_form(self):
        self.form = f"#game{self.game.pk} form.booking-form-create"

    def field(self, name):
        return self.browser.find_element(By.CSS_SELECTOR, f"{self.form} [name={name}]")

    def replace_material(self, *keys):
        self.field("material").send_keys(Keys.CONTROL, "a")
        self.field("material").send_keys(Keys.BACK_SPACE, *keys)

    def submit(self, amount="7"):
        field = self.field("amount")
        field.click()
        field.clear()
        field.send_keys(amount, Keys.ENTER)

    def get_bookings(self):
        return [
            (str(booking), booking.amount) for booking in Booking.objects.order_by("pk")
        ]

    def check_rejected(self):
        """The browser asks to choose a material and nothing is saved."""
        before = self.get_bookings()
        self.submit()
        self.assertEqual(
            self.field("material").get_property("validationMessage"),
            "Choose a material",
        )
        self.assertTrue(self.field("material").is_displayed())
        self.assertEqual(self.get_bookings(), before)

    def check_saved(self, *bookings):
        self.submit()
        self.wait_for(lambda: self.assertEqual(self.get_bookings(), list(bookings)))

    def test_edit_without_choosing_material(self):
        self.open_edit_form()
        for text in ["tent (large)", "ten", "", "unknown"]:
            with self.subTest(text=text):
                self.replace_material(text)
                self.check_rejected()
        # Choosing the material solves it
        self.replace_material("ten", Keys.ENTER)
        self.check_saved(("tent (large)", "7"))

    def test_edit_restores_text(self):
        self.open_edit_form()
        self.replace_material("ten")
        self.replace_material("rope")
        self.check_saved(("rope", "7"))

    def test_cancel_restores_material(self):
        self.open_edit_form()
        self.replace_material("ten")
        self.browser.find_element(By.CSS_SELECTOR, f"{self.form} [type=reset]").click()
        self.open_edit_form()
        self.check_saved(("rope", "7"))

    def test_create_with_changed_text(self):
        self.use_create_form()
        self.field("material").send_keys("rop", Keys.ENTER)
        self.replace_material("tent (large)")
        self.check_rejected()
        self.replace_material("ten", Keys.ENTER)
        self.check_saved(("rope", "1"), ("tent (large)", "7"))

    def test_complete_with_keyboard(self):
        self.open_edit_form()
        for key, material in [(Keys.TAB, "ten"), (Keys.ARROW_RIGHT, "rop")]:
            with self.subTest(material=material):
                self.replace_material(material, key)
                self.assertEqual(
                    self.field("material").get_property("validationMessage"), ""
                )
        self.replace_material("ten", Keys.ARROW_RIGHT)
        self.check_saved(("tent (large)", "7"))

    def test_custom_material(self):
        self.use_create_form()
        self.replace_material("unicorn")

        def choose_custom_material():
            options = self.browser.find_elements(
                By.CSS_SELECTOR, f"{self.form} .tt-selectable"
            )
            visible = [option for option in options if option.is_displayed()]
            self.assertEqual(len(visible), 1)
            visible[0].click()

        self.wait_for(choose_custom_material)
        self.check_saved(("rope", "1"), ("unicorn", "7"))
