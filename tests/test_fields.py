import warnings
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.forms import Textarea
from django.test import TestCase, override_settings

import froala_editor
from froala_editor.fields import FroalaField
from froala_editor.widgets import FroalaEditor

from .models import Page


class FieldTests(TestCase):
    def test_formfield_uses_widget(self):
        self.assertIsInstance(FroalaField().formfield().widget, FroalaEditor)

    def test_third_party_kwarg_is_used(self):
        widget = FroalaField(third_party=('spell_checker',)).formfield().widget
        self.assertEqual(widget.third_party, ('spell_checker',))

    def test_plugins_kwarg_does_not_leak_into_third_party(self):
        widget = FroalaField(plugins=('image',)).formfield().widget
        self.assertEqual(widget.plugins, ('image',))
        self.assertNotEqual(widget.third_party, ('image',))

    def test_use_froala_kwarg(self):
        self.assertIsInstance(FroalaField(use_froala=False).formfield().widget, Textarea)
        self.assertNotIsInstance(FroalaField(use_froala=False).formfield().widget, FroalaEditor)

    @override_settings(USE_FROALA_EDITOR=False)
    def test_use_froala_setting(self):
        self.assertNotIsInstance(FroalaField().formfield().widget, FroalaEditor)

    def test_upload_kwargs_reach_widget(self):
        widget = FroalaField(image_upload=False).formfield().widget
        self.assertFalse(widget.image_upload)

    def test_deconstruct_round_trip(self):
        name, path, args, kwargs = FroalaField(options={'a': 1}).deconstruct()
        self.assertEqual(path, 'froala_editor.fields.FroalaField')

    def test_sources_compile_without_warnings(self):
        for source in Path(froala_editor.__file__).parent.glob('*.py'):
            with self.subTest(source=source.name), warnings.catch_warnings():
                warnings.simplefilter('error')
                compile(source.read_text(), str(source), 'exec')

    def test_no_south_or_urlresolvers(self):
        for source in Path(froala_editor.__file__).parent.glob('*.py'):
            text = source.read_text()
            self.assertNotIn('south', text, source.name)
            self.assertNotIn('urlresolvers', text, source.name)


class SanitizeTests(TestCase):
    dirty = '<p onclick="steal()">hi <a href="javascript:alert(1)">x</a></p><script>alert(1)</script><img src="a.png" onerror="alert(1)" class="fr-fic fr-dib" style="width: 300px;">'

    def test_off_by_default_stores_raw_html(self):
        page = Page.objects.create(content=self.dirty)
        page.refresh_from_db()
        self.assertEqual(page.content, self.dirty)

    @override_settings(FROALA_SANITIZE_HTML=True)
    def test_on_strips_scripts_and_handlers(self):
        page = Page.objects.create(content=self.dirty)
        page.refresh_from_db()
        self.assertNotIn('<script', page.content)
        self.assertNotIn('onclick', page.content)
        self.assertNotIn('onerror', page.content)
        self.assertNotIn('javascript:', page.content)
        self.assertIn('<p>hi', page.content)

    @override_settings(FROALA_SANITIZE_HTML=True)
    def test_on_keeps_froala_markup(self):
        html = ('<p style="text-align: center;"><strong>b</strong> <span style="color: rgb(1, 2, 3);">c</span></p>'
                '<table style="width: 100%;"><tbody><tr><td style="width: 50%;">x</td></tr></tbody></table>'
                '<img src="https://e.com/a.png" class="fr-fic fr-dib" style="width: 300px;" alt="a">'
                '<a href="https://e.com" target="_blank" rel="noopener noreferrer">l</a>')
        page = Page.objects.create(content=html)
        page.refresh_from_db()
        for kept in ('text-align: center;', 'class="fr-fic fr-dib"', 'width: 300px;', '<table', 'target="_blank"',
                     'color: rgb(1, 2, 3);', '<strong>b</strong>'):
            self.assertIn(kept, page.content)

    @override_settings(FROALA_SANITIZE_HTML=True)
    def test_form_clean_sanitizes_too(self):
        field = FroalaField()
        self.assertNotIn('<script', field.clean('<p>a</p><script>x</script>', None))

    @override_settings(FROALA_SANITIZE_HTML=True)
    def test_missing_nh3_is_improperly_configured(self):
        from unittest import mock
        import froala_editor.sanitize as sanitize
        with mock.patch.object(sanitize, 'nh3', None):
            with self.assertRaises(ImproperlyConfigured):
                Page.objects.create(content='<p>x</p>')

    def test_system_check_flags_missing_nh3(self):
        from unittest import mock
        import froala_editor.sanitize as sanitize
        from froala_editor.checks import check_sanitizer
        with override_settings(FROALA_SANITIZE_HTML=True), mock.patch.object(sanitize, 'nh3', None):
            self.assertEqual([e.id for e in check_sanitizer(None)], ['froala_editor.E001'])
        with override_settings(FROALA_SANITIZE_HTML=False), mock.patch.object(sanitize, 'nh3', None):
            self.assertEqual(check_sanitizer(None), [])
