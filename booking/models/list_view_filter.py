from adminsortable.models import SortableMixin
from django.db import models
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from mptt.models import TreeManyToManyField

from booking.models import Category
from booking.models.category import get_all_subcategories


class ListViewFilter(SortableMixin):
    """
    Filter for bookings.
    Filters partition bookings into groups based on the filter attributes.
    When a filter is run, it outputs two sets of bookings, the bookings that belong to
    the group defined by the filter (in-set) and the bookings that do not match the
    attributes of the filter (out-set). The latter bookings are typically used as input
    for other filters to create a pipeline of filters.

    The following filter attributes can be set:
      - included_categories: type Category[]
        in-set:  bookings of materials that have any of their categories in the supplied
                 categories.
        out-set: bookings of materials for which none of its categories matches one of
                 the supplied categories.
      - excluded_categories: type Category[]
        Note: the in-set and out-set are the swapped in-set and out-set for
        included_categories.
        in-set:  bookings of materials for which none of its categories matches one of
                 the supplied categories.
        out-set: bookings of materials that have any of their categories in the supplied
                 categories.
      - gm: type bool
        in-set:  bookings of materials for which the gm attribute matches the supplied
                 boolean value.
        out-set: bookings of materials for which the gm attribute does not match the
                 supplied boolean value.

    If a filter attribute is None or an empty list, its in-set will contain all bookings
    and its out-set will contain no bookings.
    If a category is both in included_categories and in excluded_categories, all
    bookings with this category will be put in the out-set.
    The in-sets for all filter attributes are combined by intersection to create the
    filter's in-set. The out-sets are combined by union. The filter's out-set is the
    complement of its in-set.
    """

    name = models.CharField(verbose_name=_("name"), max_length=150, unique=True)
    description = models.CharField(
        verbose_name=_("description"), max_length=250, blank=True
    )
    enabled = models.BooleanField(verbose_name=_("Enabled"), default=True)
    the_order = models.PositiveIntegerField(
        default=0, editable=False, db_index=True, verbose_name=_("Filter order")
    )

    included_categories = TreeManyToManyField(
        Category,
        verbose_name=_("included categories"),
        related_name="+",
        blank=True,
        help_text=_(
            "Materials from these categories and their subcategories will be part of the list."
        ),
    )
    excluded_categories = TreeManyToManyField(
        Category,
        verbose_name=_("excluded categories"),
        related_name="+",
        blank=True,
        help_text=_(
            "Materials from these categories and their subcategories will <strong>not</strong> be part of the list."
        ),
    )
    gm = models.BooleanField(
        null=True,
        verbose_name=_("GM"),
        help_text=_("Setting <em>Unknown</em> disables the condition."),
    )

    class Meta:
        verbose_name = _("list view filter")
        verbose_name_plural = _("list view filters")
        ordering = ["the_order"]

    def __str__(self):
        return self.name

    def filter_bookings(self, bookings):
        """
        Filters the bookings into bookings that satisfy the filters and bookings that do
        not. This does not use the database, so prefetch the materials and their
        categories.

        :param Iterable[Booking] bookings: bookings
        :return Tuple[List[Booking], List[Booking]]: included and excluded bookings
        """
        in_set, out_set = [], []
        for booking in bookings:
            (in_set if self._matches(booking) else out_set).append(booking)
        return in_set, out_set

    @cached_property
    def _included_category_ids(self):
        return {c.pk for c in get_all_subcategories(self.included_categories)}

    @cached_property
    def _excluded_category_ids(self):
        return {c.pk for c in get_all_subcategories(self.excluded_categories)}

    def _matches(self, booking):
        """
        :param Booking booking: booking
        :return bool: whether the booking belongs to the in-set
        """
        material = booking.material
        if material is None:
            # Custom materials do not belong to any filter
            return False
        if self.gm is not None and material.gm != self.gm:
            return False
        category_ids = {category.pk for category in material.categories.all()}
        if self._included_category_ids and not (
            category_ids & self._included_category_ids
        ):
            return False
        return not category_ids & self._excluded_category_ids


class ListView:
    def __init__(self, filters=None):
        """
        Loads ListViewFilters supplied or the default filters
        :param ListViewFilter[] filters: list view filters to use for generating the
         ListView
        """
        if filters is None:
            # Copy the queryset, as a queryset remembers its results
            filters = ListView.DEFAULT_FILTERS.all()
        self.filters = filters

    def _sorted_bookings(self, bookings):
        """
        Sorts bookings first on category and then on material name.
        :param Iterable[Booking] bookings: bookings
        :return list: sorted list of Booking
        """
        return sorted(
            bookings,
            key=lambda b: (b.display_category.lower(), str(b).lower()),
        )

    def get_lists(self, bookings):
        """
        Runs the ListViewFilters on the supplied bookings.
        The resulting bookings are sorted on category and material name.
        :param Iterable[Booking] bookings: bookings
        :return List[Tuple[ListViewFilter, List[Booking]]]: list of tuples with list
         view filters and the allocated bookings
        """
        lists = []
        # The filters keep the order of the bookings
        out_set = self._sorted_bookings(bookings)
        for _filter in self.filters:
            in_set, out_set = _filter.filter_bookings(out_set)
            if in_set:
                lists.append((_filter, in_set))

        if out_set:
            # Append leftover bookings
            lists.append((ListViewFilter(name=_("Common materials")), out_set))

        return lists


ListView.DEFAULT_FILTERS = ListViewFilter.objects.prefetch_related(
    "included_categories", "excluded_categories"
).filter(enabled=True)
