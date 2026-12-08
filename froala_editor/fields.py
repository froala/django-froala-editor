from django.conf import settings
from django.db.models import Field
from django.forms import Textarea

from froala_editor.widgets import FroalaEditor

from . import PLUGINS, THIRD_PARTY
from .sanitize import clean_html


class FroalaField(Field):
    description = "Froala Editable Field"

    def __init__(self, *args, **kwargs):
        self.options = kwargs.pop('options', {})
        self.theme = kwargs.pop('theme', getattr(settings, 'FROALA_EDITOR_THEME', None))
        self.plugins = kwargs.pop('plugins', getattr(settings, 'FROALA_EDITOR_PLUGINS', PLUGINS))
        self.third_party = kwargs.pop('third_party', getattr(settings, 'FROALA_EDITOR_THIRD_PARTY', THIRD_PARTY))
        self.image_upload = kwargs.pop('image_upload', True)
        self.file_upload = kwargs.pop('file_upload', True)
        self.use_froala = kwargs.pop('use_froala', getattr(settings, 'USE_FROALA_EDITOR', True))
        super().__init__(*args, **kwargs)

    def get_internal_type(self):
        return "TextField"

    def to_python(self, value):
        return clean_html(super().to_python(value))

    def pre_save(self, model_instance, add):
        value = clean_html(super().pre_save(model_instance, add))
        setattr(model_instance, self.attname, value)
        return value

    def formfield(self, **kwargs):
        if self.use_froala:
            widget = FroalaEditor(options=self.options, theme=self.theme, plugins=self.plugins,
                                  image_upload=self.image_upload,
                                  file_upload=self.file_upload, third_party=self.third_party)
        else:
            widget = Textarea()
        defaults = {'widget': widget}
        defaults.update(kwargs)
        return super().formfield(**defaults)
