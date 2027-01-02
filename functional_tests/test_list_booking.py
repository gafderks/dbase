from datetime import timedelta

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.select import Select

from booking.models import Booking, PartOfDay
from booking.tests.factories import (
    BookingFactory,
    CategoryFactory,
    EventFactory,
    GameFactory,
    MaterialFactory,
)
from booking.tests.factories.list_view_filter import ListViewFilterFactory
from tests.utils import english
from users.tests.factories import UserFactory
from .base import FunctionalTest
from .list_view_page import ListViewPage


@english
class ListBookingTest(FunctionalTest):
    """Adding and moving bookings in the list view."""

    def setUp(self):
        super().setUp()
        self.browser.set_window_size(1280, 900)
        self.event = EventFactory()
        self.day = self.event.event_start + timedelta(days=1)
        food, tools = CategoryFactory(name="Food"), CategoryFactory(name="Tools")
        ListViewFilterFactory(name="Food list", included_categories=[food])
        ListViewFilterFactory(name="Tools list", included_categories=[tools])
        self.bread = MaterialFactory(name="bread", categories=[food], gm=False)
        self.hammer = MaterialFactory(name="hammer", categories=[tools], gm=False)
        self.bob = UserFactory()
        self.games = [
            GameFactory(
                creator=self.bob,
                event=self.event,
                day=self.day,
                part_of_day=PartOfDay.MORNING,
                name=name,
            )
            for name in ["Hide and seek", "Hike"]
        ]
        self.part = f"[id='{self.day.isoformat()}MO']"
        self.form = f"{self.part} form.booking-form-create"
        self.page = ListViewPage(self)
        self.create_pre_authenticated_session(self.bob)

    def open_page(self, query=""):
        self.browser.get(
            f"{self.live_server_url}/booking/{self.event.slug}/list{query}"
        )
        self.check_if_materials_loaded()

    def find(self, selector):
        return self.browser.find_element(By.CSS_SELECTOR, selector)

    def open_form(self):
        button = self.find(f"{self.part} .add-booking > button")
        self.browser.execute_script(
            "arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})",
            button,
        )
        button.click()
        self.wait_for(lambda: self.assertTrue(self.find(self.form).is_displayed()))

    def add(self, material, amount):
        self.find(f"{self.form} [name=material]").send_keys(material, Keys.ENTER)
        self.find(f"{self.form} [name=amount]").send_keys(amount, Keys.ENTER)

    def assert_lists(self, **expected):
        """Compares the number of bookings per list"""

        def check():
            lists = {
                card.find_element(By.CSS_SELECTOR, ".list-name").text.split()[0]: len(
                    card.find_elements(By.CSS_SELECTOR, "tr.booking[data-id]")
                )
                for card in self.browser.find_elements(
                    By.CSS_SELECTOR, f"{self.part} .list"
                )
            }
            self.assertEqual(lists, expected)

        self.wait_for(check)

    def test_can_add_bookings(self):
        self.open_page()
        self.open_form()
        Select(self.find(f"{self.form} [name=game]")).select_by_visible_text("Hike")

        # The lists appear when they get their first booking
        self.add("hammer", "1")
        self.assert_lists(Tools=1)
        self.add("bread", "2")
        self.assert_lists(Food=1, Tools=1)
        # The game is kept, and bookings of the same material are combined
        self.add("hammer", "3")
        self.assert_lists(Food=1, Tools=2)
        self.assertCSSElementExists(f"{self.part} .booking-duplicate-handler")
        self.assertEqual(
            set(Booking.objects.values_list("game", flat=True)), {self.games[1].pk}
        )
        self.assertEqual(self.find(f"{self.part} .add-booking-message").text, "")

    def test_can_correct_errors(self):
        self.open_page()
        self.open_form()
        Select(self.find(f"{self.form} [name=game]")).select_by_visible_text("Hike")
        self.add("bread", " ")
        self.wait_for(
            lambda: self.assertCSSElementExists(f"{self.form} .invalid-feedback")
        )
        amount = self.find(f"{self.form} [name=amount]")
        amount.clear()
        amount.send_keys("3", Keys.ENTER)
        self.assert_lists(Food=1)
        self.assertEqual(Booking.objects.get().game, self.games[1])

    def test_message_if_filter_hides_booking(self):
        self.open_page("?gm=True")
        self.open_form()
        Select(self.find(f"{self.form} [name=game]")).select_by_visible_text("Hike")
        self.add("bread", "2")
        self.wait_for(
            lambda: self.assertIn(
                "filter hides it", self.find(f"{self.part} .add-booking-message").text
            )
        )
        self.assert_lists()

    def test_booking_moves_to_list_of_new_material(self):
        booking = BookingFactory(
            requester=self.bob, game=self.games[0], material=self.bread
        )
        other = BookingFactory(
            requester=self.bob, game=self.games[0], material=self.hammer
        )
        self.open_page()
        self.assert_lists(Food=1, Tools=1)

        # Another booking is still being edited
        row = self.find(f"tr.booking[data-id='{other.pk}']")
        self.page.hover_then_click(
            row, row.find_element(By.CSS_SELECTOR, ".show-md .edit-booking")
        )
        other_amount = self.wait_for(
            lambda: self.find(f"#id_booking_amount_{other.pk}")
        )
        other_amount.clear()
        other_amount.send_keys("77")

        self.page._edit_booking(booking.pk, "5", "hammer")
        self.assert_lists(Tools=2)

        # That form is still open, and can be saved
        other_amount = self.find(f"#id_booking_amount_{other.pk}")
        self.assertTrue(other_amount.is_displayed())
        self.assertEqual(other_amount.get_attribute("value"), "77")
        other_amount.send_keys(Keys.ENTER)

        def check_saved():
            other.refresh_from_db()
            self.assertEqual(other.amount, "77")

        self.wait_for(check_saved)
        self.assert_lists(Tools=2)

    def test_link_to_form_for_new_game(self):
        self.open_page()
        self.open_form()
        self.find(f"{self.form} .form-text a").click()
        self.wait_for(
            lambda: self.assertCSSElementExists(f"[id='{self.day.isoformat()}new']")
        )
        self.assertTrue(
            self.browser.current_url.endswith(f"#{self.day.isoformat()}new")
        )

    def test_empty_day_links_to_day_in_game_view(self):
        self.open_page()
        day = f"day{(self.day + timedelta(days=2)).isoformat()}"
        button = self.find(f".add-game-link[href$='#{day}']")
        self.browser.execute_script(
            "arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})",
            button,
        )
        button.click()
        self.wait_for(lambda: self.assertCSSElementExists(".button-listview"))

        def check_position():
            top = self.browser.execute_script(
                "return document.getElementById(arguments[0])"
                ".getBoundingClientRect().top",
                day,
            )
            # Right below the bar with the days
            self.assertTrue(0 < top < 150, top)

        self.wait_for(check_position)
