from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .bkash import GatewayError, begin, complete
from .models import BkashCheckout, PlanRequest


@login_required
@require_POST
def pay(request, pk):
    get_object_or_404(PlanRequest, pk=pk, doctor__owner=request.user)
    try:
        checkout = begin(pk, request.user)
    except GatewayError as error:
        messages.error(request, str(error))
        return redirect("subscription")
    return redirect(checkout.checkout_url)


@login_required
def payment_return(request, token):
    checkout = get_object_or_404(BkashCheckout.objects.select_related("request__plan"), token=token, request__doctor__owner=request.user)
    # A redirect's status/paymentID is untrusted. Only a CSRF-protected POST
    # starts server verification; GET remains safe and refreshable.
    if request.method == "POST":
        try:
            complete(token, request.user)
        except GatewayError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Payment verified. Your subscription has been updated.")
        checkout.refresh_from_db()
    return render(request, "billing-payment.html", {"checkout": checkout})
