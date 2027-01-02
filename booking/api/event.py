from pathlib import Path
from textwrap import wrap

from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.utils.formats import date_format
from django.utils.http import content_disposition_header
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.utils.text import capfirst
from django.utils.timezone import now
from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.filters import AutoFilter, FilterColumn, Filters
from openpyxl.worksheet.pagebreak import Break
from openpyxl.worksheet.table import Table, TableStyleInfo

from booking.excel import Logo, TextBox, save_with_drawings
from booking.models import PartOfDay
from booking.views import EventListView


def set_value(cell, value):
    """
    Sets the value of a cell without using text from users as a formula.
    """
    cell.value = value
    if cell.data_type == "f":
        cell.data_type = "s"


def parse_amount(amount):
    """
    Returns the amount as a number if possible.
    """
    return float(amount) if amount.isdecimal() else amount


def cm_to_inch(length):
    return length / 2.54


class EventExcelView(EventListView):
    """
    Exports the bookings as a plain list with all details, e.g. for processing the data.
    """

    document_name = gettext_lazy("Material bookings")

    MATERIAL_COLUMN = 4
    CATEGORY_COLUMN = 5
    GM_COLUMN = 6
    WORKWEEK_COLUMN = 10

    def get_bookings(self, booking_filter):
        # The file contains all bookings, the filters are applied to the table instead
        return booking_filter.queryset

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = content_disposition_header(
            True,
            "{document} {event} ({group}) - {downloaded} {date}.xlsx".format(
                document=self.document_name,
                event=context["current_event"].name,
                group=self.get_group_name(context),
                downloaded=_("downloaded on"),
                date=now().strftime("%Y-%m-%d"),
            ),
        )

        workbook = Workbook()

        worksheet = workbook.active
        worksheet.title = _("Bookings")
        self.fill_worksheet(worksheet, context)

        self.save(workbook, response)

        return response

    def save(self, workbook, file):
        workbook.save(file)

    @staticmethod
    def get_group_name(context):
        group = context["current_group"]
        return group.name if group else _("All groups")

    def fill_worksheet(self, worksheet, context):
        columns = [
            (_("Day"), 12),
            (_("Daypart"), 10),
            (_("Amount"), 8),
            (_("Material"), 30),
            (_("Material category"), 25),
            (_("GM"), 10),
            (_("Game"), 30),
            (_("Game location"), 25),
            (_("Group"), 12),
            (_("Workweek"), 10),
            (_("List"), 25),
            (_("Comment"), 50),
        ]

        row_num = 1
        last_cell = None
        exported_bookings = []

        wrapped_alignment = Alignment(vertical="top", wrap_text=True)
        left_alignment = Alignment(horizontal="left")
        right_alignment = Alignment(horizontal="right")
        centered_alignment = Alignment(horizontal="center")

        # Assign the titles for each cell of the header
        for col_num, (column_title, column_width) in enumerate(columns, 1):
            cell = worksheet.cell(row=row_num, column=col_num)
            cell.value = column_title
            # Set column width
            column_letter = get_column_letter(col_num)
            column_dimensions = worksheet.column_dimensions[column_letter]
            column_dimensions.width = column_width

            last_cell = cell

        for day, part_of_days in context["list_views"].items():
            for part_of_day, filters in part_of_days.items():
                for filter, bookings in filters:
                    for booking in bookings:
                        # Skip the header row
                        row_num += 1
                        exported_bookings.append(booking)

                        row = [
                            day,  # 1
                            str(PartOfDay.name_from_code(part_of_day)),  # 2
                            parse_amount(booking.amount),  # 3
                            str(booking),  # 4
                            str(booking.display_category),  # 5
                            int(
                                booking.material.gm if booking.material else False
                            ),  # 6
                            booking.game.name,  # 7
                            booking.game.location,  # 8
                            booking.game.group.name,  # 9
                            int(booking.workweek),  # 10
                            str(filter.name),  # 11
                            booking.comment,  # 12
                        ]

                        # Assign the data for each cell of the row
                        for col_num, cell_value in enumerate(row, 1):
                            cell = worksheet.cell(row=row_num, column=col_num)
                            set_value(cell, cell_value)
                            cell.alignment = wrapped_alignment
                            if col_num == 1:
                                cell.number_format = "dddd"
                                cell.alignment = left_alignment
                            if col_num == 3:
                                cell.alignment = right_alignment
                            if col_num == 6 or col_num == 10:
                                cell.number_format = '"{}";;"{}";'.format(
                                    _("Yes"), _("No")
                                )
                                cell.alignment = centered_alignment

                            last_cell = cell

        if last_cell.row == 1:
            # Add empty row for valid table
            last_cell = worksheet.cell(row=2, column=last_cell.column)

        tab = Table(displayName="Table1", ref="A1:{}".format(last_cell.coordinate))

        # Add a default style with striped rows and banded columns
        style = TableStyleInfo(
            name="TableStyleMedium15",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=False,
            showColumnStripes=False,
        )
        tab.tableStyleInfo = style
        worksheet.add_table(tab)

        self.filter_table(
            worksheet, tab, self.get_criteria(context["filter"], exported_bookings)
        )

    def get_criteria(self, booking_filter, bookings):
        """
        Translates the filters of the page to filters for the columns of the table.
        :param BookingFilter booking_filter: filter from the UI
        :param list[Booking] bookings: all bookings in the table
        :return dict[int, set[str]]: shown values per column number
        """
        criteria = {}

        def restrict(column, values):
            criteria[column] = criteria.get(column, values) & values

        active = booking_filter.active_filters
        selected = booking_filter.form.cleaned_data if active else {}
        custom = {str(_("Custom material"))}
        not_custom = {str(b.display_category) for b in bookings if b.material} - custom

        if "gm" in active:
            gm = selected["gm"] == "True"
            restrict(self.GM_COLUMN, {_("Yes") if gm else _("No")})
            if not gm:
                # It is unknown whether GM is needed for custom materials
                restrict(self.CATEGORY_COLUMN, not_custom)
        if "workweek" in active:
            workweek = selected["workweek"] == "True"
            restrict(self.WORKWEEK_COLUMN, {_("Yes") if workweek else _("No")})
        if "is_custom_material" in active:
            restrict(
                self.CATEGORY_COLUMN,
                custom if selected["is_custom_material"] else not_custom,
            )
        if "categories" in active:
            category = selected["categories"]
            inside, outside = [], []
            for b in bookings:
                matches = b.material and category in b.material.categories.all()
                (inside if matches else outside).append(b)
            shown = {str(b.display_category) for b in inside}
            if shown.isdisjoint(str(b.display_category) for b in outside):
                restrict(self.CATEGORY_COLUMN, shown)
            else:
                # The table only contains the first category of a material, so here the
                #  category column cannot tell which materials belong to the category
                restrict(self.MATERIAL_COLUMN, {str(b) for b in inside})

        return criteria

    def filter_table(self, worksheet, table, criteria):
        """
        Sets the filters of the table. Excel only evaluates filters when the user
        changes them, so this hides the rows as well.
        """
        if not criteria:
            return

        table.autoFilter = AutoFilter(
            ref=table.ref,
            filterColumn=[
                FilterColumn(
                    colId=column - 1,
                    filters=Filters(
                        blank="" in values or None,
                        # A filter needs a value, also if it does not match any row
                        filter=sorted(values - {""}) or ["-"],
                    ),
                )
                for column, values in sorted(criteria.items())
            ],
        )

        def get_text(row, column):
            value = row[column - 1].value
            if column in (self.GM_COLUMN, self.WORKWEEK_COLUMN):
                return _("Yes") if value else _("No")
            return value or ""

        for row in worksheet.iter_rows(min_row=2):
            if any(get_text(row, col) not in vals for col, vals in criteria.items()):
                worksheet.row_dimensions[row[0].row].hidden = True


class EventExcelPrintView(EventExcelView):
    """
    Exports the same table as the plain list, but ready for printing on portrait A4
    pages. Every daypart starts on a new page.
    The list for a single group shows the games. The list for all groups shows the
    groups instead, as there is no space for both.
    """

    document_name = gettext_lazy("Material list")

    # Width, horizontal alignment and text wrapping of the columns. The visible columns
    #  have a total width of 99, while about 100 fits on the page. Scaling to the page
    #  width is not an option, as Excel then ignores the page breaks.
    COLUMNS = {
        "A": (3.77734375, "left", False),  # Day
        "B": (2.44140625, None, False),  # Daypart, only shows the first letters
        "C": (8, "right", False),  # Amount
        "D": (19.5546875, None, True),  # Material
        "E": (25, None, False),  # Material category
        "F": (10, "center", False),  # GM
        "G": (17.44140625, None, False),  # Game
        "H": (25, None, False),  # Game location
        "I": (17.44140625, None, True),  # Group
        "J": (10, "center", False),  # Workweek
        "K": (8, None, False),  # List, continues in the next cell if that is empty
        "L": (39.8, None, True),  # Comment
    }
    ALWAYS_HIDDEN = {"E", "F", "H", "J"}

    # In points
    LINE_HEIGHT = 15
    TEXT_BOX_HEIGHT = 22

    # Position in the page header, file, width and height in points
    LOGOS = [
        ("L", "djr_theme/img/logo-print.png", 43.5, 36),
        ("R", "djr_theme/img/logo-mb-print.png", 35, 36),
    ]

    def save(self, workbook, file):
        logos = [
            Logo(position, Path(finders.find(path)).read_bytes(), width, height)
            for position, path, width, height in self.LOGOS
        ]
        save_with_drawings(
            workbook,
            file,
            logos,
            self.text_boxes,
            last_column=len(self.COLUMNS),
            height=self.TEXT_BOX_HEIGHT,
        )

    def fill_worksheet(self, worksheet, context):
        super().fill_worksheet(worksheet, context)

        hidden = self.ALWAYS_HIDDEN | {"I" if context["current_group"] else "G"}
        self.format_columns(worksheet, hidden)
        self.text_boxes = []
        self.format_days(worksheet)
        self.set_up_page(
            worksheet, self.get_title(context), context["current_event"].name
        )

    def get_title(self, context):
        """
        Returns the title with the group and the active filters, such that a filtered
        list cannot be mistaken for a complete list.
        """
        title = f"{self.document_name} {self.get_group_name(context)}"
        filters = context["filter"].active_filter_labels
        return f"{title} – {', '.join(filters)}" if filters else title

    def format_columns(self, worksheet, hidden):
        for letter, (width, horizontal, wrap) in self.COLUMNS.items():
            wrap = wrap and letter not in hidden
            worksheet.column_dimensions[letter].width = width
            worksheet.column_dimensions[letter].hidden = letter in hidden
            header, *cells = worksheet[letter]
            if wrap:
                header.alignment = Alignment(wrap_text=True)
            for cell in cells:
                cell.alignment = Alignment(
                    horizontal=horizontal, vertical="top", wrap_text=wrap
                )

    def add_text_box(self, worksheet, row):
        """
        Adds a text box with the day and the daypart above the data in the row. Excel
        cannot show these in the page header, as that is the same on every page.
        """
        day, part_of_day = row[0], row[1]
        self.text_boxes.append(
            TextBox(
                day.row,
                f"{capfirst(date_format(day.value, 'l j F'))} – {part_of_day.value}",
            )
        )

        # Excel does not adjust the height of this row to the text, so estimate the
        #  number of lines. The data is at the bottom, below the text box.
        lines = 1
        for cell in row:
            if cell.alignment.wrap_text and cell.value:
                width = int(self.COLUMNS[cell.column_letter][0] * 0.9)
                lines = max(lines, len(wrap(str(cell.value), width)))
            cell.alignment = Alignment(
                horizontal=cell.alignment.horizontal,
                vertical="bottom",
                wrap_text=cell.alignment.wrap_text,
            )
        worksheet.row_dimensions[day.row].height = (
            self.TEXT_BOX_HEIGHT + lines * self.LINE_HEIGHT
        )

    def format_days(self, worksheet):
        """
        Shortens the days, adds the page breaks with the text boxes and clears the empty
        comments.
        """
        previous = None
        last_row_before = None
        has_page = is_on_page = False
        for row in worksheet.iter_rows(min_row=2):
            day, part_of_day, comment = row[0], row[1], row[11]
            if day.value is None:
                continue  # the empty row of a table without bookings

            # The cell remains a date. Excel has no format for a weekday of two letters
            #  that works for every language, so the format consists of the letters.
            day.number_format = '"{}"'.format(date_format(day.value, "D")[:2])

            if not (comment.value or "").strip():
                # The name of the list does not continue in a cell with an empty string
                comment.value = None

            current = (day.value, part_of_day.value)
            if current != previous:
                previous = current
                last_row_before = day.row - 1
                is_on_page = False

            # A daypart of which all rows are hidden does not get a page
            if not is_on_page and not worksheet.row_dimensions[day.row].hidden:
                if has_page:
                    worksheet.row_breaks.append(Break(id=last_row_before))
                has_page = is_on_page = True
                self.add_text_box(worksheet, row)

    @staticmethod
    def set_up_page(worksheet, title, event_name):
        worksheet.print_title_rows = "1:1"
        # Without this, the text boxes could cause an extra page for the next column.
        #  These are all rows of a worksheet, so that added rows are printed as well.
        worksheet.print_area = "A1:L1048576"
        # Aligns the table with the page header, which is a bit wider
        worksheet.print_options.horizontalCentered = True
        worksheet.page_setup.paperSize = worksheet.PAPERSIZE_A4
        worksheet.page_setup.orientation = worksheet.ORIENTATION_PORTRAIT
        margins = worksheet.page_margins
        margins.left = margins.right = cm_to_inch(0.6)
        margins.top = cm_to_inch(2.4)  # leaves space for the logo
        margins.bottom = cm_to_inch(1.9)
        margins.header = margins.footer = cm_to_inch(0.8)

        # A page header has at most 255 characters, including the codes for the style.
        #  An ampersand starts a code.
        title, event_name = (
            text.replace("&", "&&") for text in (title[:120], event_name[:70])
        )
        # The logos
        worksheet.oddHeader.left.text = "&G"
        worksheet.oddHeader.right.text = "&G"
        header = worksheet.oddHeader.center
        header.text = f'{title}\n&"-,Regular"&11 {event_name}'
        header.font = "-,Bold"
        header.size = 14

        worksheet.sheet_view.view = "pageLayout"
        worksheet.sheet_view.zoomScaleNormal = 100
