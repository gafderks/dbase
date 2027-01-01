from django import template
from django.utils.translation import gettext

register = template.Library()


@register.filter(name="join_with_and")
def join_with_and(duration):
    """
    Joins the parts of a duration with "and" instead of a comma.

    :param str duration: output of timeuntil or naturaltime, e.g. "2 weeks, 3 days"
    :return: str e.g. "2 weeks and 3 days"
    """
    # Django joins the parts with this same translatable separator
    return gettext(" and ").join(duration.rsplit(gettext(", "), 1))
