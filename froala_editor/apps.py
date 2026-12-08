from django.apps import AppConfig


class FroalaEditorConfig(AppConfig):
    name = 'froala_editor'
    verbose_name = 'Froala Editor'

    def ready(self):
        from django.core import checks

        from .checks import check_sanitizer

        checks.register(check_sanitizer)
