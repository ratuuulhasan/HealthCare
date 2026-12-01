"""bKash Checkout URL adapter. Disabled until merchant configuration is provided."""
import json
from decimal import Decimal, InvalidOperation
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import URLError
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import BkashCheckout, PlanRequest
from .reconciliation import reconcile


class GatewayError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def configured():
    return all(getattr(settings, key, "") for key in (
        "BKASH_APP_KEY", "BKASH_APP_SECRET", "BKASH_USERNAME", "BKASH_PASSWORD", "BKASH_CALLBACK_ORIGIN"
    )) and settings.BKASH_ENABLED


def post(path, body, headers):
    host = "tokenized.pay.bka.sh" if settings.BKASH_LIVE else "tokenized.sandbox.bka.sh"
    req = Request(f"https://{host}/v1.2.0-beta/tokenized/checkout/{path}",
                  data=json.dumps(body).encode(),
                  headers={"Content-Type": "application/json", "Accept": "application/json", **headers}, method="POST")
    try:
        with build_opener(NoRedirect).open(req, timeout=15) as response:
            result = json.loads(response.read(65536))
        if not isinstance(result, dict):
            raise GatewayError("Invalid payment response.")
        return result
    except (URLError, TimeoutError, ValueError, OSError) as exc:
        raise GatewayError("Payment service could not be reached. Check payment status before trying again.") from exc


def headers():
    if not configured():
        raise GatewayError("bKash checkout is not configured yet.")
    result = post("token/grant", {"app_key": settings.BKASH_APP_KEY, "app_secret": settings.BKASH_APP_SECRET},
                  {"username": settings.BKASH_USERNAME, "password": settings.BKASH_PASSWORD})
    if not result.get("id_token"):
        raise GatewayError("Payment authentication is temporarily unavailable.")
    return {"Authorization": result["id_token"], "X-APP-Key": settings.BKASH_APP_KEY}


def safe_checkout_url(url):
    try:
        parsed = urlsplit(url)
        return (parsed.scheme == "https" and parsed.hostname and
                parsed.hostname.endswith(".bka.sh") and not parsed.username and not parsed.password
                and parsed.port in (None, 443))
    except (ValueError, TypeError):
        return False


@transaction.atomic
def begin(request_id, owner):
    if not configured():
        raise GatewayError("bKash checkout is not configured yet.")
    plan_request = PlanRequest.objects.select_for_update().select_related("plan", "doctor").get(pk=request_id, doctor__owner=owner)
    if plan_request.status != "pending" or plan_request.plan.code == "basic":
        raise GatewayError("This request cannot be paid online.")
    price = plan_request.plan.monthly_bdt
    if not price or price <= 0:
        raise GatewayError("The plan price must be configured first.")
    checkout, _ = BkashCheckout.objects.get_or_create(request=plan_request, defaults={"amount": price * plan_request.months})
    if checkout.payment_id:
        return checkout
    origin = settings.BKASH_CALLBACK_ORIGIN.rstrip("/")
    if urlsplit(origin).scheme != "https":
        raise GatewayError("A public HTTPS callback address is required.")
    result = post("create", {
        "mode": "0011", "payerReference": str(owner.pk),
        "callbackURL": f"{origin}/billing/bkash/{checkout.token}/return/",
        "amount": str(checkout.amount), "currency": "BDT", "intent": "sale",
        "merchantInvoiceNumber": f"BD-{checkout.token.hex}",
    }, headers())
    if result.get("statusCode") != "0000" or not result.get("paymentID") or not safe_checkout_url(result.get("bkashURL", "")):
        raise GatewayError("Payment could not be started. Please contact support.")
    checkout.payment_id = result["paymentID"]
    checkout.checkout_url = result["bkashURL"]
    checkout.save(update_fields=["payment_id", "checkout_url"])
    return checkout


@transaction.atomic
def complete(token, owner):
    # Same request-first lock order as manual reconciliation.
    initial = BkashCheckout.objects.get(token=token, request__doctor__owner=owner)
    req = PlanRequest.objects.select_for_update().get(pk=initial.request_id)
    checkout = BkashCheckout.objects.select_for_update().get(pk=initial.pk)
    if checkout.status == "settled":
        return checkout
    if req.status != "pending" or not checkout.payment_id:
        raise GatewayError("This payment needs review by support.")
    auth = headers()
    result = post("payment/status", {"paymentID": checkout.payment_id}, auth)
    if result.get("transactionStatus") == "Initiated":
        try:
            result = post("execute", {"paymentID": checkout.payment_id}, auth)
        except GatewayError:
            result = post("payment/status", {"paymentID": checkout.payment_id}, auth)
    try:
        valid = (result.get("statusCode") == "0000" and result.get("transactionStatus") == "Completed"
                 and result.get("paymentID") == checkout.payment_id and result.get("currency") == "BDT"
                 and Decimal(str(result.get("amount"))) == checkout.amount
                 and result.get("merchantInvoiceNumber") == f"BD-{checkout.token.hex}"
                 and bool(result.get("trxID")))
    except InvalidOperation:
        valid = False
    if not valid:
        raise GatewayError("Payment is not confirmed. Use Check payment status or contact support; do not pay again.")
    try:
        reconcile(req.pk, None, {"decision": "process", "verified": True,
                               "reference": result["trxID"], "amount": checkout.amount})
    except ValidationError as exc:
        raise GatewayError("Payment received but plan activation needs support review.") from exc
    checkout.status = "settled"
    checkout.save(update_fields=["status"])
    return checkout
