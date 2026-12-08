from django.urls import include, path

urlpatterns = [
    path('froala_editor/', include('froala_editor.urls')),
]
