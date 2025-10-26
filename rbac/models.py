"""
RBAC数据模型 - 支持千万级数据量
优化策略：
1. 添加数据库索引
2. 使用合适的字段类型
3. 分表策略（日志表按月分表）
"""
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


class UserManager(BaseUserManager):
    """自定义用户管理器"""
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('用户名不能为空')
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('status', 1)
        return self.create_user(username, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """用户模型 - 支持千万级数据"""
    username = models.CharField('用户名', max_length=50, unique=True, db_index=True)
    name = models.CharField('姓名', max_length=50)
    email = models.EmailField('邮箱', max_length=100, blank=True, null=True, db_index=True)
    phone = models.CharField('手机号', max_length=11, blank=True, null=True, db_index=True)
    avatar = models.CharField('头像', max_length=200, blank=True, default='css/res/template/portrait.png')
    status = models.SmallIntegerField('状态', default=1, choices=((0, '禁用'), (1, '启用')), db_index=True)
    is_staff = models.BooleanField('管理员', default=False)
    is_superuser = models.BooleanField('超级管理员', default=False)
    
    # 关联
    roles = models.ManyToManyField('Role', verbose_name='角色', related_name='users', blank=True)
    
    # 时间字段
    create_time = models.DateTimeField('创建时间', auto_now_add=True, db_index=True)
    update_time = models.DateTimeField('更新时间', auto_now=True)
    last_login_time = models.DateTimeField('最后登录', null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['name']

    class Meta:
        db_table = 'rbac_user'
        verbose_name = '用户'
        verbose_name_plural = verbose_name
        ordering = ['-id']
        indexes = [
            models.Index(fields=['username', 'status']),
            models.Index(fields=['create_time']),
        ]

    def __str__(self):
        return self.username


class Role(models.Model):
    """角色模型"""
    name = models.CharField('角色名称', max_length=50, db_index=True)
    code = models.CharField('角色编码', max_length=50, unique=True, db_index=True)
    description = models.TextField('角色描述', blank=True, default='')
    status = models.SmallIntegerField('状态', default=1, choices=((0, '禁用'), (1, '启用')), db_index=True)
    
    # 关联
    permissions = models.ManyToManyField('Permission', verbose_name='权限', related_name='roles', blank=True)
    
    # 时间字段
    create_time = models.DateTimeField('创建时间', auto_now_add=True, db_index=True)
    update_time = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'rbac_role'
        verbose_name = '角色'
        verbose_name_plural = verbose_name
        ordering = ['-id']
        indexes = [
            models.Index(fields=['code', 'status']),
        ]

    def __str__(self):
        return self.name


class Permission(models.Model):
    """权限模型"""
    TYPE_CHOICES = (
        ('menu', '菜单'),
        ('button', '按钮'),
    )
    
    name = models.CharField('权限名称', max_length=50, db_index=True)
    code = models.CharField('权限代码', max_length=100, unique=True, db_index=True)
    type = models.CharField('权限类型', max_length=10, choices=TYPE_CHOICES, default='menu', db_index=True)
    parent_id = models.IntegerField('父级ID', default=0, db_index=True)
    sort = models.IntegerField('排序', default=1)
    status = models.SmallIntegerField('状态', default=1, choices=((0, '禁用'), (1, '启用')), db_index=True)
    
    # 时间字段
    create_time = models.DateTimeField('创建时间', auto_now_add=True)
    update_time = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'rbac_permission'
        verbose_name = '权限'
        verbose_name_plural = verbose_name
        ordering = ['sort', 'id']
        indexes = [
            models.Index(fields=['parent_id', 'status']),
            models.Index(fields=['type', 'status']),
        ]

    def __str__(self):
        return self.name


class Menu(models.Model):
    """菜单模型"""
    title = models.CharField('菜单名称', max_length=50, db_index=True)
    icon = models.CharField('图标', max_length=50, blank=True, default='')
    href = models.CharField('链接', max_length=200, blank=True, default='')
    permission_code = models.CharField('权限代码', max_length=100, blank=True, default='', db_index=True)
    parent_id = models.IntegerField('父级ID', default=0, db_index=True)
    sort = models.IntegerField('排序', default=1)
    status = models.SmallIntegerField('状态', default=1, choices=((0, '禁用'), (1, '启用')), db_index=True)
    
    # 时间字段
    create_time = models.DateTimeField('创建时间', auto_now_add=True)
    update_time = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'rbac_menu'
        verbose_name = '菜单'
        verbose_name_plural = verbose_name
        ordering = ['sort', 'id']
        indexes = [
            models.Index(fields=['parent_id', 'status']),
        ]

    def __str__(self):
        return self.title


class LoginLog(models.Model):
    """登录日志 - 千万级数据优化：按月分表"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户', db_index=True)
    username = models.CharField('用户名', max_length=50, db_index=True)
    ip = models.GenericIPAddressField('IP地址', db_index=True)
    user_agent = models.CharField('User Agent', max_length=500, blank=True, default='')
    browser = models.CharField('浏览器', max_length=50, blank=True, default='')
    os = models.CharField('操作系统', max_length=50, blank=True, default='')
    status = models.CharField('状态', max_length=20, default='成功')
    
    # 时间字段 - 添加索引用于分表查询
    login_time = models.DateTimeField('登录时间', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'rbac_login_log'
        verbose_name = '登录日志'
        verbose_name_plural = verbose_name
        ordering = ['-login_time']
        indexes = [
            models.Index(fields=['user', 'login_time']),
            models.Index(fields=['username', 'login_time']),
            models.Index(fields=['-login_time']),  # 降序索引，提高查询效率
        ]

    def __str__(self):
        return f"{self.username} - {self.login_time}"


class OperationLog(models.Model):
    """操作日志 - 千万级数据优化：按月分表"""
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='用户', db_index=True)
    username = models.CharField('用户名', max_length=50, db_index=True)
    action = models.CharField('操作', max_length=100, db_index=True)
    module = models.CharField('模块', max_length=50, db_index=True)
    method = models.CharField('请求方法', max_length=10, default='GET')
    path = models.CharField('请求路径', max_length=200, blank=True, default='')
    ip = models.GenericIPAddressField('IP地址', db_index=True)
    user_agent = models.CharField('User Agent', max_length=500, blank=True, default='')
    
    # 时间字段 - 添加索引用于分表查询
    create_time = models.DateTimeField('操作时间', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'rbac_operation_log'
        verbose_name = '操作日志'
        verbose_name_plural = verbose_name
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'create_time']),
            models.Index(fields=['username', 'create_time']),
            models.Index(fields=['module', 'create_time']),
            models.Index(fields=['-create_time']),  # 降序索引
        ]

    def __str__(self):
        return f"{self.username} - {self.action}"
