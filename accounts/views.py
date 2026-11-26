from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from .models import User


class Signup(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email already has an account.")
        return email

    def save_pending(self):
        user = self.save(commit=False)
        user.is_active = False
        user.awaiting_activation = True
        user.save()
        return user


def send_activation(user):
    url = reverse("activate", args=[user.pk, default_token_generator.make_token(user)])
    send_mail(
        "Activate your Best Doctor account",
        settings.PUBLIC_ORIGIN + url,
        None,
        [user.email],
        fail_silently=True,
    )


class ActivationRequestForm(forms.Form):
    email = forms.EmailField()


def resend_activation(request):
    form = ActivationRequestForm(request.POST or None)
    if form.is_valid():
        user = User.objects.filter(
            email__iexact=form.cleaned_data["email"],
            is_active=False,
            awaiting_activation=True,
        ).first()
        if user:
            send_activation(user)
        messages.info(
            request,
            "If activation is pending, check your inbox for an activation link.",
        )
        return redirect("login")
    return render(
        request, "form.html", {"form": form, "heading": "Resend activation email"}
    )


def signup(request):
    form = Signup(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save_pending()
        send_activation(user)
        messages.success(request, "Check your email to activate your account.")
        return redirect("login")
    return render(request, "form.html", {"heading": "Create an account", "form": form})


def activate(request, pk, token):
    user = get_object_or_404(User, pk=pk, is_active=False, awaiting_activation=True)
    if default_token_generator.check_token(user, token):
        user.is_active = True
        user.awaiting_activation = False
        user.save(update_fields=["is_active", "awaiting_activation"])
        messages.success(request, "Your account is active.")
    else:
        messages.error(request, "The activation link is invalid or expired.")
    return redirect("login")


class AccountForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone"]


@login_required
def profile(request):
    form = AccountForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect("dashboard")
    return render(request, "form.html", {"form": form, "heading": "My account"})
