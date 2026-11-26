from .models import NavigationLink, Setting


def site(request):
    menus = {"header": [], "footer": []}
    for item in NavigationLink.objects.filter(active=True):
        menus[item.placement].append(item)
    return {
        "site_settings": dict(Setting.objects.values_list("key", "value")),
        "menus": menus,
    }
