import uuid
from urllib.parse import urlencode

from crispy_forms.utils import render_crispy_form
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.template.context_processors import csrf
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST
from rules.contrib.views import permission_required, objectgetter

from booking.forms import BookingForm
from booking.models import Booking


@require_POST
@permission_required("booking.change_booking", fn=objectgetter(Booking, "booking_id"))
def delete_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    booking.delete()
    return JsonResponse(
        {
            "success": True,
        }
    )


@login_required
def edit_booking(request, booking_id=None):
    """
    View for adding or changing a booking. A GET request returns the form.
    The parameters include_game and include_group add these columns to the booking that
    is returned after saving.

    :param booking_id:
    :param request:
    :return:
    """
    if booking_id:
        booking = get_object_or_404(Booking, pk=booking_id)
        # The form changes the booking, so first check the original booking
        if not request.user.has_perm("booking.change_booking", booking):
            raise PermissionDenied("User may not edit booking")
    else:
        booking = Booking(requester=request.user)

    if booking_id and request.method == "GET":
        auto_id = f"id_booking_%s_{booking_id}"
    else:
        # The page can have several of these forms
        auto_id = "id_%s_" + uuid.uuid4().hex
    form = BookingForm(request.POST or None, instance=booking, auto_id=auto_id)
    columns = {
        name: True
        for name in ["include_game", "include_group"]
        if request.GET.get(name)
    }
    if columns:
        form.helper.form_action += "?" + urlencode(columns)
    if request.POST and form.is_valid():
        # check the permissions
        if not request.user.has_perm("booking.change_booking", booking):
            raise PermissionDenied("User may not edit booking")

        booking = form.save()

        form_html = render_crispy_form(
            BookingForm(instance=booking),
            context=csrf(request),
        )
        booking_html = render_to_string(
            "booking/partials/booking-item.html",
            {
                "booking": booking,
                **columns,
            },
            request=request,
        )

        return JsonResponse(
            {
                "success": True,
                "form_html": form_html,
                "booking_html": booking_html,
            }
        )

    form_html = render_crispy_form(form, context=csrf(request))
    return JsonResponse({"success": False, "form_html": form_html})
