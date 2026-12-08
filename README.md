# Django Froala WYSIWYG Editor

>django-froala-editor package helps integrate [Froala WYSIWYG HTML editor](https://froala.com/wysiwyg-editor/) with Django.

## Supported versions

| django-froala-editor | Django | Python |
|---|---|---|
| 6.x (this branch) | 6.1 | 3.12, 3.13, 3.14, 3.15 |
| 5.6.0 and earlier | not declared | not declared |

## Getting started

1. Install the package:

  `pip install django-froala-editor`

  To clean the editor's HTML on the server as well (see [Sanitising stored HTML](#sanitising-stored-html)):

  `pip install "django-froala-editor[sanitize]"`

2. Add `froala_editor` to INSTALLED_APPS in `settings.py`.

3. Add the following line to `urlpatterns` in your application's `urls.py`.

```python
from django.urls import include, path

urlpatterns = [
    # ...
    path('froala_editor/', include('froala_editor.urls')),
]
```

Skip this url inclusion if you don't want image and file upload inside WYSIWYG editor. Images from URLs can still be embedded. Only logged-in users can upload by default; see [Uploads](#uploads).

## Usage

```python
from django.db import models
from froala_editor.fields import FroalaField

class Page(models.Model):
  content = FroalaField()
```

`FroalaField` uses `froala_editor.widgets.FroalaEditor` as its widget. You may directly use this widget with any of your forms.py:

```python
from django import forms
from froala_editor.widgets import FroalaEditor

class PageForm(forms.ModelForm):
  content = forms.CharField(widget=FroalaEditor)
```

### Usage outside admin

When used outside the Django admin, the media files are to be manually included in the template. Inside the ``<head>`` section or before the form is rendered, include:

```python
{{ form.media }}
```

### Usage with virtual environment

To use Froala Editor in virtual environment, see [https://tutorial.djangogirls.org/en/django_installation/](https://tutorial.djangogirls.org/en/django_installation/) for how to setup virtual environment & to start your application in virtual environment.

### Options

Froala Editor provides several options for customizing the editor. See [https://froala.com/wysiwyg-editor/docs](https://froala.com/wysiwyg-editor/docs) for all available options.
You can provide a dictionary of these options as `FROALA_EDITOR_OPTIONS` setting in `settings.py`. These options would then be used for all instances of the WYSIWYG editor in the project.

Options for individual field can also be provided via `FroalaField` or `FroalaEditor` class. This overrides any options set via `FROALA_EDITOR_OPTIONS`:

```python
from django.db import models
from froala_editor.fields import FroalaField

class Page(models.Model):
  content = FroalaField(options={
    'toolbarInline': True,
  })
```

```python
from django import forms
from froala_editor.widgets import FroalaEditor

class PageForm(forms.ModelForm):
  content = forms.CharField(widget=FroalaEditor(options={
    'toolbarInline': True,
  }))
```

### Theme

You may provide the name of the theme to be used as `theme` argument to `FroalaField` or `FroalaEditor`.

```python
from django.db import models
from froala_editor.fields import FroalaField

class Page(models.Model):
  content = FroalaField(theme='dark')
```

`FROALA_EDITOR_THEME` can be set in `settings.py` making all instances of the editor to use a theme. However, `theme` argument in `FroalaField` and `FroalaEditor` overrides `FROALA_EDITOR_THEME`. Using a theme named 'dark' would require the existence of the file `froala_editor/static/froala_editor/css/themes/dark.min.css`. Available themes are: 'dark', 'gray' and 'red'.

### Plugins

Froala Editor comes with the plugins: block style, text & background colors, font size, font family, insert video, insert table, media manager, lists and file upload. By default, all plugins are enabled by default in this package. See [https://froala.com/wysiwyg-editor/docs/plugins](<https://froala.com/wysiwyg-editor/docs/plugins>) for all available plugins.

`FROALA_EDITOR_PLUGINS` can be set in `settings.py` to tell which plugins should all instances of Froala Editor be using. By default, it is

```python
FROALA_EDITOR_PLUGINS = ('align', 'char_counter', 'code_beautifier' ,'code_view', 'colors', 'draggable', 'emoticons',
        'entities', 'file', 'font_family', 'font_size', 'fullscreen', 'image_manager', 'image', 'inline_style',
        'line_breaker', 'link', 'lists', 'paragraph_format', 'paragraph_style', 'quick_insert', 'quote', 'save', 'table',
        'url', 'video')
```

The usage of `plugins` argument with `FroalaEditor` or `FroalaField` overrides this for that particular instance.

```python
from django.db import models
from froala_editor.fields import FroalaField

class Page(models.Model):
  content = FroalaField(plugins=('font_size', 'font_family'))
```

### Third party integrations

`FROALA_EDITOR_THIRD_PARTY` setting can be used to load the editor's third party integrations (`embedly`, `spell_checker`, `font_awesome`, `image_tui`). To enable, in `settings.py`:

```python
FROALA_EDITOR_THIRD_PARTY = ('embedly', 'spell_checker')
```

Similar to plugin configuration, this can also be overridden with the `third_party` argument of `FroalaEditor` and `FroalaField`.

Use your key for SCAYT Web SpellChecker with `SCAYT_CUSTOMER_ID` in your project settings.


### Uploads

Image and file uploads are enabled when the urls of this package are included in your urls.py. `FroalaEditor` and `FroalaField` take `image_upload=False` and `file_upload=False` to turn either off for one field.

The upload views accept `POST` only, need a valid CSRF token, and check:

| Setting | Default | What it does |
|---|---|---|
| `FROALA_UPLOAD_PERMISSION` | logged-in users | Who may upload. `'public'` allows anyone (the behaviour before 6.x). A callable, or its dotted path, takes the request and returns `True` to allow, e.g. `lambda request: request.user.is_staff`. |
| `FROALA_MAX_UPLOAD_SIZE` | `10485760` (10 MB) | Largest upload in bytes. `None` turns the limit off. |
| `FROALA_IMAGE_EXTENSIONS` | `jpg, jpeg, png, gif, webp` | Image extensions accepted. The file's contents must also be one of these formats (`bmp` and `avif` can be added). SVG is never accepted as an image. |
| `FROALA_FILE_EXTENSIONS` | documents, archives, audio, video and raster images | File extensions accepted. HTML, SVG, XML, JavaScript, CSS and server-side or executable types are always refused, even if listed. |
| `FROALA_UPLOAD_PATH` | `uploads/froala_editor/images/`, `uploads/froala_editor/files/` | Where uploads are stored inside the storage. Setting it puts images and files in the same folder. |
| `FROALA_STORAGE_BACKEND` | Django's default storage | Dotted path of the storage class used for uploads, e.g. one for S3. |

The size check runs after Django has received the file, so also cap the request body at your web server (for example nginx `client_max_body_size`).

Stored names get a random prefix, so they can't be guessed and one upload never replaces another. A refused upload gets a 4xx response with `{"error": "..."}`; the editor shows its generic upload error, and the server's message is in the response passed to the `image.error` / `file.error` events.

**Serving uploads safely.** Django doesn't serve `MEDIA_ROOT` in production; your web server or storage does. Serve uploads from a separate domain if you can, and at least send `X-Content-Type-Options: nosniff` and, for the files folder, `Content-Disposition: attachment`. For example, in nginx:

```nginx
location /media/uploads/froala_editor/ {
    add_header X-Content-Type-Options nosniff;
}
location /media/uploads/froala_editor/files/ {
    add_header X-Content-Type-Options nosniff;
    add_header Content-Disposition attachment;
}
```

### Sanitising stored HTML

`FroalaField` stores the HTML the browser posts. Anyone who can submit the form can post any HTML, so rendering the field with `{{ page.content|safe }}` is a stored XSS hole unless the HTML is cleaned on the server.

Install the `sanitize` extra and turn it on:

```python
FROALA_SANITIZE_HTML = True
```

Every `FroalaField` then cleans its value with [nh3](https://pypi.org/project/nh3/) when the form is validated and when the model is saved: scripts, event handlers, `javascript:` links and tags the editor doesn't produce are removed, while formatting, `class` and `style`, `data-*` attributes, links, images, tables and video are kept. `FROALA_SANITIZE_OPTIONS` is a dict of `nh3.clean()` arguments that replace the defaults (see `froala_editor/sanitize.py`), for example to allow `iframe` embeds from a host you trust. If the setting is on and nh3 isn't installed, `manage.py check` reports `froala_editor.E001`.

Content saved before you turned it on isn't cleaned until it is saved again.

### Other Settings

`USE_FROALA_EDITOR` - default True  
If set to False in your Django settings, disables Froala editor and uses a TextArea instead. `FroalaField(use_froala=False)` does the same for one field.

`FROALA_JS_COOKIE` - default False.  
If set to True, it assumes [js-cookie](https://github.com/js-cookie/js-cookie) is installed and included to get the CSRF token using js-cookie. The cookie name follows Django's `CSRF_COOKIE_NAME`. Uploads need the token in a cookie, so they don't work with `CSRF_COOKIE_HTTPONLY = True` or `CSRF_USE_SESSIONS = True`.

## Upgrading to 6.x

- Django 6.1 (6.1.x only; installing it with Django 6.2 or later is refused until a release supports it) and Python 3.12 or newer are required.
- **Uploads need a logged-in user.** Set `FROALA_UPLOAD_PERMISSION = 'public'` to keep anonymous uploads.
- Uploads are limited to 10 MB, images must really be JPEG, PNG, GIF or WebP, and SVG, HTML and script files are refused. See [Uploads](#uploads) to change the lists.
- Uploaded names get a random prefix, and the file upload link is now absolute, like the image one.
- `GET` requests and requests without a file get 405 and 400 instead of a server error.
- `FroalaField(third_party=...)`, `FroalaField(use_froala=...)` and the `image_upload` / `file_upload` arguments now work; before, they were ignored.
- A `language` in a field's `options` now loads its language file.
- The unused `inlineMode` option is no longer sent to the editor.

## Development

```bash
python -m venv venv && . venv/bin/activate
pip install -e ".[sanitize]"
python runtests.py
```

### Release

```bash
pip install build twine
python -m build
twine check dist/*
twine upload dist/*
```

## License

This package is available under the BSD 3-Clause License. However, in order to use Froala WYSIWYG HTML Editor plugin you should purchase a license for it.

See [https://froala.com/wysiwyg-editor/pricing](https://froala.com/wysiwyg-editor/pricing) for licensing the Froala Editor.

If you bought a license and got your key, the easiest way to implement it is to put it into the `FROALA_EDITOR_OPTIONS` setting in `settings.py`:

```python
FROALA_EDITOR_OPTIONS = {
  'key': '<our key goes here>',
  # other options
  # ...
}
