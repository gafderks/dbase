from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from booking.management import demo_data
from booking.models import Booking, Event, ListViewFilter, Location, Material


class ImportCommandsTest(TestCase):
    def test_import_filters_after_materials(self):
        call_command("importmaterial", stdout=StringIO())
        call_command("importfilters", stdout=StringIO())
        self.assertTrue(Material.objects.filter(name="springkussen", gm=True).exists())
        self.assertTrue(Location.objects.filter(name="Geluidshok").exists())
        food = ListViewFilter.objects.get(name="GM Food")
        self.assertEqual([str(c) for c in food.included_categories.all()], ["Food"])

    def test_import_filters_explains_missing_categories(self):
        with self.assertRaisesMessage(CommandError, "run importmaterial first"):
            call_command("importfilters")
        self.assertFalse(ListViewFilter.objects.exists())


class CreateDemoDataSafetyTest(TestCase):
    def test_refuses_outside_debug_mode(self):
        with self.assertRaisesMessage(CommandError, "debug mode"):
            call_command("createdemodata")
        self.assertFalse(get_user_model().objects.exists())

    @override_settings(DEBUG=True)
    def test_refuses_if_there_is_data(self):
        get_user_model().objects.create_user("someone@example.com", "secret")
        with self.assertRaisesMessage(CommandError, "not empty"):
            call_command("createdemodata")
        call_command("createdemodata", if_empty=True)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertFalse(Material.objects.exists())


@override_settings(DEBUG=True)
class CreateDemoDataTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("createdemodata", stdout=StringIO())

    def test_events_have_every_status(self):
        self.assertEqual(
            {event.booking_status for event in Event.objects.all()},
            set(Event.BookingStatus),
        )

    def test_home_page_shows_opened_event_with_bookings(self):
        self.assertTrue(
            self.client.login(username="lotte@example.com", password="demo")
        )
        event = self.client.get(reverse("booking:index"), follow=True).context[
            "current_event"
        ]
        self.assertEqual(event.booking_status, Event.BookingStatus.OPENED)
        self.assertTrue(
            Booking.objects.filter(
                game__event=event, requester__email="lotte@example.com"
            ).exists()
        )

    def test_some_food_needs_gm(self):
        food = Material.objects.filter(categories__name__in=["Food", "Dranken"])
        self.assertCountEqual(
            food.filter(gm=True).values_list("name", flat=True), demo_data.GM_FOOD
        )
        self.assertTrue(Booking.objects.filter(material__in=food, material__gm=False))

    def test_opened_event_has_gm_food_list(self):
        self.client.login(username="materiaal@example.com", password="demo")
        event = next(
            e
            for e in Event.objects.all()
            if e.booking_status == Event.BookingStatus.OPENED
        )
        response = self.client.get(
            reverse("booking:event_list_group", args=[event.slug, "all"])
        )
        names = {
            str(list_view_filter.name)
            for part_of_days in response.context["list_views"].values()
            for lists in part_of_days.values()
            for list_view_filter, _ in lists
        }
        self.assertIn("GM Food", names)

    def test_bookings_are_varied(self):
        self.assertTrue(Booking.objects.filter(material=None).exists())
        self.assertTrue(Booking.objects.filter(workweek=True).exists())
        self.assertTrue(Booking.objects.exclude(comment="").exists())

    def test_materials_have_details(self):
        material = Material.objects.get(name="jenga groot")
        self.assertIn('<img src="data:image/jpeg;base64,', material.safe_description)
        self.assertEqual([i.image_order for i in material.images.all()], [1, 2])
        self.assertEqual(material.lendable_stock, "3")
        self.assertTrue(material.aliases.filter(name="stapeltoren").exists())
