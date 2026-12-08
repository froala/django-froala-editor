import json
import re

from django.forms import Form
from django.test import SimpleTestCase, override_settings

from froala_editor import THIRD_PARTY_WITH_CSS
from froala_editor.widgets import FroalaEditor


def options_from(html):
    match = re.search(r'new FroalaEditor\((.*?),\s*(\{.*\})\)', html, re.S)
    assert match, html
    return match.group(1), match.group(2)


class WidgetTests(SimpleTestCase):
    def render(self, widget=None, attrs=None):
        widget = widget or FroalaEditor()
        return widget.render('content', '<p>hi</p>', attrs or {'id': 'id_content'})

    def test_renders_textarea_and_init_script(self):
        html = self.render()
        self.assertIn('<textarea', html)
        self.assertIn('&lt;p&gt;hi&lt;/p&gt;', html)
        selector, _ = options_from(html)
        self.assertEqual(json.loads(selector), '#id_content')

    def test_upload_urls_and_csrf_param(self):
        _, opts = options_from(self.render())
        self.assertIn('"imageUploadURL": "/froala_editor/image_upload/"', opts)
        self.assertIn('"fileUploadURL": "/froala_editor/file_upload/"', opts)
        self.assertIn('getCookie("csrftoken")', opts)

    @override_settings(CSRF_COOKIE_NAME='mycsrf')
    def test_csrf_cookie_name_follows_setting(self):
        _, opts = options_from(self.render())
        self.assertIn('getCookie("mycsrf")', opts)

    @override_settings(FROALA_JS_COOKIE=True)
    def test_js_cookie_variant(self):
        _, opts = options_from(self.render())
        self.assertIn('Cookies.get("csrftoken")', opts)

    def test_upload_kwargs_disable_uploads(self):
        _, opts = options_from(self.render(FroalaEditor(image_upload=False, file_upload=False)))
        self.assertNotIn('imageUploadURL', opts)
        self.assertNotIn('fileUploadURL', opts)
        self.assertIn('"imageUpload": false', opts)
        self.assertIn('"fileUpload": false', opts)

    @override_settings(FROALA_EDITOR_OPTIONS={'key': 'abc', 'heightMin': 100})
    def test_option_merge_order(self):
        _, opts = options_from(self.render(FroalaEditor(options={'heightMin': 300})))
        self.assertIn('"key": "abc"', opts)
        self.assertIn('"heightMin": 300', opts)

    def test_element_id_cannot_break_out_of_script(self):
        html = self.render(attrs={'id': "x');</script><script>alert(1)//"})
        self.assertNotIn('</script><script>alert(1)', html)
        self.assertEqual(html.count('</script>'), 1)

    @override_settings(FROALA_EDITOR_OPTIONS={'placeholderText': '</script><script>alert(1)</script>'})
    def test_option_values_cannot_break_out_of_script(self):
        html = self.render()
        self.assertEqual(html.count('</script>'), 1)

    def test_per_widget_language_loads_its_file(self):
        media = str(FroalaEditor(options={'language': 'de'}).media)
        self.assertIn('froala_editor/js/languages/de.js', media)

    @override_settings(FROALA_EDITOR_OPTIONS={'language': 'fr'})
    def test_settings_language_loads_its_file(self):
        self.assertIn('froala_editor/js/languages/fr.js', str(FroalaEditor().media))

    def test_media_core_first_then_plugins(self):
        media = FroalaEditor(plugins=('image',), third_party=('spell_checker',)).media
        js = str(media)
        core = js.index('froala_editor/js/froala_editor.min.js')
        self.assertLess(core, js.index('froala_editor/js/plugins/image.min.js'))
        self.assertLess(core, js.index('froala_editor/js/third_party/spell_checker.min.js'))
        self.assertIn('froala_editor/css/third_party/spell_checker.min.css', str(media))

    def test_third_party_with_css_is_a_tuple(self):
        self.assertIsInstance(THIRD_PARTY_WITH_CSS, tuple)
        self.assertNotIn('spell', THIRD_PARTY_WITH_CSS)

    def test_renders_inside_a_form_with_custom_renderer(self):
        from django.forms.renderers import DjangoTemplates

        class Renderer(DjangoTemplates):
            used = False

            def render(self, template_name, context, request=None):
                Renderer.used = True
                return super().render(template_name, context, request)

        class F(Form):
            from django import forms
            content = forms.CharField(widget=FroalaEditor())

        html = F(renderer=Renderer())['content'].as_widget()
        self.assertTrue(Renderer.used)
        self.assertIn('new FroalaEditor(', html)
