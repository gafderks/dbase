import io
from datetime import date, datetime, timedelta
from xml.etree import ElementTree
from zipfile import ZipFile

from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape
from openpyxl import load_workbook
from openpyxl.utils.datetime import from_excel, to_excel

from booking.models import Booking, PartOfDay
from booking.tests.factories import BookingFactory, CategoryFactory, EventFactory
from booking.tests.factories import GameFactory, MaterialFactory
from users.tests.factories import GroupFactory, SuperUserFactory, UserFactory


class EventExcelViewTest(TestCase):
    def test_can_export_excel(self):
        game = GameFactory()
        bookings = BookingFactory.create_batch(5, game=game)
        self.client.force_login(game.creator)
        response = self.client.get(
            reverse(
                "booking:api:excel_event",
                kwargs={
                    "event_slug": game.event.slug,
                    "group_slug": game.creator.group.slug,
                },
            )
        )
        self.assertEqual(
            response["content-type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    def test_cannot_export_excel_not_allowed(self):
        other_group = GroupFactory()
        game = GameFactory(group=other_group)
        bookings = BookingFactory.create_batch(5, game=game)
        self.client.force_login(UserFactory())  # not from 'other_group'
        response = self.client.get(
            reverse(
                "booking:api:excel_event",
                kwargs={
                    "event_slug": game.event.slug,
                    "group_slug": game.creator.group.slug,
                },
            )
        )
        self.assertEqual(response.status_code, 403)


class EventExcelPrintViewTest(TestCase):
    def setUp(self):
        self.user = SuperUserFactory()
        self.event = EventFactory()

    def book(self, day=0, part_of_day=PartOfDay.MORNING, **kwargs):
        return BookingFactory(
            game=GameFactory(
                creator=self.user,
                event=self.event,
                day=self.event.event_start + timedelta(days=day),
                part_of_day=part_of_day,
            ),
            **kwargs,
        )

    def export(self, group_slug=None, name="excel_event_print", **filters):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse(
                f"booking:api:{name}",
                args=[self.event.slug, group_slug or self.user.group.slug],
            ),
            filters,
        )
        self.assertEqual(response.status_code, 200)
        return load_workbook(io.BytesIO(response.content)).active

    def test_every_daypart_starts_on_new_page(self):
        self.book()
        self.book()
        self.book(part_of_day=PartOfDay.EVENING)
        self.book(day=1, part_of_day=PartOfDay.EVENING)
        sheet = self.export()
        # A break comes after the row with the id
        self.assertEqual([b.id for b in sheet.row_breaks.brk], [3, 4])

    def get_text_boxes(self, **filters):
        """Returns the text boxes as row number and text."""
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("booking:api:excel_event_print", args=[self.event.slug, "all"]),
            filters,
        )
        with ZipFile(io.BytesIO(response.content)) as file:
            if "xl/drawings/drawing1.xml" not in file.namelist():
                return []
            self.assertIn("/xl/drawings/", file.read("[Content_Types].xml").decode())
            drawing = ElementTree.fromstring(file.read("xl/drawings/drawing1.xml"))
        return [
            (int(anchor.find("{*}from/{*}row").text) + 1, anchor.find(".//{*}t").text)
            for anchor in drawing
        ]

    def test_text_box_with_day_on_every_daypart(self):
        self.event.event_start = date(2027, 7, 14)
        self.event.event_end = date(2027, 7, 18)
        self.event.save()
        self.book()
        self.book()
        self.book(part_of_day=PartOfDay.EVENING)
        self.book(day=1)
        self.assertEqual(
            self.get_text_boxes(),
            [
                (2, "Woensdag 14 juli – Ochtend"),
                (4, "Woensdag 14 juli – Avond"),
                (5, "Donderdag 15 juli – Ochtend"),
            ],
        )

    def test_text_box_is_on_first_visible_row(self):
        self.assertEqual(self.get_text_boxes(), [])
        category = CategoryFactory()
        for name, gm in (("a", False), ("b", True)):
            material = MaterialFactory(name=name, gm=gm)
            material.categories.set([category])
            self.book(material=material)
        self.assertEqual([row for row, _ in self.get_text_boxes(gm="True")], [3])
        self.assertEqual([row for row, _ in self.get_text_boxes()], [2])

    def test_row_with_text_box_has_space_for_data(self):
        self.book(comment="word " * 40)
        self.book(comment="word " * 40)
        sheet = self.export()
        # 200 characters do not fit on 5 lines
        self.assertGreaterEqual(sheet.row_dimensions[2].height, 22 + 6 * 15)
        self.assertEqual(sheet["L2"].alignment.vertical, "bottom")
        self.assertTrue(sheet["L2"].alignment.wrap_text)
        # Excel determines the height of the other rows
        self.assertIsNone(sheet.row_dimensions[3].height)
        self.assertEqual(sheet["L3"].alignment.vertical, "top")

    def test_page_setup(self):
        self.book()
        sheet = self.export()
        self.assertEqual(sheet.page_setup.orientation, "portrait")
        self.assertEqual(int(sheet.page_setup.paperSize), 9)  # A4
        self.assertEqual(sheet.print_title_rows, "$1:$1")
        self.assertIn("$A$1:$L$1048576", sheet.print_area)
        self.assertTrue(sheet.print_options.horizontalCentered)
        # Excel ignores page breaks when fitting to a page
        self.assertFalse(sheet.sheet_properties.pageSetUpPr.fitToPage)

    def test_visible_columns_fit_on_page(self):
        self.book()
        for group_slug, visible in ((None, "ABCDGKL"), ("all", "ABCDIKL")):
            with self.subTest(group_slug=group_slug):
                sheet = self.export(group_slug)
                widths = {
                    letter: dimension.width
                    for letter, dimension in sheet.column_dimensions.items()
                    if not dimension.hidden
                }
                self.assertEqual("".join(sorted(widths)), visible)
                # A width of 100 just fits, 104 does not
                self.assertLessEqual(sum(widths.values()), 99.1)

    def test_same_data_as_plain_list(self):
        self.book(comment="")
        self.book(comment="=1+1", amount="4 rolls")
        self.book(day=1, amount="12")

        def get_rows(name):
            sheet = self.export("all", name=name)
            return [
                # The format of the day differs, so it is not always read as a date
                [to_excel(v) if isinstance(v, datetime) else v or None for v in row]
                for row in sheet.values
            ]

        rows = get_rows("excel_event_print")
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows, get_rows("excel_event"))

    def test_title_contains_group(self):
        self.user.group.name = "R&D 5/6"
        self.user.group.save()
        self.book()
        self.assertEqual(self.get_title(), "Materiaallijst R&&D 5/6")

    def get_title(self, *args, **filters):
        header = self.export(*args, **filters).oddHeader.center.text
        return header.splitlines()[0]

    def test_header_contains_event_name_and_logos(self):
        self.event.name = "2027 Speel & doe"
        self.event.save()
        for has_bookings in (False, True):
            with self.subTest(has_bookings=has_bookings):
                if has_bookings:
                    self.book()
                sheet = self.export()
                self.assertEqual(sheet.oddHeader.left.text, "&G")
                self.assertEqual(sheet.oddHeader.right.text, "&G")
                event_name = sheet.oddHeader.center.text.splitlines()[1]
                self.assertEqual(event_name.strip(), "2027 Speel && doe")

                content = self.client.get(
                    reverse(
                        "booking:api:excel_event_print", args=[self.event.slug, "all"]
                    )
                ).content
                with ZipFile(io.BytesIO(content)) as file:
                    for number in (1, 2):
                        logo = file.read(f"xl/media/logo{number}.png")
                        self.assertTrue(logo.startswith(b"\x89PNG"))
                    vml = file.read("xl/drawings/vmlDrawing1.vml").decode()
                    self.assertIn('id="LH"', vml)
                    self.assertIn('id="RH"', vml)
                    sheet_xml = file.read("xl/worksheets/sheet1.xml").decode()
                self.assertIn("legacyDrawingHF", sheet_xml)
                self.assertIn("Materiaallijst Alle groepen\n", sheet_xml)

    def test_long_names_fit_in_header(self):
        self.user.group.name = "G" * 250
        self.user.group.save()
        self.event.name = "E" * 150
        self.event.save()
        self.book()
        self.assertLessEqual(len(str(self.export().oddHeader)), 255)

    def test_title_contains_filters(self):
        category = CategoryFactory(name="Touw")
        for filters, title in (
            ({"gm": "True"}, "GM benodigd"),
            ({"gm": "False"}, "GM niet nodig"),
            ({"workweek": "True", "gm": "True"}, "GM benodigd, Nodig in werkweek"),
            ({"categories": category.pk}, "Touw"),
            ({"is_custom_material": "true"}, "Alleen aangepaste materialen"),
            ({"is_custom_material": "false"}, "Geen aangepaste materialen"),
        ):
            with self.subTest(filters=filters):
                text = self.get_title("all", **filters)
                prefix, _, labels = text.partition(" – ")
                self.assertEqual(prefix, "Materiaallijst Alle groepen")
                self.assertCountEqual(labels.split(", "), title.split(", "))

    def get_visible_materials(self, sheet):
        return [
            row[3].value
            for row in sheet.iter_rows(min_row=2)
            if not sheet.row_dimensions[row[0].row].hidden
        ]

    def get_filters(self, sheet):
        return {
            column.colId: column.filters.filter
            for column in sheet.tables["Table1"].autoFilter.filterColumn
        }

    def test_filters_hide_same_bookings_as_page(self):
        rope, wood = CategoryFactory(name="A rope"), CategoryFactory(name="B wood")
        for name, gm, categories in (
            ("rope", True, [rope]),
            ("plank", False, [wood]),
            ("swing", False, [rope, wood]),
            ("nothing", False, []),
        ):
            material = MaterialFactory(name=name, gm=gm)
            material.categories.set(categories)
            self.book(material=material, workweek=name in ("rope", "swing"))
        self.book(material=None, custom_material="custom", workweek=True)

        for filters in (
            {"gm": "True"},
            {"gm": "False"},
            {"workweek": "True"},
            {"workweek": "False"},
            {"is_custom_material": "true"},
            {"is_custom_material": "false"},
            {"categories": rope.pk},
            {"categories": wood.pk},
            {"gm": "False", "workweek": "True"},
            {"gm": "False", "categories": rope.pk},
            {"gm": "False", "is_custom_material": "true"},
        ):
            page = self.client_page(filters)
            for name in ("excel_event", "excel_event_print"):
                with self.subTest(filters=filters, name=name):
                    sheet = self.export("all", name=name, **filters)
                    self.assertEqual(sheet.max_row, 6)
                    self.assertCountEqual(self.get_visible_materials(sheet), page)
                    self.assertTrue(self.get_filters(sheet))

    def client_page(self, filters):
        """Returns the materials that the page shows."""
        self.client.force_login(self.user)
        context = self.client.get(
            reverse("booking:event_list_group", args=[self.event.slug, "all"]), filters
        ).context
        return [
            str(booking)
            for part_of_days in context["list_views"].values()
            for lists in part_of_days.values()
            for _, bookings in lists
            for booking in bookings
        ]

    def test_filter_is_set_on_column(self):
        self.book(material=MaterialFactory(gm=True))
        self.assertEqual(self.get_filters(self.export("all", gm="True")), {5: ["Ja"]})
        self.assertEqual(self.get_filters(self.export("all")), {})

    def test_no_page_for_hidden_daypart(self):
        for part_of_day, gm in (
            (PartOfDay.MORNING, True),
            (PartOfDay.AFTERNOON, False),
            (PartOfDay.EVENING, False),
            (PartOfDay.EVENING, True),
        ):
            self.book(part_of_day=part_of_day, material=MaterialFactory(gm=gm))
        sheet = self.export("all", gm="True")
        self.assertEqual([b.id for b in sheet.row_breaks.brk], [3])

    def test_day_is_date_shown_with_two_letters(self):
        self.book()
        cell = self.export()["A2"]
        letters = ["ma", "di", "wo", "do", "vr", "za", "zo"]
        weekday = self.event.event_start.weekday()
        self.assertEqual(cell.number_format, f'"{letters[weekday]}"')
        self.assertEqual(from_excel(cell.value).date(), self.event.event_start)

    def test_list_continues_in_empty_comment(self):
        for comment in ("", " ", None):
            with self.subTest(comment=comment):
                Booking.objects.all().delete()
                self.book(comment=comment)
                sheet = self.export()
                self.assertIsNone(sheet["L2"].value)
                self.assertNotIn(sheet["L2"].data_type, ("s", "inlineStr"))
                self.assertFalse(sheet["K2"].alignment.wrap_text)

    def test_comment_wraps(self):
        self.book(comment="=1+1")
        cell = self.export()["L2"]
        self.assertTrue(cell.alignment.wrap_text)
        self.assertEqual(cell.data_type, "s")

    def test_without_bookings(self):
        sheet = self.export()
        self.assertEqual(sheet.tables["Table1"].ref, "A1:L2")
        self.assertEqual(len(sheet.row_breaks.brk), 0)

    def test_cannot_export_other_group(self):
        self.client.force_login(UserFactory())
        response = self.client.get(
            reverse(
                "booking:api:excel_event_print",
                args=[self.event.slug, GroupFactory().slug],
            )
        )
        self.assertEqual(response.status_code, 403)

    def test_page_links_to_both_exports_with_filters(self):
        self.client.force_login(self.user)
        for group_slug in (self.user.group.slug, "all"):
            args = [self.event.slug, group_slug]
            for query in ("", "?gm=True&workweek=False"):
                page = self.client.get(
                    reverse("booking:event_list_group", args=args) + query
                )
                for name in ("excel_event", "excel_event_print"):
                    url = escape(reverse(f"booking:api:{name}", args=args) + query)
                    self.assertContains(page, f'href="{url}"')
