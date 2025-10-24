/**
 * RBAC系统模拟数据
 * @Author: AI Assistant
 */

window.MockData = {
  // 用户数据
  users: [
    {
      id: 1,
      username: 'admin',
      name: '超级管理员',
      email: 'admin@example.com',
      phone: '13800138000',
      avatar: 'css/res/template/portrait.png',
      status: 1,
      roleIds: [1],
      createTime: '2023-01-01 09:00:00',
      lastLogin: '2024-10-24 09:00:00'
    },
    {
      id: 2,
      username: 'manager',
      name: '系统管理员',
      email: 'manager@example.com',
      phone: '13800138001',
      avatar: 'css/res/template/portrait.png',
      status: 1,
      roleIds: [2],
      createTime: '2023-01-01 09:00:00',
      lastLogin: '2024-10-24 08:30:00'
    },
    {
      id: 3,
      username: 'zhangsan',
      name: '张三',
      email: 'zhangsan@example.com',
      phone: '13800138002',
      avatar: 'css/res/template/portrait.png',
      status: 1,
      roleIds: [3],
      createTime: '2023-02-01 10:00:00',
      lastLogin: '2024-10-24 08:00:00'
    },
    {
      id: 4,
      username: 'lisi',
      name: '李四',
      email: 'lisi@example.com',
      phone: '13800138003',
      avatar: 'css/res/template/portrait.png',
      status: 1,
      roleIds: [3],
      createTime: '2023-02-15 14:00:00',
      lastLogin: '2024-10-23 16:30:00'
    },
    {
      id: 5,
      username: 'wangwu',
      name: '王五',
      email: 'wangwu@example.com',
      phone: '13800138004',
      avatar: 'css/res/template/portrait.png',
      status: 0,
      roleIds: [3],
      createTime: '2023-03-01 11:00:00',
      lastLogin: '2024-10-20 09:15:00'
    }
  ],

  // 角色数据
  roles: [
    {
      id: 1,
      name: '超级管理员',
      code: 'super_admin',
      description: '系统最高权限角色，拥有所有功能权限',
      status: 1,
      permissionIds: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20],
      createTime: '2023-01-01 09:00:00'
    },
    {
      id: 2,
      name: '系统管理员',
      code: 'manager',
      description: '系统管理权限，可管理用户和角色',
      status: 1,
      permissionIds: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
      createTime: '2023-01-01 09:00:00'
    },
    {
      id: 3,
      name: '普通用户',
      code: 'user',
      description: '普通用户权限，只能查看基本信息',
      status: 1,
      permissionIds: [1, 2, 3],
      createTime: '2023-01-01 09:00:00'
    },
    {
      id: 4,
      name: '审核员',
      code: 'auditor',
      description: '审核相关权限',
      status: 1,
      permissionIds: [1, 2, 3, 4, 5],
      createTime: '2023-01-01 09:00:00'
    }
  ],

  // 权限数据
  permissions: [
    { id: 1, name: '查看仪表板', code: 'dashboard:view', type: 'menu', parentId: 0, sort: 1, status: 1 },
    { id: 2, name: '个人资料', code: 'profile:view', type: 'menu', parentId: 0, sort: 2, status: 1 },
    { id: 3, name: '修改个人资料', code: 'profile:edit', type: 'button', parentId: 2, sort: 1, status: 1 },
    
    { id: 4, name: '用户管理', code: 'user:manage', type: 'menu', parentId: 0, sort: 3, status: 1 },
    { id: 5, name: '查看用户列表', code: 'user:list', type: 'button', parentId: 4, sort: 1, status: 1 },
    { id: 6, name: '新增用户', code: 'user:add', type: 'button', parentId: 4, sort: 2, status: 1 },
    { id: 7, name: '编辑用户', code: 'user:edit', type: 'button', parentId: 4, sort: 3, status: 1 },
    { id: 8, name: '删除用户', code: 'user:delete', type: 'button', parentId: 4, sort: 4, status: 1 },
    
    { id: 9, name: '角色管理', code: 'role:manage', type: 'menu', parentId: 0, sort: 4, status: 1 },
    { id: 10, name: '查看角色列表', code: 'role:list', type: 'button', parentId: 9, sort: 1, status: 1 },
    { id: 11, name: '新增角色', code: 'role:add', type: 'button', parentId: 9, sort: 2, status: 1 },
    { id: 12, name: '编辑角色', code: 'role:edit', type: 'button', parentId: 9, sort: 3, status: 1 },
    { id: 13, name: '删除角色', code: 'role:delete', type: 'button', parentId: 9, sort: 4, status: 1 },
    
    { id: 14, name: '权限管理', code: 'permission:manage', type: 'menu', parentId: 0, sort: 5, status: 1 },
    { id: 15, name: '菜单管理', code: 'menu:manage', type: 'menu', parentId: 0, sort: 6, status: 1 }
  ],

  // 菜单数据
  menus: [
    {
      id: 1,
      title: '仪表板',
      icon: 'layui-icon-home',
      href: 'dashboard',
      parentId: 0,
      sort: 1,
      status: 1
    },
    {
      id: 2,
      title: '系统管理',
      icon: 'layui-icon-set',
      href: '',
      parentId: 0,
      sort: 2,
      status: 1
    },
    {
      id: 3,
      title: '用户管理',
      icon: 'layui-icon-user',
      href: 'user/list',
      parentId: 2,
      sort: 1,
      status: 1
    },
    {
      id: 4,
      title: '角色管理',
      icon: 'layui-icon-group',
      href: 'role/list',
      parentId: 2,
      sort: 2,
      status: 1
    },
    {
      id: 5,
      title: '权限管理',
      icon: 'layui-icon-auz',
      href: 'permission/list',
      parentId: 2,
      sort: 3,
      status: 1
    },
    {
      id: 6,
      title: '菜单管理',
      icon: 'layui-icon-menu-fill',
      href: 'menu/list',
      parentId: 2,
      sort: 4,
      status: 1
    },
    {
      id: 7,
      title: '个人中心',
      icon: 'layui-icon-user',
      href: '',
      parentId: 0,
      sort: 3,
      status: 1
    },
    {
      id: 8,
      title: '个人资料',
      icon: 'layui-icon-profile',
      href: 'profile/info',
      parentId: 7,
      sort: 1,
      status: 1
    },
    {
      id: 9,
      title: '修改密码',
      icon: 'layui-icon-password',
      href: 'profile/password',
      parentId: 7,
      sort: 2,
      status: 1
    }
  ],

  // 操作日志数据
  logs: [
    {
      id: 1,
      userId: 1,
      username: 'admin',
      action: '用户登录',
      module: '系统',
      ip: '192.168.1.100',
      userAgent: 'Mozilla/5.0...',
      createTime: '2024-10-24 09:00:00'
    },
    {
      id: 2,
      userId: 2,
      username: 'manager',
      action: '新增用户',
      module: '用户管理',
      ip: '192.168.1.101',
      userAgent: 'Mozilla/5.0...',
      createTime: '2024-10-24 08:30:00'
    }
  ]
};
