from django.conf import settings
from django.core.checks import Error

from . import sanitize


def check_sanitizer(app_configs, **kwargs):
    if getattr(settings, 'FROALA_SANITIZE_HTML', False) and sanitize.nh3 is None:
        return [Error(
            'FROALA_SANITIZE_HTML is on but nh3 is not installed.',
            hint='pip install "django-froala-editor[sanitize]"',
            id='froala_editor.E001',
        )]
    return []
