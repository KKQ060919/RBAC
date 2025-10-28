from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve as static_serve


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('rbac.urls')),

    # Frontend entry points
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
    path('index.html', TemplateView.as_view(template_name='index.html'), name='index'),
    path('login.html', TemplateView.as_view(template_name='login.html'), name='login'),
    # Serve frontend views/*.html as static files to avoid Django template parsing
    re_path(r'^views/(?P<path>.*)$', static_serve, {
        'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'views')
    }),
]

# Serve media in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # Serve frontend asset directories directly at their original prefixes
    urlpatterns += [
        re_path(r'^assets/(?P<path>.*)$', static_serve, {
            'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'assets')
        }),
        re_path(r'^css/(?P<path>.*)$', static_serve, {
            'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'css')
        }),
        re_path(r'^js/(?P<path>.*)$', static_serve, {
            'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'js')
        }),
        re_path(r'^lib/(?P<path>.*)$', static_serve, {
            'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'lib')
        }),
        re_path(r'^images/(?P<path>.*)$', static_serve, {
            'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'images')
        }),
        re_path(r'^data/(?P<path>.*)$', static_serve, {
            'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'data')
        }),
        re_path(r'^json/(?P<path>.*)$', static_serve, {
            'document_root': str(settings.BASE_DIR / 'rbac-frontend' / 'json')
        }),
    ]


