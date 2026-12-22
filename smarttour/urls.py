"""URL configuration for SmartTour project."""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


def custom_404(request, exception=None):
    """Custom 404 handler."""
    from django.shortcuts import render
    return render(request, 'smarttour_app/404.html', status=404)


def custom_500(request):
    """Custom 500 handler."""
    from django.shortcuts import render
    return render(request, 'smarttour_app/500.html', status=500)


handler404 = custom_404
handler500 = custom_500

admin.site.site_header = 'SmartTour Admin'
admin.site.site_title = 'SmartTour'
admin.site.index_title = 'Upload destination, hotel, restaurant and attraction photos here'


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('smarttour_app.urls')),
]

if settings.DEBUG:
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += staticfiles_urlpatterns()
