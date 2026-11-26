from django.contrib import admin
from .models import Appointment, Favorite, Review, Notification

admin.site.register([Appointment, Favorite, Review, Notification])
