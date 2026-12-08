import json

from django.conf import settings
from django.forms import Media, widgets
from django.urls import NoReverseMatch, reverse
from django.utils.safestring import mark_safe

from . import PLUGINS, PLUGINS_WITH_CSS, THIRD_PARTY, THIRD_PARTY_WITH_CSS

# Keeps JSON safe inside an inline <script>: no value can close the tag or open a comment.
_SCRIPT_ESCAPES = {ord('<'): '\\u003C', ord('>'): '\\u003E', ord('&'): '\\u0026'}

CSRF_PLACEHOLDER = '"csrftokenplaceholder"'


def to_script_json(value):
    return json.dumps(value).translate(_SCRIPT_ESCAPES)


class FroalaEditor(widgets.Textarea):
    def __init__(self, *args, **kwargs):
        self.options = kwargs.pop('options', {})
        self.plugins = kwargs.pop('plugins', getattr(settings, 'FROALA_EDITOR_PLUGINS', PLUGINS))
        self.third_party = kwargs.pop('third_party', getattr(settings, 'FROALA_EDITOR_THIRD_PARTY', THIRD_PARTY))
        self.theme = kwargs.pop('theme', getattr(settings, 'FROALA_EDITOR_THEME', None))
        self.image_upload = kwargs.pop('image_upload', True)
        self.file_upload = kwargs.pop('file_upload', True)
        self.language = (self.options.get('language')
                         or getattr(settings, 'FROALA_EDITOR_OPTIONS', {}).get('language', ''))
        super().__init__(*args, **kwargs)

    def get_options(self):
        default_options = {}

        for kind, enabled in (('image', self.image_upload), ('file', self.file_upload)):
            try:
                if not enabled:
                    raise NoReverseMatch
                default_options[kind + 'UploadURL'] = reverse('froala_editor_%s_upload' % kind)
                default_options[kind + 'UploadParams'] = {'csrfmiddlewaretoken': 'csrftokenplaceholder'}
            except NoReverseMatch:
                default_options[kind + 'Upload'] = False

        options = dict(default_options)
        options.update(getattr(settings, 'FROALA_EDITOR_OPTIONS', {}))
        options.update(self.options)

        if hasattr(settings, 'SCAYT_CUSTOMER_ID'):
            options['scaytCustomerId'] = settings.SCAYT_CUSTOMER_ID

        if self.theme:
            options['theme'] = self.theme

        cookie_name = to_script_json(getattr(settings, 'CSRF_COOKIE_NAME', 'csrftoken'))
        if getattr(settings, 'FROALA_JS_COOKIE', False):
            csrf_js = 'Cookies.get(%s)' % cookie_name
        else:
            csrf_js = 'getCookie(%s)' % cookie_name
        return to_script_json(options).replace(CSRF_PLACEHOLDER, csrf_js)

    def render(self, name, value, attrs=None, renderer=None):
        html = super().render(name, value, attrs, renderer)
        el_id = self.build_attrs(self.attrs, attrs).get('id')
        html += self.trigger_froala(el_id, self.get_options())
        # The textarea is escaped by Django and every value in the script by to_script_json.
        return mark_safe(html)  # nosec

    def trigger_froala(self, el_id, options):
        return """
        <script>
            new FroalaEditor(%s, %s)
        </script>""" % (to_script_json('#%s' % el_id), options)

    def _media(self):
        css = {
            'all': ('froala_editor/css/froala_editor.min.css', 'froala_editor/css/froala_style.min.css',
                    'froala_editor/css/froala-django.css')
        }
        js = ('froala_editor/js/froala_editor.min.js', 'froala_editor/js/froala-django.js',)

        if self.theme:
            css['all'] += ('froala_editor/css/themes/' + self.theme + '.min.css',)

        if self.language:
            js += ('froala_editor/js/languages/' + self.language + '.js',)

        for plugin in self.plugins:
            js += ('froala_editor/js/plugins/' + plugin + '.min.js',)
            if plugin in PLUGINS_WITH_CSS:
                css['all'] += ('froala_editor/css/plugins/' + plugin + '.min.css',)
        for plugin in self.third_party:
            js += ('froala_editor/js/third_party/' + plugin + '.min.js',)
            if plugin in THIRD_PARTY_WITH_CSS:
                css['all'] += ('froala_editor/css/third_party/' + plugin + '.min.css',)

        return Media(css=css, js=js)

    media = property(_media)
