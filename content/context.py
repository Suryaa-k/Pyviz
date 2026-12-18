from .models import Module


def site(request):
    """Sidebar navigation data available in every template."""
    return {
        "nav_modules": list(Module.objects.prefetch_related("topics").all()),
        "SITE_NAME": "PyTrace",
    }
