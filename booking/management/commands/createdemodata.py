import base64
from datetime import datetime, time, timedelta
from io import BytesIO, StringIO
from random import Random

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group as DjangoGroup
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify
from django.utils.timezone import localdate, make_aware
from djmoney.money import Money
from PIL import Image, ImageDraw, ImageFont

from booking.management import demo_data
from booking.models import (
    Booking,
    Category,
    Event,
    Game,
    Location,
    Material,
    MaterialAlias,
    MaterialAttachment,
    MaterialImage,
    PartOfDay,
    RateClass,
)
from users.models import Group


class Command(BaseCommand):
    help = (
        "Fills an empty database with realistic fake data for trying out the "
        "application. Creates users with a publicly known password, so it only works "
        "in debug mode."
    )

    PASSWORD = "demo"
    COLORS = ["#b5423c", "#2f6f9f", "#3d7f4f", "#a8651a", "#6b4c93", "#2b7a78"]

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Do nothing if there is data already, instead of failing",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data can only be created in debug mode.")
        if any(m.objects.exists() for m in (get_user_model(), Material, Event, Group)):
            if options["if_empty"]:
                return
            raise CommandError("The database is not empty.")

        # The same data on every run, only the dates depend on today
        self.random = Random(2026)
        with transaction.atomic():
            for command in ("creategroups", "importmaterial", "importfilters"):
                call_command(command, stdout=StringIO())
            self.create_users()
            self.create_categories()
            self.create_rate_classes()
            self.fill_materials()
            self.create_events()

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {Material.objects.count()} materials, "
                f"{Event.objects.count()} events, {Game.objects.count()} games and "
                f"{Booking.objects.count()} bookings."
            )
        )
        self.stdout.write(f'All users have the password "{self.PASSWORD}":')
        for user in get_user_model().objects.order_by("pk"):
            role = "superuser" if user.is_superuser else user.groups.first()
            self.stdout.write(f"  {user.email} ({role or user.group or 'no group'})")

    def create_users(self):
        users = get_user_model().objects
        users.create_superuser(
            "beheer@example.com",
            self.PASSWORD,
            first_name="Marieke",
            last_name="van den Berg",
        )
        users.create_user(
            "materiaal@example.com",
            self.PASSWORD,
            first_name="Kees",
            last_name="Oomen",
        ).groups.add(DjangoGroup.objects.get(name="MB"))
        users.create_user(
            "nieuw@example.com", self.PASSWORD, first_name="Tess", last_name="Bakker"
        )
        self.leaders = {}
        for first_name, last_name, group_name in demo_data.LEADERS:
            leader = users.create_user(
                f"{first_name.lower()}@example.com",
                self.PASSWORD,
                first_name=first_name,
                last_name=last_name,
                group=Group.objects.get(name=group_name),
            )
            self.leaders.setdefault(leader.group, []).append(leader)

    def create_categories(self):
        # The original data has materials without a category
        unnamed = Category.objects.get(name="")
        for material in unnamed.materials.all():
            material.categories.set([Category.objects.get(name="Onbekend")])
        unnamed.delete()

        for name, (parent_name, prefixes) in demo_data.SUBCATEGORIES.items():
            parent = Category.objects.get(name=parent_name)
            category = Category.objects.create(name=name, parent=parent)
            for material in parent.materials.all():
                if material.name.lower().startswith(prefixes):
                    material.categories.set([category])

    def create_rate_classes(self):
        for name, (description, rate) in demo_data.RATE_CLASSES.items():
            RateClass.objects.create(
                name=name, description=description, rate=Money(rate, "EUR")
            )

    def fill_materials(self):
        locations = {location.name: location for location in Location.objects.all()}
        rate_classes = {rate.name: rate for rate in RateClass.objects.all()}
        for material in Material.objects.prefetch_related("categories"):
            if material.description == material.name:
                material.description = ""
            if material.name in demo_data.GM_FOOD:
                material.gm = True
            defaults = demo_data.CATEGORY_DEFAULTS.get(
                material.categories.all()[0].name
            )
            if defaults:
                location, highest_stock, rate_class = defaults
                material.location = locations[location]
                # As in reality, not everything has been counted
                if self.random.random() < 0.8:
                    material.stock_value = self.random.randint(1, highest_stock)
                if rate_class and material.stock_value and self.random.random() < 0.5:
                    material.rate_class = rate_classes[rate_class]
                    material.lendable = True
                    material.lendable_stock_value = self.random.randint(
                        1, material.stock_value
                    )
            details = demo_data.MATERIALS.get(material.name)
            if details:
                material.description = details["description"].replace(
                    "{image}", self.embedded_image(material.name)
                )
                stock, lendable_stock, material.stock_unit = details["stock"]
                material.stock_value = stock
                material.lendable_stock_value = lendable_stock
                material.lendable = lendable_stock is not None
                if not material.lendable:
                    material.rate_class = None
            material.save()

        for name, details in demo_data.MATERIALS.items():
            material = Material.objects.get(name=name)
            for alias in details["aliases"]:
                MaterialAlias.objects.create(name=alias, material=material)
            for number in range(details["images"]):
                self.add_image(material, number)
            if "attachment" in details:
                attachment = MaterialAttachment(
                    material=material, description=details["attachment"]
                )
                attachment.attachment.save(
                    f"{slugify(details['attachment'])}.pdf",
                    ContentFile(self.draw(details["attachment"], "white", "PDF")),
                )
        for name in demo_data.MATERIALS_WITH_IMAGE:
            self.add_image(Material.objects.get(name=name))

    def add_image(self, material, number=0):
        text = f"{material.name} ({number + 1})" if number else material.name
        # An order of 0 would be replaced by a number after all other images
        image = MaterialImage(material=material, image_order=number + 1)
        image.image.save(
            f"{slugify(text)}.jpg",
            ContentFile(self.draw(text, self.random.choice(self.COLORS))),
        )

    def embedded_image(self, text):
        data = base64.b64encode(self.draw(text, self.COLORS[0], size=(400, 300)))
        return (
            f'<img src="data:image/jpeg;base64,{data.decode()}" alt="{text}" '
            'width="400" height="300">'
        )

    @staticmethod
    def draw(text, color, image_format="JPEG", size=(1200, 900)):
        """
        Returns the content of an image that shows the text.
        """
        image = Image.new("RGB", size, color)
        draw = ImageDraw.Draw(image)
        width, height = size
        foreground = "black" if color == "white" else "white"
        margin = width // 30
        draw.rectangle(
            (margin, margin, width - margin, height - margin),
            outline=foreground,
            width=width // 200,
        )
        # As large as possible within the frame
        font_size = width // 8
        while font_size > 10:
            font = ImageFont.load_default(font_size)
            if draw.textlength(text, font=font) < width - 4 * margin:
                break
            font_size -= 4
        draw.text(
            (width / 2, height / 2), text, fill=foreground, font=font, anchor="mm"
        )
        output = BytesIO()
        image.save(output, image_format)
        return output.getvalue()

    def create_events(self):
        for data in demo_data.EVENTS:
            start, end = (self.day(offset) for offset in data["event"])
            name = data["name"].format(year=start.year)
            booking_start, booking_end, privileged_end = (
                make_aware(datetime.combine(self.day(offset), time(20)))
                for offset in data["booking"]
            )
            event = Event.objects.create(
                name=name,
                slug=slugify(name),
                visible=data.get("visible", True),
                booking_start=booking_start,
                booking_end=booking_end,
                privileged_booking_end=privileged_end,
                event_start=start,
                event_end=end,
            )
            # strict=False: events do not need games for all groups
            for (group, leaders), number in zip(
                self.leaders.items(), data["games"], strict=False
            ):
                for game in self.random.sample(demo_data.GAMES, number):
                    self.create_game(event, group, self.random.choice(leaders), *game)

    @staticmethod
    def day(offset):
        return localdate() + timedelta(days=offset)

    def create_game(self, event, group, leader, name, location, bookings):
        evening = name in ("Bonte avond", "Kampvuur met marshmallows", "Casino")
        game = Game.objects.create(
            creator=leader,
            name=name,
            day=self.random.choice(event.days),
            group=group,
            event=event,
            part_of_day=(
                PartOfDay.EVENING
                if evening
                else self.random.choice([PartOfDay.MORNING, PartOfDay.AFTERNOON])
            ),
            location=location,
        )
        for material_name, amount, *comment in bookings:
            custom = material_name.startswith("+")
            workweek = material_name.startswith("*")
            material_name = material_name.lstrip("+*")
            Booking.objects.create(
                requester=leader,
                game=game,
                material=(None if custom else Material.objects.get(name=material_name)),
                custom_material=material_name if custom else None,
                workweek=workweek,
                comment=comment[0] if comment else "",
                amount=amount,
            )
