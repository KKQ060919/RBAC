"""
RBAC应用路由配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AuthViewSet, UserViewSet, RoleViewSet, PermissionViewSet,
    MenuViewSet, LoginLogViewSet, OperationLogViewSet, dashboard_stats
)

# 创建路由器
router = DefaultRouter()

# 注册视图集
router.register(r'users', UserViewSet, basename='user')
router.register(r'roles', RoleViewSet, basename='role')
router.register(r'permissions', PermissionViewSet, basename='permission')
router.register(r'menus', MenuViewSet, basename='menu')
router.register(r'login-logs', LoginLogViewSet, basename='login-log')
router.register(r'operation-logs', OperationLogViewSet, basename='operation-log')

# URL配置
urlpatterns = [
    # 认证相关
    path('auth/login/', AuthViewSet.as_view({'post': 'login'}), name='login'),
    path('auth/logout/', AuthViewSet.as_view({'post': 'logout'}), name='logout'),
    path('auth/info/', AuthViewSet.as_view({'get': 'info'}), name='auth-info'),
    path('auth/profile/', AuthViewSet.as_view({'get': 'profile', 'put': 'profile'}), name='auth-profile'),
    path('auth/upload_avatar/', AuthViewSet.as_view({'post': 'upload_avatar'}), name='auth-upload-avatar'),
    
    # 仪表板统计
    path('dashboard/stats/', dashboard_stats, name='dashboard-stats'),
    
    # 其他API
    path('', include(router.urls)),
]

