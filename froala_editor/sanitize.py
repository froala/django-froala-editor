"""Optional server-side cleaning of the HTML a FroalaField stores.

Off unless FROALA_SANITIZE_HTML = True. Needs nh3: pip install "django-froala-editor[sanitize]".
FROALA_SANITIZE_OPTIONS (a dict) overrides any of the nh3.clean() arguments below.
"""
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

try:
    import nh3
except ImportError:  # optional dependency
    nh3 = None

# What the editor itself produces: formatting, lists, links, images, tables and video.
TAGS = {
    'a', 'abbr', 'b', 'blockquote', 'br', 'caption', 'code', 'col', 'colgroup', 'dd', 'del', 'div', 'dl', 'dt',
    'em', 'figcaption', 'figure', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'hr', 'i', 'img', 'ins', 'kbd', 'li', 'mark',
    'ol', 'p', 'pre', 'q', 's', 'small', 'source', 'span', 'strike', 'strong', 'sub', 'sup', 'table', 'tbody', 'td',
    'tfoot', 'th', 'thead', 'tr', 'tt', 'u', 'ul', 'video', 'wbr',
}

ATTRIBUTES = {
    '*': {'class', 'style', 'id', 'title', 'dir', 'lang'},
    'a': {'href', 'target', 'rel', 'name'},
    'img': {'src', 'alt', 'width', 'height'},
    'video': {'src', 'controls', 'width', 'height', 'poster'},
    'source': {'src', 'type'},
    'td': {'colspan', 'rowspan'},
    'th': {'colspan', 'rowspan', 'scope'},
    'col': {'span'},
    'colgroup': {'span'},
    'ol': {'start', 'type'},
    'blockquote': {'cite'},
}

URL_SCHEMES = {'http', 'https', 'mailto', 'tel'}


def is_enabled():
    return bool(getattr(settings, 'FROALA_SANITIZE_HTML', False))


def clean_html(value):
    """Return value cleaned when sanitising is on, otherwise unchanged."""
    if not is_enabled() or not isinstance(value, str) or not value:
        return value
    if nh3 is None:
        raise ImproperlyConfigured(
            'FROALA_SANITIZE_HTML is on but nh3 is not installed: pip install "django-froala-editor[sanitize]"')
    options = {
        'tags': TAGS,
        'clean_content_tags': {'script', 'style'},
        'attributes': ATTRIBUTES,
        'generic_attribute_prefixes': {'data-'},
        'url_schemes': URL_SCHEMES,
        # rel is an allowed attribute, so nh3 must not also set it.
        'link_rel': None,
    }
    options.update(getattr(settings, 'FROALA_SANITIZE_OPTIONS', {}))
    return nh3.clean(value, **options)
