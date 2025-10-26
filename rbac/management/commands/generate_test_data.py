"""
生成模拟测试数据 - 支持千万级数据量
使用方法：
  python manage.py generate_test_data --users 1000000 --logs 10000000
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from rbac.models import User, Role, LoginLog, OperationLog
from faker import Faker
import random
from datetime import datetime, timedelta
import time

fake = Faker('zh_CN')


class Command(BaseCommand):
    help = '生成模拟测试数据（支持千万级）'

    def add_arguments(self, parser):
        parser.add_argument(
            '--users',
            type=int,
            default=10000,
            help='生成的用户数量（默认10000）'
        )
        parser.add_argument(
            '--logs',
            type=int,
            default=100000,
            help='生成的日志数量（默认100000）'
        )
        parser.add_argument(
            '--batch',
            type=int,
            default=1000,
            help='批量插入大小（默认1000）'
        )

    def handle(self, *args, **options):
        user_count = options['users']
        log_count = options['logs']
        batch_size = options['batch']
        
        self.stdout.write(self.style.SUCCESS(f'\n开始生成测试数据...'))
        self.stdout.write(self.style.WARNING(f'  用户数量: {user_count:,}'))
        self.stdout.write(self.style.WARNING(f'  日志数量: {log_count:,}'))
        self.stdout.write(self.style.WARNING(f'  批量大小: {batch_size:,}\n'))
        
        # 获取角色
        roles = list(Role.objects.all())
        if not roles:
            self.stdout.write(self.style.ERROR('请先运行 python manage.py init_data 初始化基础数据'))
            return
        
        # 1. 生成用户
        self.stdout.write(self.style.SUCCESS('1. 开始生成用户数据...'))
        start_time = time.time()
        
        users = []
        existing_count = User.objects.count()
        
        for i in range(user_count):
            username = f'user{existing_count + i + 1}'
            user = User(
                username=username,
                name=fake.name(),
                email=fake.email(),
                phone=fake.phone_number(),
                status=random.choice([0, 1]),
                is_staff=False,
                is_superuser=False,
            )
            user.set_password('123456')
            users.append(user)
            
            # 批量插入
            if len(users) >= batch_size:
                with transaction.atomic():
                    User.objects.bulk_create(users, batch_size=batch_size)
                users = []
                self.stdout.write(f'  已生成 {existing_count + i + 1:,} 个用户...')
        
        # 插入剩余用户
        if users:
            with transaction.atomic():
                User.objects.bulk_create(users, batch_size=batch_size)
        
        end_time = time.time()
        self.stdout.write(self.style.SUCCESS(
            f'✓ 用户数据生成完成！耗时: {end_time - start_time:.2f}秒\n'
        ))
        
        # 2. 为用户分配角色
        self.stdout.write(self.style.SUCCESS('2. 开始为用户分配角色...'))
        start_time = time.time()
        
        all_users = User.objects.filter(is_superuser=False)[:user_count]
        for i, user in enumerate(all_users, 1):
            # 随机分配1-2个角色
            user_roles = random.sample(roles, random.randint(1, min(2, len(roles))))
            user.roles.set(user_roles)
            
            if i % 1000 == 0:
                self.stdout.write(f'  已为 {i:,} 个用户分配角色...')
        
        end_time = time.time()
        self.stdout.write(self.style.SUCCESS(
            f'✓ 角色分配完成！耗时: {end_time - start_time:.2f}秒\n'
        ))
        
        # 3. 生成登录日志
        self.stdout.write(self.style.SUCCESS('3. 开始生成登录日志...'))
        start_time = time.time()
        
        user_list = list(User.objects.values_list('id', 'username')[:1000])  # 只用前1000个用户生成日志
        logs = []
        
        for i in range(log_count):
            user_id, username = random.choice(user_list)
            login_time = fake.date_time_between(start_date='-1y', end_date='now')
            
            log = LoginLog(
                user_id=user_id,
                username=username,
                ip=fake.ipv4(),
                user_agent=fake.user_agent(),
                browser=random.choice(['Chrome', 'Firefox', 'Safari', 'Edge']),
                os=random.choice(['Windows', 'macOS', 'Linux', 'Android', 'iOS']),
                status=random.choice(['成功', '成功', '成功', '失败']),  # 75%成功率
                login_time=login_time
            )
            logs.append(log)
            
            # 批量插入
            if len(logs) >= batch_size:
                with transaction.atomic():
                    LoginLog.objects.bulk_create(logs, batch_size=batch_size)
                logs = []
                self.stdout.write(f'  已生成 {i + 1:,} 条登录日志...')
        
        # 插入剩余日志
        if logs:
            with transaction.atomic():
                LoginLog.objects.bulk_create(logs, batch_size=batch_size)
        
        end_time = time.time()
        self.stdout.write(self.style.SUCCESS(
            f'✓ 登录日志生成完成！耗时: {end_time - start_time:.2f}秒\n'
        ))
        
        # 4. 生成操作日志
        self.stdout.write(self.style.SUCCESS('4. 开始生成操作日志...'))
        start_time = time.time()
        
        actions = ['创建用户', '更新用户', '删除用户', '创建角色', '更新角色', '删除角色']
        modules = ['用户管理', '角色管理', '权限管理', '菜单管理']
        methods = ['GET', 'POST', 'PUT', 'DELETE']
        
        logs = []
        for i in range(log_count):
            user_id, username = random.choice(user_list)
            create_time = fake.date_time_between(start_date='-1y', end_date='now')
            
            log = OperationLog(
                user_id=user_id,
                username=username,
                action=random.choice(actions),
                module=random.choice(modules),
                method=random.choice(methods),
                path=f'/api/{random.choice(["users", "roles", "permissions", "menus"])}/{random.randint(1, 1000)}/',
                ip=fake.ipv4(),
                user_agent=fake.user_agent(),
                create_time=create_time
            )
            logs.append(log)
            
            # 批量插入
            if len(logs) >= batch_size:
                with transaction.atomic():
                    OperationLog.objects.bulk_create(logs, batch_size=batch_size)
                logs = []
                self.stdout.write(f'  已生成 {i + 1:,} 条操作日志...')
        
        # 插入剩余日志
        if logs:
            with transaction.atomic():
                OperationLog.objects.bulk_create(logs, batch_size=batch_size)
        
        end_time = time.time()
        self.stdout.write(self.style.SUCCESS(
            f'✓ 操作日志生成完成！耗时: {end_time - start_time:.2f}秒\n'
        ))
        
        # 统计信息
        self.stdout.write(self.style.SUCCESS('\n数据生成完成！统计信息：'))
        self.stdout.write(f'  用户总数: {User.objects.count():,}')
        self.stdout.write(f'  角色总数: {Role.objects.count():,}')
        self.stdout.write(f'  登录日志: {LoginLog.objects.count():,}')
        self.stdout.write(f'  操作日志: {OperationLog.objects.count():,}')
        self.stdout.write(self.style.WARNING('\n所有用户密码统一为: 123456'))

