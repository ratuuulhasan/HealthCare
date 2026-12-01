from django import forms
from django.conf import settings
from django.contrib import messages
from django.core import signing
from django.core.mail import send_mail, mail_admins
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from .models import Article, Contact, Subscriber
from directory.models import Doctor


class ContactForm(forms.ModelForm):
    company_url = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Contact
        fields = ["name", "email", "phone", "subject", "message"]
        labels = {
            "name": "আপনার নাম",
            "email": "ইমেইল",
            "phone": "ফোন নম্বর",
            "subject": "বিষয়",
            "message": "বার্তা",
        }

    def clean_company_url(self):
        if self.cleaned_data.get("company_url"):
            raise forms.ValidationError("Submission rejected.")


def contact(request):
    form = ContactForm(request.POST or None)
    if form.is_valid():
        obj = form.save()
        mail_admins(
            "New website contact",
            f"Review contact message #{obj.pk} in administration.",
            fail_silently=True,
        )
        messages.success(request, "আপনার বার্তা গ্রহণ করা হয়েছে।")
        return redirect("contact")
    return render(
        request, "publishing/contact.html", {"form": form}
    )


class NewsletterForm(forms.Form):
    email = forms.EmailField()


def newsletter(request):
    form = NewsletterForm(request.POST or None)
    if form.is_valid():
        sub, _ = Subscriber.objects.get_or_create(
            email=form.cleaned_data["email"].lower()
        )
        links = []
        for action in ("subscribe", "unsubscribe"):
            token = signing.dumps([sub.pk, action], salt="newsletter")
            links.append(
                action.title()
                + " "
                + settings.PUBLIC_ORIGIN
                + reverse("newsletter-action", args=[token])
            )
        send_mail(
            "Best Doctor newsletter preferences", "\n".join(links), None, [sub.email]
        )
        messages.success(request, "Check your email to manage your subscription.")
        return redirect("home")
    return render(request, "form.html", {"form": form, "heading": "Newsletter"})


def subscription_action(request, token):
    try:
        pk, action = signing.loads(token, salt="newsletter", max_age=60 * 60 * 24 * 30)
    except signing.BadSignature:
        return render(
            request, "message.html", {"heading": "This link has expired"}, status=400
        )
    sub = get_object_or_404(Subscriber, pk=pk)
    if request.method == "POST":
        sub.active = action == "subscribe"
        sub.save(update_fields=["active"])
        messages.success(request, "Newsletter preference saved.")
        return redirect("home")
    return render(request, "form.html", {"heading": action.title() + " · " + sub.email})


def content(request, kind, slug=None):
    qs = Article.objects.filter(published=True, kind=kind)
    if slug:
        alternatives = {
            "general-pediatrics": "pediatric-directory-guide",
            "insurances-accepted": "insurance-directory-guide",
        }
        if (
            kind == "pages"
            and slug in alternatives
            and not qs.filter(slug=slug).exists()
        ):
            slug = alternatives[slug]
        obj = get_object_or_404(qs, slug=slug)
        return render(
            request,
            "publishing/content.html",
            {
                "item": obj,
                "kind": kind,
                "doctors": (
                    Doctor.public().filter(specialty_id=obj.specialty_id)[:6]
                    if obj.specialty_id
                    else []
                ),
                "related": qs.filter(category=obj.category).exclude(pk=obj.pk)[:3],
            },
        )
    if request.GET.get("q"):
        q = request.GET["q"]
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(name_bn__icontains=q)
            | Q(tags__icontains=q)
            | Q(body__icontains=q)
        )
    return render(
        request,
        "publishing/content.html",
        {"kind": kind, "page": Paginator(qs, 12).get_page(request.GET.get("page"))},
    )
