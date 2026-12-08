import os
import uuid

from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation
from django.http import JsonResponse
from django.utils.functional import SimpleLazyObject
from django.utils.module_loading import import_string
from django.utils.text import get_valid_filename
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

DEFAULT_MAX_UPLOAD_SIZE = 10 * 1024 * 1024

DEFAULT_IMAGE_EXTENSIONS = ('jpg', 'jpeg', 'png', 'gif', 'webp')

DEFAULT_FILE_EXTENSIONS = (
    'pdf', 'txt', 'csv', 'rtf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'odt', 'ods', 'odp',
    'zip', 'gz', '7z', 'mp3', 'wav', 'ogg', 'mp4', 'webm', 'mov', 'jpg', 'jpeg', 'png', 'gif', 'webp',
)

# Never accepted, whatever FROALA_FILE_EXTENSIONS says: a browser or a server would run them.
BLOCKED_EXTENSIONS = frozenset((
    'html', 'htm', 'xhtml', 'shtml', 'xht', 'mht', 'mhtml', 'svg', 'svgz', 'xml', 'xsl', 'xslt', 'js', 'mjs',
    'css', 'swf', 'php', 'php3', 'php4', 'php5', 'phtml', 'phar', 'py', 'pyc', 'pl', 'cgi', 'rb', 'asp', 'aspx',
    'jsp', 'jspx', 'sh', 'bash', 'bat', 'cmd', 'com', 'exe', 'dll', 'msi', 'jar', 'htaccess', 'config',
))

# Leading bytes of each raster format accepted as an image. SVG is never an image here.
IMAGE_SIGNATURES = {
    'jpeg': lambda head: head.startswith(b'\xff\xd8\xff'),
    'png': lambda head: head.startswith(b'\x89PNG\r\n\x1a\n'),
    'gif': lambda head: head[:6] in (b'GIF87a', b'GIF89a'),
    'webp': lambda head: head[:4] == b'RIFF' and head[8:12] == b'WEBP',
    'bmp': lambda head: head.startswith(b'BM'),
    'avif': lambda head: head[4:8] == b'ftyp' and head[8:12] in (b'avif', b'avis'),
}
IMAGE_EXTENSION_FORMATS = {
    'jpg': 'jpeg', 'jpeg': 'jpeg', 'jpe': 'jpeg', 'png': 'png', 'gif': 'gif', 'webp': 'webp', 'bmp': 'bmp',
    'avif': 'avif',
}


# Allow for a custom storage backend defined in settings.
def get_storage_class():
    return import_string(getattr(settings, 'FROALA_STORAGE_BACKEND', 'django.core.files.storage.DefaultStorage'))()


storage = SimpleLazyObject(get_storage_class)


class UploadError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def error(message, status):
    return JsonResponse({'error': str(message)}, status=status)


def has_upload_permission(request):
    """FROALA_UPLOAD_PERMISSION: unset → any logged-in user; 'public' → anyone; else a callable or dotted path
    taking the request and returning True to allow the upload."""
    permission = getattr(settings, 'FROALA_UPLOAD_PERMISSION', None)
    if permission is None:
        user = getattr(request, 'user', None)
        return bool(user is not None and user.is_authenticated)
    if permission == 'public':
        return True
    if isinstance(permission, str):
        permission = import_string(permission)
    return bool(permission(request))


def extension(name):
    return os.path.splitext(name)[1].lower().lstrip('.')


def allowed_extensions(setting, default):
    return {ext.lower().lstrip('.') for ext in getattr(settings, setting, default)} - BLOCKED_EXTENSIONS


def get_upload(request):
    if 'file' not in request.FILES:
        raise UploadError(_('No file was uploaded.'))
    the_file = request.FILES['file']
    max_size = getattr(settings, 'FROALA_MAX_UPLOAD_SIZE', DEFAULT_MAX_UPLOAD_SIZE)
    if max_size is not None and the_file.size > max_size:
        raise UploadError(_('The file is too large.'))
    return the_file


def check_image(the_file):
    allowed = allowed_extensions('FROALA_IMAGE_EXTENSIONS', DEFAULT_IMAGE_EXTENSIONS)
    if extension(the_file.name) not in allowed:
        raise UploadError(_('You can only upload images.'))
    the_file.seek(0)
    head = the_file.read(16)
    the_file.seek(0)
    formats = {IMAGE_EXTENSION_FORMATS[ext] for ext in allowed if ext in IMAGE_EXTENSION_FORMATS}
    if not any(IMAGE_SIGNATURES[fmt](head) for fmt in formats):
        raise UploadError(_('You can only upload images.'))


def check_file(the_file):
    if extension(the_file.name) not in allowed_extensions('FROALA_FILE_EXTENSIONS', DEFAULT_FILE_EXTENSIONS):
        raise UploadError(_('This file type is not allowed.'))


def save(request, the_file, default_path):
    upload_to = getattr(settings, 'FROALA_UPLOAD_PATH', default_path)
    try:
        name = get_valid_filename(os.path.basename(the_file.name))
    except SuspiciousFileOperation:
        raise UploadError(_('Invalid file name.'))
    # A random prefix keeps names unguessable and stops one upload replacing another.
    path = storage.save(os.path.join(upload_to, '%s_%s' % (uuid.uuid4().hex[:16], name)), the_file)
    return JsonResponse({'link': request.build_absolute_uri(storage.url(path))})


def handle_upload(request, check, default_path):
    if not has_upload_permission(request):
        return error(_('You do not have permission to upload files.'), 403)
    try:
        the_file = get_upload(request)
        check(the_file)
        return save(request, the_file, default_path)
    except UploadError as e:
        return error(e.message, e.status)


@require_POST
def image_upload(request):
    return handle_upload(request, check_image, 'uploads/froala_editor/images/')


@require_POST
def file_upload(request):
    return handle_upload(request, check_file, 'uploads/froala_editor/files/')
