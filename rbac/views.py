"""
视图模块
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth import authenticate
from django.db.models import Q, Count, Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from datetime import datetime, timedelta

from .models import User, Role, Permission, Menu, LoginLog, OperationLog
from .serializers import (
    UserSerializer, RoleSerializer, PermissionSerializer, MenuSerializer,
    LoginLogSerializer, OperationLogSerializer, LoginSerializer,
    PasswordChangeSerializer, UserSimpleSerializer
)
from .utils import create_jwt_token, success_response, error_response, get_client_ip, parse_user_agent
from django.conf import settings
import os
import time
from .permissions import IsAdminUser, HasPermission
import logging

logger = logging.getLogger('rbac')


class AuthViewSet(viewsets.ViewSet):
    """认证视图集"""
    permission_classes = []
    
    @action(methods=['post'], detail=False, permission_classes=[AllowAny])
    def login(self, request):
        """用户登录"""
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response('参数错误')
        
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        
        # 验证用户
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return error_response('账号错误')
        
        if not user.check_password(password):
            # 记录失败日志
            LoginLog.objects.create(
                user=user,
                username=username,
                ip=getattr(request, 'login_ip', '') or get_client_ip(request) or '0.0.0.0',
                user_agent=getattr(request, 'login_user_agent', '') or request.META.get('HTTP_USER_AGENT', ''),
                browser=getattr(request, 'login_browser', '') or parse_user_agent(request.META.get('HTTP_USER_AGENT', ''))[0],
                os=getattr(request, 'login_os', '') or parse_user_agent(request.META.get('HTTP_USER_AGENT', ''))[1],
                status='失败'
            )
            return error_response('密码错误')
        
        if user.status == 0:
            return error_response('用户已被禁用')
        
        # 生成token
        token = create_jwt_token(user)
        
        # 更新最后登录时间
        user.last_login_time = datetime.now()
        user.save(update_fields=['last_login_time'])
        
        # 记录登录日志
        LoginLog.objects.create(
            user=user,
            username=username,
            ip=getattr(request, 'login_ip', '') or get_client_ip(request) or '0.0.0.0',
            user_agent=getattr(request, 'login_user_agent', '') or request.META.get('HTTP_USER_AGENT', ''),
            browser=getattr(request, 'login_browser', '') or parse_user_agent(request.META.get('HTTP_USER_AGENT', ''))[0],
            os=getattr(request, 'login_os', '') or parse_user_agent(request.META.get('HTTP_USER_AGENT', ''))[1],
            status='成功'
        )
        
        # 获取用户角色和权限
        roles = list(user.roles.filter(status=1).values('id', 'name', 'code'))
        permissions = list(Permission.objects.filter(
            roles__users=user, 
            roles__status=1, 
            status=1
        ).distinct().values('id', 'name', 'code', 'type'))
        
        return success_response({
            'token': token,
            'user': {
                'id': user.id,
                'username': user.username,
                'name': user.name,
                'email': user.email,
                'phone': user.phone,
                'avatar': user.avatar,
                'is_superuser': user.is_superuser,
            },
            'roles': roles,
            'permissions': permissions,
        }, msg='登录成功')
    
    @action(methods=['post'], detail=False, permission_classes=[IsAuthenticated])
    def logout(self, request):
        """用户登出"""
        return success_response(msg='退出成功')
    
    @action(methods=['get'], detail=False, permission_classes=[IsAuthenticated])
    def info(self, request):
        """获取当前用户信息"""
        user = request.user
        roles = list(user.roles.filter(status=1).values('id', 'name', 'code'))
        permissions = list(Permission.objects.filter(
            roles__users=user, 
            roles__status=1, 
            status=1
        ).distinct().values('id', 'name', 'code', 'type'))
        
        return success_response({
            'user': UserSerializer(user).data,
            'roles': roles,
            'permissions': permissions,
        })

    @action(methods=['get', 'put'], detail=False, permission_classes=[IsAuthenticated])
    def profile(self, request):
        """获取/更新当前用户个人资料
        GET  /api/auth/profile/
        PUT  /api/auth/profile/
        """
        user = request.user
        if request.method == 'GET':
            return success_response(UserSerializer(user).data)
        # PUT 更新基本资料（不含密码与角色）
        data = request.data.copy()
        allowed_fields = {'name', 'email', 'phone', 'avatar'}
        update_data = {k: v for k, v in data.items() if k in allowed_fields}
        for attr, value in update_data.items():
            setattr(user, attr, value)
        user.save(update_fields=list(update_data.keys()) if update_data else None)
        return success_response(UserSerializer(user).data, msg='资料已更新')

    @action(methods=['post'], detail=False, permission_classes=[IsAuthenticated])
    def upload_avatar(self, request):
        """上传并更新当前用户头像
        POST  /api/auth/upload_avatar/
        表单字段：file（Layui upload 默认字段名）
        """
        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return error_response('未选择文件')

        # 校验大小（2MB）和扩展名
        max_size = 2 * 1024 * 1024
        if uploaded_file.size > max_size:
            return error_response('文件过大，限制为2MB')

        filename = uploaded_file.name or 'avatar'
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.gif']:
            return error_response('仅支持 JPG/PNG/GIF 格式')

        # 保存到 MEDIA_ROOT/avatars/
        avatars_dir = os.path.join(settings.MEDIA_ROOT, 'avatars')
        os.makedirs(avatars_dir, exist_ok=True)
        # 生成唯一文件名：u<id>_<ts><ext>
        ts = int(time.time())
        safe_name = f"u{request.user.id}_{ts}{ext}"
        save_path = os.path.join(avatars_dir, safe_name)

        # 分块写入
        with open(save_path, 'wb') as f:
            for chunk in uploaded_file.chunks():
                f.write(chunk)

        # 生成可访问URL并保存到用户资料
        avatar_url = f"{settings.MEDIA_URL}avatars/{safe_name}"
        user = request.user
        user.avatar = avatar_url
        user.save(update_fields=['avatar'])

        return success_response({'avatar': avatar_url}, msg='上传成功')


class UserViewSet(viewsets.ModelViewSet):
    """用户视图集"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, HasPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'is_staff']
    search_fields = ['username', 'name', 'email', 'phone']
    ordering_fields = ['id', 'create_time']
    ordering = ['-id']
    
    def get_permissions(self):
        action_permission_map = {
            'list': 'user:list',
            # 无独立详情权限码，沿用列表权限
            'retrieve': 'user:list',
            # 与初始化权限保持一致：add/edit/delete
            'create': 'user:add',
            'update': 'user:edit',
            'partial_update': 'user:edit',
            'destroy': 'user:delete',
            # 未设置专门权限码时，沿用编辑权限
            'change_password': 'user:edit',
            'reset_password': 'user:edit',
        }
        self.permission_code = action_permission_map.get(getattr(self, 'action', None))
        return super().get_permissions()
    
    def get_queryset(self):
        """优化查询 - 预加载关联数据"""
        queryset = super().get_queryset()
        if self.action == 'list':
            queryset = queryset.prefetch_related('roles')
        return queryset
    
    def list(self, request, *args, **kwargs):
        """用户列表 - 返回LayUI Table格式"""
        queryset = self.filter_queryset(self.get_queryset())
        
        # 分页
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return Response({
                'code': 0,
                'msg': '',
                'count': self.paginator.page.paginator.count,
                'data': serializer.data
            })
        
        serializer = self.get_serializer(queryset, many=True)
        return success_response(serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        """用户详情 - 返回统一成功响应"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """创建用户"""
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)
            
            # 记录操作日志
            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='创建用户',
                module='用户管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            return success_response(serializer.data, msg='创建成功')
        return error_response(str(serializer.errors))
    
    def update(self, request, *args, **kwargs):
        """更新用户"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            self.perform_update(serializer)
            
            # 记录操作日志
            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='更新用户',
                module='用户管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            return success_response(serializer.data, msg='更新成功')
        return error_response(str(serializer.errors))
    
    def destroy(self, request, *args, **kwargs):
        """删除用户"""
        instance = self.get_object()
        
        # 不能删除超级管理员
        if instance.is_superuser:
            return error_response('不能删除超级管理员')
        
        # 不能删除自己
        if instance.id == request.user.id:
            return error_response('不能删除自己')
        
        self.perform_destroy(instance)
        
        # 记录操作日志
        OperationLog.objects.create(
            user=request.user,
            username=request.user.username,
            action='删除用户',
            module='用户管理',
            method=request.method,
            path=request.path,
            ip=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return success_response(msg='删除成功')
    
    @action(methods=['post'], detail=True)
    def change_password(self, request, pk=None):
        """修改密码"""
        user = self.get_object()
        serializer = PasswordChangeSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(str(serializer.errors))
        
        # 验证旧密码
        if not user.check_password(serializer.validated_data['old_password']):
            return error_response('旧密码错误')
        
        # 设置新密码
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        return success_response(msg='密码修改成功')
    
    @action(methods=['post'], detail=True)
    def reset_password(self, request, pk=None):
        """重置密码"""
        user = self.get_object()
        user.set_password('123456')
        user.save()
        
        # 记录操作日志
        OperationLog.objects.create(
            user=request.user,
            username=request.user.username,
            action='重置密码',
            module='用户管理',
            method=request.method,
            path=request.path,
            ip=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return success_response(msg='密码已重置为123456')


class RoleViewSet(viewsets.ModelViewSet):
    """角色视图集"""
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, HasPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status']
    search_fields = ['name', 'code']
    ordering_fields = ['id', 'create_time']
    ordering = ['-id']
    
    def get_permissions(self):
        action_permission_map = {
            'list': 'role:list',
            'retrieve': 'role:list',
            'create': 'role:add',
            'update': 'role:edit',
            'partial_update': 'role:edit',
            'destroy': 'role:delete',
        }
        self.permission_code = action_permission_map.get(getattr(self, 'action', None))
        return super().get_permissions()
    
    def get_queryset(self):
        """优化查询"""
        queryset = super().get_queryset()
        if self.action == 'list':
            queryset = queryset.prefetch_related('permissions')
        return queryset
    
    def list(self, request, *args, **kwargs):
        """角色列表"""
        queryset = self.filter_queryset(self.get_queryset())
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return Response({
                'code': 0,
                'msg': '',
                'count': self.paginator.page.paginator.count,
                'data': serializer.data
            })
        
        serializer = self.get_serializer(queryset, many=True)
        return success_response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """创建角色"""
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)
            
            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='创建角色',
                module='角色管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            return success_response(serializer.data, msg='创建成功')
        return error_response(str(serializer.errors))
    
    def update(self, request, *args, **kwargs):
        """更新角色"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            self.perform_update(serializer)
            
            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='更新角色',
                module='角色管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            return success_response(serializer.data, msg='更新成功')
        return error_response(str(serializer.errors))
    
    def destroy(self, request, *args, **kwargs):
        """删除角色"""
        instance = self.get_object()
        
        # 检查是否有用户使用该角色
        if instance.users.exists():
            return error_response('该角色下还有用户，不能删除')
        
        self.perform_destroy(instance)
        
        OperationLog.objects.create(
            user=request.user,
            username=request.user.username,
            action='删除角色',
            module='角色管理',
            method=request.method,
            path=request.path,
            ip=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return success_response(msg='删除成功')


class PermissionViewSet(viewsets.ModelViewSet):
    """权限视图集"""
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated, HasPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'type', 'parent_id']
    search_fields = ['name', 'code']
    ordering_fields = ['sort', 'id']
    ordering = ['sort', 'id']
    
    def get_permissions(self):
        action_permission_map = {
            'list': 'permission:list',
            'tree': 'permission:list',
            'retrieve': 'permission:list',
            # 细化按钮级权限
            'create': 'permission:add',
            'update': 'permission:edit',
            'partial_update': 'permission:edit',
            'destroy': 'permission:delete',
        }
        self.permission_code = action_permission_map.get(getattr(self, 'action', None))
        return super().get_permissions()
    
    def list(self, request, *args, **kwargs):
        """权限列表"""
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return success_response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """创建权限 - 返回统一成功响应"""
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)
            # 记录操作日志
            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='创建权限',
                module='权限管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            return success_response(serializer.data, msg='创建成功')
        return error_response(str(serializer.errors))

    def update(self, request, *args, **kwargs):
        """更新权限 - 返回统一成功响应"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            self.perform_update(serializer)
            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='更新权限',
                module='权限管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            return success_response(serializer.data, msg='更新成功')
        return error_response(str(serializer.errors))

    def destroy(self, request, *args, **kwargs):
        """删除权限 - 同时级联删除子权限，返回统一成功响应"""
        instance = self.get_object()

        # 递归删除子权限
        def delete_children(parent_id: int):
            children = Permission.objects.filter(parent_id=parent_id)
            for child in children:
                delete_children(child.id)
            # 批量删除当前层的子节点
            children.delete()

        delete_children(instance.id)
        self.perform_destroy(instance)

        OperationLog.objects.create(
            user=request.user,
            username=request.user.username,
            action='删除权限',
            module='权限管理',
            method=request.method,
            path=request.path,
            ip=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )

        return success_response(msg='删除成功')

    @action(methods=['get'], detail=False)
    def tree(self, request):
        """权限树"""
        permissions = Permission.objects.filter(status=1).order_by('sort', 'id')
        
        # 构建树结构
        permission_dict = {}
        tree = []
        
        for perm in permissions:
            perm_data = PermissionSerializer(perm).data
            perm_data['children'] = []
            permission_dict[perm.id] = perm_data
        
        for perm in permissions:
            if perm.parent_id == 0:
                tree.append(permission_dict[perm.id])
            elif perm.parent_id in permission_dict:
                permission_dict[perm.parent_id]['children'].append(permission_dict[perm.id])
        
        return success_response(tree)


class MenuViewSet(viewsets.ModelViewSet):
    """菜单视图集"""
    queryset = Menu.objects.all()
    serializer_class = MenuSerializer
    permission_classes = [IsAuthenticated, HasPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'parent_id']
    search_fields = ['title']
    ordering_fields = ['sort', 'id']
    ordering = ['sort', 'id']
    
    def get_permissions(self):
        action_permission_map = {
            'list': 'menu:list',
            'tree': 'menu:list',
            'retrieve': 'menu:list',
            # 细化按钮级权限
            'create': 'menu:add',
            'update': 'menu:edit',
            'partial_update': 'menu:edit',
            'destroy': 'menu:delete',
            # 'user_menus': None  # 留空表示仅需登录
        }
        self.permission_code = action_permission_map.get(getattr(self, 'action', None))
        return super().get_permissions()
    
    def create(self, request, *args, **kwargs):
        """创建菜单 - 返回统一成功响应"""
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)

            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='创建菜单',
                module='菜单管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )

            return success_response(serializer.data, msg='创建成功')
        return error_response(str(serializer.errors))

    def update(self, request, *args, **kwargs):
        """更新菜单 - 返回统一成功响应"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            self.perform_update(serializer)

            OperationLog.objects.create(
                user=request.user,
                username=request.user.username,
                action='更新菜单',
                module='菜单管理',
                method=request.method,
                path=request.path,
                ip=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )

            return success_response(serializer.data, msg='更新成功')
        return error_response(str(serializer.errors))

    def destroy(self, request, *args, **kwargs):
        """删除菜单 - 返回统一成功响应"""
        instance = self.get_object()
        self.perform_destroy(instance)

        OperationLog.objects.create(
            user=request.user,
            username=request.user.username,
            action='删除菜单',
            module='菜单管理',
            method=request.method,
            path=request.path,
            ip=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )

        return success_response(msg='删除成功')

    def list(self, request, *args, **kwargs):
        """菜单列表"""
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return success_response(serializer.data)
    
    @action(methods=['get'], detail=False)
    def tree(self, request):
        """菜单树"""
        menus = Menu.objects.filter(status=1).order_by('sort', 'id')
        
        # 构建树结构
        menu_dict = {}
        tree = []
        
        for menu in menus:
            menu_data = MenuSerializer(menu).data
            menu_data['children'] = []
            menu_dict[menu.id] = menu_data
        
        for menu in menus:
            if menu.parent_id == 0:
                tree.append(menu_dict[menu.id])
            elif menu.parent_id in menu_dict:
                menu_dict[menu.parent_id]['children'].append(menu_dict[menu.id])
        
        return success_response(tree)
    
    @action(methods=['post'], detail=False)
    def check_permission(self, request):
        """检查用户是否拥有指定权限码"""
        permission_code = request.data.get('permission_code', '').strip()
        if not permission_code:
            return error_response('权限码不能为空')
        
        user = request.user
        if user.is_superuser:
            return success_response({'has_permission': True})
        
        user_perms = self._get_user_permission_codes(user)
        has_permission = user_perms['check_function'](permission_code)
        
        return success_response({'has_permission': has_permission})
    
    def _get_user_permission_codes(self, user):
        """获取用户权限码集合（支持动态权限码）"""
        # 1. 获取用户在Permission表中明确定义的权限码
        explicit_perm_codes = set(
            Permission.objects.filter(
                roles__users=user,
                roles__status=1,
                status=1
            ).values_list('code', flat=True)
        )
        
        # 2. 获取用户角色，用于动态权限判断
        user_roles = user.roles.filter(status=1)
        
        # 3. 检查是否有通配符权限（如 admin:*, user:* 等）
        wildcard_permissions = set()
        for perm_code in explicit_perm_codes:
            if perm_code.endswith(':*'):
                wildcard_permissions.add(perm_code[:-1])  # 去掉 :*
        
        # 4. 动态权限码检查函数
        def has_dynamic_permission(code):
            # 如果明确定义了该权限，直接返回
            if code in explicit_perm_codes:
                return True
            
            # 检查通配符权限
            if ':' in code:
                prefix = code.split(':')[0]
                if prefix in wildcard_permissions:
                    return True
            
            # 检查角色级别的动态权限
            # 如果用户有管理员角色，可以访问所有菜单
            admin_role_names = ['admin', 'administrator', '管理员', '超级管理员']
            if user_roles.filter(name__in=admin_role_names).exists():
                return True
                
            return False
        
        # 5. 返回权限检查函数和明确权限码
        return {
            'explicit_codes': explicit_perm_codes,
            'check_function': has_dynamic_permission
        }

    @action(methods=['get'], detail=False)
    def user_menus(self, request):
        """获取用户菜单（按权限过滤）"""
        user = request.user
        
        # 超管拿全部
        if user.is_superuser:
            menus = Menu.objects.filter(status=1).order_by('sort', 'id')
        else:
            # 根据用户权限过滤：仅返回其拥有对应页面权限的菜单
            # 完全动态：优先使用菜单自身的 permission_code 判定可见性
            # 不再依赖硬编码的 href -> permission 对照
            # 用户拥有的权限码集合（包含动态权限码支持）
            user_perms = self._get_user_permission_codes(user)
            user_perm_codes = user_perms['explicit_codes']
            has_permission = user_perms['check_function']
            
            # 先取所有启用菜单
            all_menus = list(Menu.objects.filter(status=1).order_by('sort', 'id'))

            def allow(menu: Menu) -> bool:
                href = (menu.href or '').strip()

                # 目录节点处理：不再使用目录权限码做显示门槛，统一放行，最后按是否有可见子节点裁剪
                if not href:
                    return True

                # 页面节点处理
                # 非视图链接（外链等）默认放行；如绑定了权限码则按权限码校验
                if not href.startswith('views/'):
                    perm_code = (getattr(menu, 'permission_code', '') or '').strip()
                    return has_permission(perm_code) if perm_code else True

                # views/* 页面：若自身未配置权限码则默认可见；配置了则按动态权限码校验
                perm_code = (getattr(menu, 'permission_code', '') or '').strip()
                return has_permission(perm_code) if perm_code else True

            # 建立 id -> menu 映射，便于自底向上补全目录
            menu_by_id = {m.id: m for m in all_menus}

            # 第一步：判定直接可见的菜单（页面或目录）
            allowed_ids = {m.id for m in all_menus if allow(m)}

            # 第二步：为所有可见节点补全到根的祖先目录
            include_ids = set(allowed_ids)
            for mid in list(allowed_ids):
                cur = menu_by_id.get(mid)
                # 向上回溯，将父级目录加入可见集合（即使目录自身未授权）
                while cur and getattr(cur, 'parent_id', 0):
                    pid = cur.parent_id
                    parent = menu_by_id.get(pid)
                    if not parent:
                        break
                    if pid not in include_ids:
                        include_ids.add(pid)
                    cur = parent

            # 构建 id -> 节点，仅包含需要展示的节点
            menu_map = {}
            for m in all_menus:
                if m.id in include_ids:
                    menu_map[m.id] = {
                        'id': m.id,
                        'title': m.title,
                        'icon': m.icon,
                        'href': m.href,
                        'permission_code': getattr(m, 'permission_code', ''),
                        'parent_id': m.parent_id,
                        'children': []
                    }

            # 组树：仅当父节点也在 include_ids 时挂接
            tree = []
            for node in list(menu_map.values()):
                pid = node.get('parent_id')
                if pid in (0, None):
                    tree.append(node)
                elif pid in menu_map:
                    menu_map[pid]['children'].append(node)

            # 递归剔除没有任何叶子页面的纯空目录
            def has_visible_leaf(n: dict) -> bool:
                # 页面叶子：存在 href 即可视为可见
                if (n.get('href') or '').strip():
                    return True
                # 否则仅当存在可见子节点时保留
                kept_children = []
                for c in n['children']:
                    if has_visible_leaf(c):
                        kept_children.append(c)
                n['children'] = kept_children
                return len(kept_children) > 0

            filtered_tree = []
            for root in tree:
                if has_visible_leaf(root):
                    filtered_tree.append(root)

            # 直接返回已构造的树
            return success_response(filtered_tree)
        
        # 超管：原样构建树
        menu_dict = {}
        tree = []
        for menu in menus:
            menu_dict[menu.id] = {
                'id': menu.id,
                'title': menu.title,
                'icon': menu.icon,
                'href': menu.href,
                'permission_code': getattr(menu, 'permission_code', ''),
                'children': []
            }
        for menu in menus:
            if menu.parent_id == 0:
                tree.append(menu_dict[menu.id])
            elif menu.parent_id in menu_dict:
                menu_dict[menu.parent_id]['children'].append(menu_dict[menu.id])
        return success_response(tree)


class LoginLogViewSet(viewsets.ReadOnlyModelViewSet):
    """登录日志视图集"""
    queryset = LoginLog.objects.all()
    serializer_class = LoginLogSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['username', 'status']
    search_fields = ['username', 'ip']
    ordering_fields = ['login_time']
    ordering = ['-login_time']
    
    def list(self, request, *args, **kwargs):
        """登录日志列表"""
        queryset = self.filter_queryset(self.get_queryset())
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return Response({
                'code': 0,
                'msg': '',
                'count': self.paginator.page.paginator.count,
                'data': serializer.data
            })
        
        serializer = self.get_serializer(queryset, many=True)
        return success_response(serializer.data)


class OperationLogViewSet(viewsets.ReadOnlyModelViewSet):
    """操作日志视图集"""
    queryset = OperationLog.objects.all()
    serializer_class = OperationLogSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['username', 'module']
    search_fields = ['username', 'action', 'module']
    ordering_fields = ['create_time']
    ordering = ['-create_time']
    
    def list(self, request, *args, **kwargs):
        """操作日志列表"""
        queryset = self.filter_queryset(self.get_queryset())
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return Response({
                'code': 0,
                'msg': '',
                'count': self.paginator.page.paginator.count,
                'data': serializer.data
            })
        
        serializer = self.get_serializer(queryset, many=True)
        return success_response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    """仪表板统计数据"""
    try:
        # 获取统计数据
        user_count = User.objects.count()
        role_count = Role.objects.count()
        permission_count = Permission.objects.count()
        menu_count = Menu.objects.count()
        
        # 获取今日登录次数
        today = datetime.now().date()
        today_login_count = LoginLog.objects.filter(
            login_time__date=today,
            status='成功'
        ).count()
        
        # 获取在线用户数（最近30分钟有登录记录的）
        online_threshold = datetime.now() - timedelta(minutes=30)
        online_count = LoginLog.objects.filter(
            login_time__gte=online_threshold,
            status='成功'
        ).values('user_id').distinct().count()
        
        # 获取最近7天登录趋势
        seven_days_ago = datetime.now() - timedelta(days=7)
        login_trend = []
        for i in range(7):
            day = (datetime.now() - timedelta(days=6-i)).date()
            count = LoginLog.objects.filter(
                login_time__date=day,
                status='成功'
            ).count()
            login_trend.append({
                'date': day.strftime('%Y-%m-%d'),
                'count': count
            })
        
        # 最近操作日志
        recent_logs = OperationLog.objects.all().order_by('-create_time')[:10]
        recent_logs_data = OperationLogSerializer(recent_logs, many=True).data
        
        return success_response({
            'userCount': user_count,
            'roleCount': role_count,
            'permissionCount': permission_count,
            'menuCount': menu_count,
            'todayLoginCount': today_login_count,
            'onlineCount': online_count,
            'loginTrend': login_trend,
            'recentLogs': recent_logs_data
        })
    except Exception as e:
        logger.error(f'获取仪表板统计数据失败: {str(e)}')
        return error_response('获取统计数据失败')
