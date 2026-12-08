import json
import os

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64
JPEG = b'\xff\xd8\xff\xe0' + b'\x00' * 64
GIF = b'GIF89a' + b'\x00' * 64
WEBP = b'RIFF\x00\x00\x00\x00WEBPVP8 ' + b'\x00' * 64
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"></svg>'
HTML = b'<html><script>alert(document.cookie)</script></html>'
PDF = b'%PDF-1.4\n' + b'\x00' * 64


def upload(name, data, content_type='application/octet-stream'):
    return SimpleUploadedFile(name, data, content_type=content_type)


def allow_staff(request):
    return request.user.is_authenticated and request.user.is_staff


class UploadTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user('editor', password='pw')

    def login(self):
        self.client.force_login(self.user)

    def post(self, url_name, f):
        return self.client.post(reverse(url_name), {'file': f})


class ImageUploadTests(UploadTestBase):
    url = 'froala_editor_image_upload'

    def test_anonymous_is_refused(self):
        response = self.post(self.url, upload('a.png', PNG, 'image/png'))
        self.assertEqual(response.status_code, 403)
        self.assertIn('error', response.json())

    def test_logged_in_png_is_accepted_with_absolute_link(self):
        self.login()
        response = self.post(self.url, upload('a.png', PNG, 'image/png'))
        self.assertEqual(response.status_code, 200)
        link = response.json()['link']
        self.assertTrue(link.startswith('http://testserver/media/uploads/froala_editor/images/'))
        self.assertTrue(link.endswith('a.png'))

    def test_every_allowed_image_format_is_accepted(self):
        self.login()
        for name, data in (('a.jpg', JPEG), ('a.jpeg', JPEG), ('a.gif', GIF), ('a.webp', WEBP)):
            with self.subTest(name=name):
                self.assertEqual(self.post(self.url, upload(name, data, 'image/png')).status_code, 200)

    def test_get_is_not_allowed(self):
        self.login()
        self.assertEqual(self.client.get(reverse(self.url)).status_code, 405)

    def test_post_without_file_is_a_400(self):
        self.login()
        response = self.client.post(reverse(self.url), {})
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())

    def test_svg_sent_as_png_is_refused(self):
        self.login()
        response = self.post(self.url, upload('x.svg', SVG, 'image/png'))
        self.assertEqual(response.status_code, 400)

    def test_svg_content_renamed_to_png_is_refused(self):
        self.login()
        response = self.post(self.url, upload('x.png', SVG, 'image/png'))
        self.assertEqual(response.status_code, 400)

    def test_rejected_type_returns_json_error_not_500(self):
        self.login()
        response = self.post(self.url, upload('a.txt', b'hello', 'text/plain'))
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.json()['error'])

    @override_settings(FROALA_MAX_UPLOAD_SIZE=1024)
    def test_oversized_is_refused(self):
        self.login()
        response = self.post(self.url, upload('big.png', PNG + b'\x00' * 2048, 'image/png'))
        self.assertEqual(response.status_code, 400)

    def test_path_traversal_name_stays_in_upload_dir(self):
        self.login()
        response = self.post(self.url, upload('../../../../tmp/pwn.png', PNG, 'image/png'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('/media/uploads/froala_editor/images/', response.json()['link'])
        self.assertNotIn('..', response.json()['link'])

    def test_same_name_twice_gets_two_links(self):
        self.login()
        first = self.post(self.url, upload('a.png', PNG, 'image/png')).json()['link']
        second = self.post(self.url, upload('a.png', PNG, 'image/png')).json()['link']
        self.assertNotEqual(first, second)

    @override_settings(FROALA_UPLOAD_PERMISSION='public')
    def test_public_setting_allows_anonymous(self):
        self.assertEqual(self.post(self.url, upload('a.png', PNG, 'image/png')).status_code, 200)

    @override_settings(FROALA_UPLOAD_PERMISSION=allow_staff)
    def test_callable_permission(self):
        self.login()
        self.assertEqual(self.post(self.url, upload('a.png', PNG, 'image/png')).status_code, 403)

    @override_settings(FROALA_UPLOAD_PERMISSION='tests.test_views.allow_staff')
    def test_dotted_path_permission(self):
        self.user.is_staff = True
        self.user.save()
        self.login()
        self.assertEqual(self.post(self.url, upload('a.png', PNG, 'image/png')).status_code, 200)

    def test_csrf_is_enforced(self):
        self.client.handler.enforce_csrf_checks = True
        self.login()
        self.assertEqual(self.post(self.url, upload('a.png', PNG, 'image/png')).status_code, 403)


class FileUploadTests(UploadTestBase):
    url = 'froala_editor_file_upload'

    def test_anonymous_is_refused(self):
        self.assertEqual(self.post(self.url, upload('a.pdf', PDF)).status_code, 403)

    def test_logged_in_pdf_is_accepted_with_absolute_link(self):
        self.login()
        response = self.post(self.url, upload('a.pdf', PDF, 'application/pdf'))
        self.assertEqual(response.status_code, 200)
        link = response.json()['link']
        self.assertTrue(link.startswith('http://testserver/media/uploads/froala_editor/files/'))

    def test_get_is_not_allowed(self):
        self.login()
        self.assertEqual(self.client.get(reverse(self.url)).status_code, 405)

    def test_post_without_file_is_a_400(self):
        self.login()
        self.assertEqual(self.client.post(reverse(self.url), {}).status_code, 400)

    def test_active_content_is_refused(self):
        self.login()
        for name in ('evil.html', 'evil.htm', 'x.svg', 'shell.py', 'a.js', 'a.xhtml', 'a.php', 'a.exe', 'noext'):
            with self.subTest(name=name):
                response = self.post(self.url, upload(name, HTML, 'application/pdf'))
                self.assertEqual(response.status_code, 400)

    @override_settings(FROALA_FILE_EXTENSIONS=['pdf', 'html'])
    def test_active_content_is_refused_even_when_allowed_by_setting(self):
        self.login()
        self.assertEqual(self.post(self.url, upload('evil.html', HTML)).status_code, 400)
        self.assertEqual(self.post(self.url, upload('a.pdf', PDF)).status_code, 200)

    @override_settings(FROALA_MAX_UPLOAD_SIZE=1024)
    def test_oversized_is_refused(self):
        self.login()
        self.assertEqual(self.post(self.url, upload('big.pdf', PDF + b'\x00' * 2048)).status_code, 400)

    def test_saved_file_lands_under_media_root(self):
        from django.conf import settings
        self.login()
        link = self.post(self.url, upload('../../x.pdf', PDF)).json()['link']
        name = link.split('/media/', 1)[1]
        self.assertTrue(os.path.isfile(os.path.join(settings.MEDIA_ROOT, name)))


class ErrorShapeTests(UploadTestBase):
    def test_error_body_is_plain_json(self):
        self.login()
        response = self.post('froala_editor_image_upload', upload('a.txt', b'x'))
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertIsInstance(json.loads(response.content)['error'], str)
