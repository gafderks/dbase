from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase

from booking.models import ListViewFilter, Location, Material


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
