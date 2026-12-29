from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from booking.models import ListViewFilter, Category


class Command(BaseCommand):
    help = "Imports the default list view filters"

    def add_arguments(self, parser):
        # No arguments
        pass

    FILTERS = [
        {
            "name": "GM Non-food",
            "description": "Lucht, kramen, dranghekken, banken, enz.",
            "included_categories": [],
            "excluded_categories": ["Food"],
            "gm": True,
        },
        {
            "name": "GM Food",
            "description": "Drank, ijs, appels, enz.",
            "included_categories": ["Food"],
            "excluded_categories": [],
            "gm": True,
        },
        {
            "name": "Apparaten",
            "description": "Rook, mobiel geluid, enz.",
            "included_categories": ["Licht en geluid"],
            "excluded_categories": [],
            "gm": False,
        },
    ]

    @staticmethod
    def get_category(name):
        try:
            return Category.objects.get(name=name)
        except Category.DoesNotExist:
            raise CommandError(
                f'The category "{name}" does not exist, run importmaterial first.'
            )

    def import_filters(self):
        for list_view_filter in self.FILTERS:
            filter_object, _ = ListViewFilter.objects.get_or_create(
                name=list_view_filter["name"],
                description=list_view_filter["description"],
                gm=list_view_filter["gm"],
            )
            filter_object.save()
            for name in list_view_filter["included_categories"]:
                filter_object.included_categories.add(self.get_category(name))
            for name in list_view_filter["excluded_categories"]:
                filter_object.excluded_categories.add(self.get_category(name))
        return len(self.FILTERS)

    def handle(self, *args, **options):
        with transaction.atomic():
            num_filters = self.import_filters()
        self.stdout.write(
            self.style.SUCCESS(
                "Successfully imported {} list view filters.".format(num_filters)
            )
        )
