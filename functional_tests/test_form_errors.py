from datetime import timedelta

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from booking.models import Booking, Game, PartOfDay
from booking.tests.factories import EventFactory, MaterialFactory
from functional_tests.base import FunctionalTest
from functional_tests.game_view_page import GameViewPage
from tests.utils import english
from users.tests.factories import UserFactory


@english
class FormErrorsTest(FunctionalTest):
    def setUp(self):
        super().setUp()
        self.event = EventFactory()
        MaterialFactory(name="beschuiten (rol)")
        self.create_pre_authenticated_session(UserFactory())
        self.browser.get(self.live_server_url)
        self.page = GameViewPage(self)
        self.day = self.event.event_start + timedelta(days=1)

    def field(self, form, name):
        return self.browser.find_element(By.CSS_SELECTOR, f"{form} [name={name}]")

    def submit(self, form, name, value):
        """Fills in a field and submits the form."""
        field = self.field(form, name)
        field.clear()
        field.send_keys(value, Keys.ENTER)

    def wait_for_error(self, form):
        self.wait_for(lambda: self.assertCSSElementExists(f"{form} .invalid-feedback"))

    def test_can_correct_game(self):
        # The ids change after an error, so refer to the form by its position
        self.browser.execute_script(
            "document.getElementById(arguments[0]).closest('form')"
            ".parentElement.id = 'new-game'",
            f"id_game_name_{self.day:%Y-%m-%d}",
        )
        form = "#new-game form.game-form-create"

        # A name with only a space is rejected
        self.submit(form, "name", " ")
        self.wait_for_error(form)

        # The name can be corrected in the same form
        self.submit(form, "name", "Hide and seek")
        self.wait_for(lambda: self.assertEqual(self.page.get_number_of_games(), 1))
        game = Game.objects.get()
        self.assertEqual(game.name, "Hide and seek")

        # The same goes for editing the game
        card = f"#game{game.pk}"
        self.page.hover_then_click(
            self.browser.find_element(By.CSS_SELECTOR, f"{card} .game-header"),
            self.browser.find_element(By.CSS_SELECTOR, f"{card} .edit-game"),
        )
        self.submit(f"{card} form.game-form", "name", " ")
        self.wait_for_error(f"{card} form.game-form")
        self.submit(f"{card} form.game-form", "name", "Hike")
        self.wait_for(
            lambda: self.assertEqual(
                self.browser.find_element(By.CSS_SELECTOR, f"{card} .game-name").text,
                "Hike",
            )
        )

    def test_can_correct_booking(self):
        game_id = self.page.add_game(self.day, PartOfDay.MORNING, "Hide and seek")
        self.check_if_materials_loaded()
        form = f"#game{game_id} form.booking-form-create"
        self.field(form, "material").send_keys("Beschui", Keys.ENTER)

        # An amount with only a space is rejected
        self.submit(form, "amount", " ")
        self.wait_for_error(form)

        # The material is still filled in, and the amount can be corrected
        self.assertEqual(
            self.field(form, "material").get_attribute("value"), "beschuiten (rol)"
        )
        self.submit(form, "amount", "3")
        self.wait_for(lambda: self.assertEqual(Booking.objects.count(), 1))
        booking = Booking.objects.get()
        self.assertEqual(booking.material.name, "beschuiten (rol)")
        self.assertEqual(booking.amount, "3")

    def test_workweek_is_kept_for_next_booking(self):
        game_id = self.page.add_game(self.day, PartOfDay.MORNING, "Hide and seek")
        self.check_if_materials_loaded()
        form = f"#game{game_id} form.booking-form-create"
        toggle = f"{form} .checkbox-field label"
        self.assertFalse(self.field(form, "workweek").is_selected())
        for number, workweek in enumerate([True, True, False, False], start=1):
            self.field(form, "material").send_keys("Beschui", Keys.ENTER)
            # Only change the checkbox for the first and third booking
            if number in [1, 3]:
                self.browser.find_element(By.CSS_SELECTOR, toggle).click()
            self.assertEqual(self.field(form, "workweek").is_selected(), workweek)
            self.submit(form, "amount", str(number))
            self.wait_for(
                lambda: self.assertEqual(
                    self.page.get_number_of_bookings(
                        context=self.browser.find_element(By.ID, f"game{game_id}")
                    ),
                    number,
                )
            )
        self.assertEqual(
            list(Booking.objects.order_by("pk").values_list("workweek", flat=True)),
            [True, True, False, False],
        )
