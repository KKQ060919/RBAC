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
        
        # 3. 创建权限
        permissions_data = [
            # 用户管理
            {'name': '用户管理', 'code': 'user:view', 'type': 'menu', 'parent_id': 0, 'sort': 1},
            {'name': '用户列表', 'code': 'user:list', 'type': 'menu', 'parent_id': 1, 'sort': 1},
            {'name': '新增用户', 'code': 'user:add', 'type': 'button', 'parent_id': 1, 'sort': 2},
            {'name': '编辑用户', 'code': 'user:edit', 'type': 'button', 'parent_id': 1, 'sort': 3},
            {'name': '删除用户', 'code': 'user:delete', 'type': 'button', 'parent_id': 1, 'sort': 4},
            
            # 角色管理
            {'name': '角色管理', 'code': 'role:view', 'type': 'menu', 'parent_id': 0, 'sort': 2},
            {'name': '角色列表', 'code': 'role:list', 'type': 'menu', 'parent_id': 6, 'sort': 1},
            {'name': '新增角色', 'code': 'role:add', 'type': 'button', 'parent_id': 6, 'sort': 2},
            {'name': '编辑角色', 'code': 'role:edit', 'type': 'button', 'parent_id': 6, 'sort': 3},
            {'name': '删除角色', 'code': 'role:delete', 'type': 'button', 'parent_id': 6, 'sort': 4},
            
            # 权限管理
            {'name': '权限管理', 'code': 'permission:view', 'type': 'menu', 'parent_id': 0, 'sort': 3},
            {'name': '权限列表', 'code': 'permission:list', 'type': 'menu', 'parent_id': 11, 'sort': 1},
            
            # 菜单管理
            {'name': '菜单管理', 'code': 'menu:view', 'type': 'menu', 'parent_id': 0, 'sort': 4},
            {'name': '菜单列表', 'code': 'menu:list', 'type': 'menu', 'parent_id': 13, 'sort': 1},

            # —— 新增：完善权限/菜单的按钮级权限（保持索引父ID引用不变，故放在末尾）——
            # 权限管理下的按钮
            {'name': '新增权限', 'code': 'permission:add', 'type': 'button', 'parent_id': 11, 'sort': 2},
            {'name': '编辑权限', 'code': 'permission:edit', 'type': 'button', 'parent_id': 11, 'sort': 3},
            {'name': '删除权限', 'code': 'permission:delete', 'type': 'button', 'parent_id': 11, 'sort': 4},

            # 菜单管理下的按钮
            {'name': '新增菜单', 'code': 'menu:add', 'type': 'button', 'parent_id': 13, 'sort': 2},
            {'name': '编辑菜单', 'code': 'menu:edit', 'type': 'button', 'parent_id': 13, 'sort': 3},
            {'name': '删除菜单', 'code': 'menu:delete', 'type': 'button', 'parent_id': 13, 'sort': 4},

            # 业务功能：快递柜
            {'name': '快递柜', 'code': 'locker:view', 'type': 'menu', 'parent_id': 0, 'sort': 10},
        ]
        
        perm_map = {}
        for i, perm_data in enumerate(permissions_data, 1):
            # 处理parent_id映射
            if perm_data['parent_id'] > 0:
                perm_data['parent_id'] = perm_map.get(perm_data['parent_id'], 0)
            
            perm, created = Permission.objects.get_or_create(
                code=perm_data['code'],
                defaults=perm_data
            )
            perm_map[i] = perm.id
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ 创建权限: {perm.name}'))
        
        # 4. 创建菜单
        menus_data = [
            {'title': '首页', 'icon': 'layui-icon-home', 'href': 'views/dashboard.html', 'parent_id': 0, 'sort': 1},
            {'title': '系统管理', 'icon': 'layui-icon-set', 'href': '', 'parent_id': 0, 'sort': 2},
            {'title': '用户管理', 'icon': 'layui-icon-user', 'href': 'views/user/list.html', 'parent_id': 2, 'sort': 1},
            {'title': '角色管理', 'icon': 'layui-icon-group', 'href': 'views/role/list.html', 'parent_id': 2, 'sort': 2},
            {'title': '权限管理', 'icon': 'layui-icon-vercode', 'href': 'views/permission/list.html', 'parent_id': 2, 'sort': 3},
            {'title': '菜单管理', 'icon': 'layui-icon-menu-fill', 'href': 'views/menu/list.html', 'parent_id': 2, 'sort': 4},

            # 业务功能：快递柜（顶级菜单）
            {'title': '快递柜', 'icon': 'layui-icon-auz', 'href': 'views/快递柜.html', 'permission_code': 'locker:view', 'parent_id': 0, 'sort': 3},
        ]
        
        menu_map = {}
        for i, menu_data in enumerate(menus_data, 1):
            # 处理parent_id映射
            if menu_data['parent_id'] > 0:
                menu_data['parent_id'] = menu_map.get(menu_data['parent_id'], 0)
            
            # 兼容新增字段 permission_code：如果存在同名菜单则更新其 permission_code/href/icon/sort
            menu, created = Menu.objects.get_or_create(title=menu_data['title'], defaults=menu_data)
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
        
        # 6. 为超级管理员用户分配角色
        admin_user = User.objects.get(username='admin')
        admin_user.roles.add(super_admin_role)
        self.stdout.write(self.style.SUCCESS(f'✓ 为超级管理员用户分配角色'))
        
        self.stdout.write(self.style.SUCCESS('\n数据初始化完成！'))
        self.stdout.write(self.style.WARNING('\n登录信息:'))
        self.stdout.write(self.style.WARNING('  用户名: admin'))
        self.stdout.write(self.style.WARNING('  密码: admin123'))

