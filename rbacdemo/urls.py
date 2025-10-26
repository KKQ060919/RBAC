"""
URL configuration for rbacdemo project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, re_path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from django.http import Http404
from django.shortcuts import render
from django.http import FileResponse
from django.views import View
import os

class ViewsPageView(View):
    def get(self, request, path):
        # 如果路径没有.html后缀，自动添加
        if not path.endswith('.html'):
            path = path + '.html'
            
        # 计算物理文件路径
        full_path = os.path.join(settings.BASE_DIR, 'rbac-frontend', 'views', path)

        # 检查文件是否存在
        if not os.path.exists(full_path):
            raise Http404(f"Page not found: {path}")

        # 直接返回文件内容，避免被 Django 模板引擎解析 Laytpl 的 {{ }} 语法
        return FileResponse(open(full_path, 'rb'), content_type='text/html; charset=utf-8')

urlpatterns = [
    path('', TemplateView.as_view(template_name='login.html'), name='root_login'),
    path('login.html', TemplateView.as_view(template_name='login.html'), name='login_page'),
    path('index.html', TemplateView.as_view(template_name='index.html'), name='index_page'),
    
    # 添加views目录下HTML文件的路由支持
    re_path(r'^views/(?P<path>.+\.html)$', ViewsPageView.as_view(), name='views_pages'),
    # 支持不带.html后缀的路径
    re_path(r'^(?P<path>dashboard|user/list|role/list|permission/list|profile/info|profile/password|menu/list)$', ViewsPageView.as_view(), name='views_pages_no_ext'),
    
    # API路由
    path('api/', include('rbac.urls')),
    # 兼容旧版/静态前端使用的 /json/ 前缀，映射到相同的API
    path('json/', include('rbac.urls')),
    
    path('admin/', admin.site.urls),
]

# 前端静态资源映射（开发环境）
if settings.DEBUG:
    urlpatterns += static('assets/', document_root=settings.BASE_DIR / 'rbac-frontend' / 'assets')
    urlpatterns += static('css/', document_root=settings.BASE_DIR / 'rbac-frontend' / 'css')
    urlpatterns += static('js/', document_root=settings.BASE_DIR / 'rbac-frontend' / 'js')
    urlpatterns += static('lib/', document_root=settings.BASE_DIR / 'rbac-frontend' / 'lib')
    urlpatterns += static('data/', document_root=settings.BASE_DIR / 'rbac-frontend' / 'data')
    urlpatterns += static('json/', document_root=settings.BASE_DIR / 'rbac-frontend' / 'json')
    urlpatterns += static('images/', document_root=settings.BASE_DIR / 'rbac-frontend' / 'images')
    # 媒体文件（用户上传）
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
