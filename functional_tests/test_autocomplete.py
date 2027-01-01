import threading
from datetime import timedelta
from unittest.mock import patch

from django.urls import reverse
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from booking.api import material
from booking.models import Booking, PartOfDay
from booking.tests.factories import BookingFactory, EventFactory, GameFactory
from booking.tests.factories import MaterialAliasFactory, MaterialFactory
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
        MaterialAliasFactory(name="marquee", material=self.tent)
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
        self.check_if_materials_loaded()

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

    def test_custom_material_with_mouse(self):
        self.use_create_form()
        self.replace_material("unicorn")

        def choose_custom_material():
            options = self.browser.find_elements(
                By.CSS_SELECTOR, f"{self.form} [role=option]"
            )
            visible = [option for option in options if option.is_displayed()]
            self.assertEqual(len(visible), 1)
            visible[0].click()

        self.wait_for(choose_custom_material)
        self.check_saved(("rope", "1"), ("unicorn", "7"))

    def test_custom_material_with_keyboard(self):
        self.use_create_form()
        expected = [("rope", "1")]
        for name, keys in [
            ("unicorn", [Keys.ENTER]),
            ("dragon", [Keys.ARROW_DOWN, Keys.ENTER]),
        ]:
            with self.subTest(name=name):
                self.replace_material(name, *keys)
                expected.append((name, "7"))
                self.check_saved(*expected)
                # The form is empty again after saving
                self.wait_for(
                    lambda: self.assertEqual(
                        self.field("material").get_attribute("value"), ""
                    )
                )
        self.assertEqual(
            list(
                Booking.objects.exclude(pk=self.booking.pk)
                .order_by("pk")
                .values_list("material", "custom_material")
            ),
            [(None, "unicorn"), (None, "dragon")],
        )

    def test_edit_to_custom_material(self):
        self.open_edit_form()
        self.replace_material("unicorn", Keys.ENTER)
        self.check_saved(("unicorn", "7"))
        self.booking.refresh_from_db()
        self.assertIsNone(self.booking.material)

    def test_enter_prefers_alias_over_custom_material(self):
        self.use_create_form()
        self.replace_material("marq", Keys.ENTER)
        self.assertEqual(self.field("material").get_attribute("value"), "tent (large)")
        self.check_saved(("rope", "1"), ("tent (large)", "7"))

    def test_search_does_not_offer_custom_material(self):
        search = self.browser.find_element(By.ID, "navSearch")
        search.send_keys("unicorn")
        menu = search.find_element(By.XPATH, "..")
        self.wait_for(lambda: self.assertIn("Material not found", menu.text))
        self.assertNotIn("request", menu.text)
        search.send_keys(Keys.ENTER)
        self.assertFalse(
            self.browser.find_element(By.ID, "catalogModal").is_displayed()
        )

    def test_suggestions_appear_after_loading(self):
        may_respond = threading.Event()
        self.addCleanup(may_respond.set)
        format_json = material.format_json

        def slow_format_json(*args):
            may_respond.wait(20)
            return format_json(*args)

        self.use_create_form()
        for text, name in [("rop", "rope"), ("unicorn", "unicorn")]:
            with (
                self.subTest(text=text),
                patch.object(material, "format_json", slow_format_json),
            ):
                may_respond.clear()
                self.browser.execute_script("window.localStorage.clear()")
                self.browser.refresh()
                self.field("material").send_keys(text, Keys.ENTER)
                # It is not known yet whether this is a custom material
                self.assertEqual(
                    self.field("material").get_property("validationMessage"),
                    "Choose a material",
                )
                may_respond.set()
                self.wait_for(
                    lambda: self.assertIn(
                        name,
                        self.browser.find_element(
                            By.CSS_SELECTOR, f"{self.form} [role=option]"
                        ).text,
                    )
                )
                self.field("material").send_keys(Keys.ENTER)
                self.assertEqual(
                    self.field("material").get_property("validationMessage"), ""
                )

    def get_options(self):
        return [
            option.text
            for option in self.browser.find_elements(
                By.CSS_SELECTOR, f"{self.form} [role=option]"
            )
            if option.is_displayed()
        ]

    def get_active_option(self):
        """Returns the option that a screen reader announces."""
        field = self.field("material")
        option = self.browser.find_element(
            By.ID, field.get_attribute("aria-activedescendant")
        )
        self.assertEqual(option.get_attribute("aria-selected"), "true")
        self.assertIn("active", option.get_attribute("class"))
        return option.text

    def load_materials_again(self):
        self.browser.execute_script("window.localStorage.clear()")
        self.browser.refresh()
        self.check_if_materials_loaded()

    def test_choose_with_arrow_keys(self):
        for name in ["pan (small)", "pan (medium)", "pan (large)"]:
            MaterialFactory(name=name, aliases=[], categories=[], gm=False)
        self.load_materials_again()
        self.use_create_form()
        field = self.field("material")
        self.assertEqual(field.get_attribute("aria-expanded"), "false")
        self.replace_material("pan")
        self.assertEqual(field.get_attribute("aria-expanded"), "true")
        options = self.get_options()
        self.assertEqual(len(options), 3)
        self.assertEqual(self.get_active_option(), options[0])
        # Continues at the other side
        for key, index in [
            (Keys.ARROW_DOWN, 1),
            (Keys.ARROW_DOWN, 2),
            (Keys.ARROW_DOWN, 0),
            (Keys.ARROW_UP, 2),
        ]:
            field.send_keys(key)
            self.assertEqual(self.get_active_option(), options[index])
        field.send_keys(Keys.ENTER)
        self.assertEqual(field.get_attribute("value"), options[2])
        self.assertEqual(self.get_options(), [])
        self.assertEqual(field.get_attribute("aria-expanded"), "false")
        self.check_saved(("rope", "1"), (options[2], "7"))

    def test_escape_closes_suggestions(self):
        self.use_create_form()
        self.replace_material("rop")
        self.assertEqual(len(self.get_options()), 1)
        self.field("material").send_keys(Keys.ESCAPE)
        self.assertEqual(self.get_options(), [])
        self.assertEqual(self.field("material").get_attribute("value"), "rop")
        self.field("material").send_keys(Keys.ARROW_DOWN)
        self.assertEqual(len(self.get_options()), 1)

    def test_search_words_in_any_order(self):
        self.use_create_form()
        for query, count in [("(LAR te", 1), ("te rop", 0), ("ent", 0)]:
            with self.subTest(query=query):
                self.replace_material(query)
                found = [o for o in self.get_options() if "tent (large)" in o]
                self.assertEqual(len(found), count)

    def test_exact_name_comes_first(self):
        for i in range(6):
            MaterialFactory(name=f"a{i} rope", aliases=[])
        self.load_materials_again()
        self.use_create_form()
        self.replace_material("Rope", Keys.ENTER)
        self.assertEqual(self.field("material").get_attribute("value"), "rope")

        # Going through the fields with Tab does not change the material
        self.open_edit_form()
        self.field("material").click()
        self.field("material").send_keys(Keys.TAB)
        self.assertEqual(self.field("material").get_attribute("value"), "rope")
        self.assertEqual(
            self.browser.switch_to.active_element.get_attribute("name"), "amount"
        )

    def test_names_are_escaped(self):
        name = '<b id="injected">bold</b>'
        MaterialFactory(name=name, aliases=[])
        MaterialAliasFactory(name=f"alias {name}", material=self.tent)
        self.load_materials_again()
        self.use_create_form()
        for query in ["<b", "alias", f"unknown {name}"]:
            with self.subTest(query=query):
                self.replace_material(query)
                self.assertIn(name, " ".join(self.get_options()))
                self.assertEqual(self.browser.find_elements(By.ID, "injected"), [])

    def test_materials_are_loaded_when_changed(self):
        self.use_create_form()
        with patch.object(material, "format_json") as format_json:
            self.browser.refresh()
            self.replace_material("rop")
            self.wait_for(lambda: self.assertEqual(len(self.get_options()), 1))
            format_json.assert_not_called()
        self.rope.name = "ropeway"
        self.rope.save()
        self.browser.refresh()
        self.replace_material("rop")
        self.wait_for(lambda: self.assertIn("ropeway", "".join(self.get_options())))
