"""
初始化基础数据
"""
from django.core.management.base import BaseCommand
from rbac.models import User, Role, Permission, Menu


class Command(BaseCommand):
    help = '初始化RBAC基础数据'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('开始初始化数据...'))
        
        # 1. 创建超级管理员
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser(
                username='admin',
                password='admin123',
                name='超级管理员',
                email='admin@example.com',
                phone='13800138000'
            )
            self.stdout.write(self.style.SUCCESS(f'✓ 创建超级管理员: admin/admin123'))
        
        # 2. 创建角色
        roles_data = [
            {'name': '超级管理员', 'code': 'super_admin', 'description': '拥有所有权限'},
            {'name': '管理员', 'code': 'admin', 'description': '拥有大部分权限'},
            {'name': '普通用户', 'code': 'user', 'description': '普通用户权限'},
        ]
        
        for role_data in roles_data:
            role, created = Role.objects.get_or_create(
                code=role_data['code'],
                defaults=role_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ 创建角色: {role.name}'))
        
        # 3. 创建权限（改为通过 parent_code 关联，更稳健）
        permissions_data = [
            # 基础导航
            {'name': '仪表盘', 'code': 'dashboard:view', 'type': 'menu', 'parent_code': None, 'sort': 0},

            # 用户管理
            {'name': '用户管理', 'code': 'user:view', 'type': 'menu', 'parent_code': None, 'sort': 1},
            {'name': '用户列表', 'code': 'user:list', 'type': 'menu', 'parent_code': 'user:view', 'sort': 1},
            {'name': '新增用户', 'code': 'user:add', 'type': 'button', 'parent_code': 'user:view', 'sort': 2},
            {'name': '编辑用户', 'code': 'user:edit', 'type': 'button', 'parent_code': 'user:view', 'sort': 3},
            {'name': '删除用户', 'code': 'user:delete', 'type': 'button', 'parent_code': 'user:view', 'sort': 4},

            # 角色管理
            {'name': '角色管理', 'code': 'role:view', 'type': 'menu', 'parent_code': None, 'sort': 2},
            {'name': '角色列表', 'code': 'role:list', 'type': 'menu', 'parent_code': 'role:view', 'sort': 1},
            {'name': '新增角色', 'code': 'role:add', 'type': 'button', 'parent_code': 'role:view', 'sort': 2},
            {'name': '编辑角色', 'code': 'role:edit', 'type': 'button', 'parent_code': 'role:view', 'sort': 3},
            {'name': '删除角色', 'code': 'role:delete', 'type': 'button', 'parent_code': 'role:view', 'sort': 4},

            # 权限管理
            {'name': '权限管理', 'code': 'permission:view', 'type': 'menu', 'parent_code': None, 'sort': 3},
            {'name': '权限列表', 'code': 'permission:list', 'type': 'menu', 'parent_code': 'permission:view', 'sort': 1},
            {'name': '新增权限', 'code': 'permission:add', 'type': 'button', 'parent_code': 'permission:view', 'sort': 2},
            {'name': '编辑权限', 'code': 'permission:edit', 'type': 'button', 'parent_code': 'permission:view', 'sort': 3},
            {'name': '删除权限', 'code': 'permission:delete', 'type': 'button', 'parent_code': 'permission:view', 'sort': 4},

            # 菜单管理
            {'name': '菜单管理', 'code': 'menu:view', 'type': 'menu', 'parent_code': None, 'sort': 4},
            {'name': '菜单列表', 'code': 'menu:list', 'type': 'menu', 'parent_code': 'menu:view', 'sort': 1},
            {'name': '新增菜单', 'code': 'menu:add', 'type': 'button', 'parent_code': 'menu:view', 'sort': 2},
            {'name': '编辑菜单', 'code': 'menu:edit', 'type': 'button', 'parent_code': 'menu:view', 'sort': 3},
            {'name': '删除菜单', 'code': 'menu:delete', 'type': 'button', 'parent_code': 'menu:view', 'sort': 4},

            # 业务聚合权限与具体业务页
            {'name': '功能权限', 'code': 'gongneng', 'type': 'menu', 'parent_code': None, 'sort': 9},
            {'name': '快递柜', 'code': 'locker:view', 'type': 'menu', 'parent_code': 'gongneng', 'sort': 10},
            {'name': '美团', 'code': 'meituan:view', 'type': 'menu', 'parent_code': 'gongneng', 'sort': 11},
        ]

        # 先创建/同步权限的基本信息
        code_to_perm = {}
        for p in permissions_data:
            defaults = {
                'name': p['name'],
                'type': p['type'],
                'parent_id': 0,
                'sort': p.get('sort', 0),
                'status': 1,
            }
            perm, created = Permission.objects.get_or_create(code=p['code'], defaults=defaults)
            # 同步字段（避免历史数据不一致）
            dirty = False
            for k in ['name', 'type', 'sort', 'status']:
                v = defaults[k]
                if getattr(perm, k) != v:
                    setattr(perm, k, v)
                    dirty = True
            if dirty:
                perm.save(update_fields=['name', 'type', 'sort', 'status', 'update_time'])
            code_to_perm[p['code']] = perm
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ 创建权限: {perm.name}'))

        # 再建立父子关系
        for p in permissions_data:
            parent_code = p.get('parent_code')
            if parent_code:
                perm = code_to_perm[p['code']]
                parent = code_to_perm.get(parent_code)
                if parent and perm.parent_id != parent.id:
                    perm.parent_id = parent.id
                    perm.save(update_fields=['parent_id', 'update_time'])
                    self.stdout.write(self.style.SUCCESS(f'✓ 设置权限父子: {parent.code} → {perm.code}'))
        
        
        
        # 4. 创建菜单
        menus_data = [
            {'title': '首页', 'icon': 'layui-icon-home', 'href': 'views/dashboard.html', 'permission_code': 'dashboard:view', 'parent_id': 0, 'sort': 1},
            {'title': '系统管理', 'icon': 'layui-icon-set', 'href': '', 'parent_id': 0, 'sort': 2},
            # 功能目录，绑定通用权限码 gongneng（目录可独立控制显示）
            {'title': '功能', 'icon': 'layui-icon-user', 'href': '', 'permission_code': 'gongneng', 'parent_id': 0, 'sort': 3},

            # 系统管理下页面，按页面级权限码绑定
            {'title': '用户管理', 'icon': 'layui-icon-user', 'href': 'views/user/list.html', 'permission_code': 'user:list', 'parent_id': 2, 'sort': 1},
            {'title': '角色管理', 'icon': 'layui-icon-group', 'href': 'views/role/list.html', 'permission_code': 'role:list', 'parent_id': 2, 'sort': 2},
            {'title': '权限管理', 'icon': 'layui-icon-vercode', 'href': 'views/permission/list.html', 'permission_code': 'permission:list', 'parent_id': 2, 'sort': 3},
            {'title': '菜单管理', 'icon': 'layui-icon-menu-fill', 'href': 'views/menu/list.html', 'permission_code': 'menu:list', 'parent_id': 2, 'sort': 4},

            # 业务功能页：挂到“功能”目录下，使用页面自身权限码
            {'title': '快递柜', 'icon': 'layui-icon-auz', 'href': 'views/快递柜.html', 'permission_code': 'locker:view', 'parent_id': 3, 'sort': 1},
            {'title': '美团', 'icon': 'layui-icon-auz', 'href': 'views/美团.html', 'permission_code': 'meituan:view', 'parent_id': 3, 'sort': 2},
        ]
        
        menu_map = {}
        for i, menu_data in enumerate(menus_data, 1):
            # 处理parent_id映射
            if menu_data['parent_id'] > 0:
                menu_data['parent_id'] = menu_map.get(menu_data['parent_id'], 0)
            
            # 兼容新增字段 permission_code：按 (title, parent_id) 唯一定位，避免同名菜单在不同父级下冲突
            try:
                menu, created = Menu.objects.get_or_create(
                    title=menu_data['title'],
                    parent_id=menu_data['parent_id'],
                    defaults=menu_data,
                )
            except Menu.MultipleObjectsReturned:
                # 存在重复记录时，选择最早的一条并进行字段同步
                menu = Menu.objects.filter(
                    title=menu_data['title'],
                    parent_id=menu_data['parent_id'],
                ).order_by('id').first()
                created = False
            # 若已存在但需要同步字段，则进行更新
            dirty = False
            for k in ['icon', 'href', 'permission_code', 'parent_id', 'sort', 'status']:
                v = menu_data.get(k, getattr(menu, k))
                if getattr(menu, k) != v:
                    setattr(menu, k, v)
                    dirty = True
            if dirty:
                menu.save(update_fields=['icon', 'href', 'permission_code', 'parent_id', 'sort', 'status', 'update_time'])
            menu_map[i] = menu.id
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ 创建菜单: {menu.title}'))
        
        # 5. 为超级管理员角色分配所有权限
        super_admin_role = Role.objects.get(code='super_admin')
        all_permissions = Permission.objects.all()
        super_admin_role.permissions.set(all_permissions)
        self.stdout.write(self.style.SUCCESS(f'✓ 为超级管理员角色分配所有权限'))
        
        # 6. 为管理员与普通用户角色分配基础权限（仪表盘 + 演示权限）
        try:
            gongneng_perm = Permission.objects.get(code='gongneng')
            dashboard_perm = Permission.objects.get(code='dashboard:view')
            admin_role = Role.objects.get(code='admin')
            user_role = Role.objects.get(code='user')
            admin_role.permissions.add(gongneng_perm, dashboard_perm)
            user_role.permissions.add(gongneng_perm, dashboard_perm)
            self.stdout.write(self.style.SUCCESS('✓ 为 admin/user 角色分配权限: gongneng, dashboard:view'))
        except Permission.DoesNotExist:
            self.stdout.write(self.style.WARNING('! 未找到权限 gongneng 或 dashboard:view'))

        # 7. 为超级管理员用户分配角色
        admin_user = User.objects.get(username='admin')
        admin_user.roles.add(super_admin_role)
        self.stdout.write(self.style.SUCCESS(f'✓ 为超级管理员用户分配角色'))

        # 8. 创建演示用户并绑定普通用户角色
        if not User.objects.filter(username='demo').exists():
            demo_user = User.objects.create_user(
                username='demo',
                password='demo123',
                name='演示用户',
                email='demo@example.com',
                phone='13800138001'
            )
            demo_user.roles.add(Role.objects.get(code='user'))
            self.stdout.write(self.style.SUCCESS('✓ 创建演示用户: demo/demo123 并绑定角色: 普通用户'))
        
        self.stdout.write(self.style.SUCCESS('\n数据初始化完成！'))
        self.stdout.write(self.style.WARNING('\n登录信息:'))
        self.stdout.write(self.style.WARNING('  用户名: admin'))
        self.stdout.write(self.style.WARNING('  密码: admin123'))
        self.stdout.write(self.style.WARNING('  演示用户: demo / demo123'))

