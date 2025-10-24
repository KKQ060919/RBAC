/**
 * RBAC后台管理系统配置文件
 * @Author: AI Assistant
 */

window.RBACConfig = {
  // 系统基本信息
  appName: 'RBAC管理系统',
  appVersion: '1.0.0',
  
  // 登录配置
  login: {
    // 演示账户
    demoAccounts: [
      { username: 'admin', password: '123456', role: 'super_admin', name: '超级管理员' },
      { username: 'manager', password: '123456', role: 'manager', name: '系统管理员' },
      { username: 'zhangsan', password: '123456', role: 'user', name: '张三' },
      { username: 'user', password: '123456', role: 'user', name: '普通用户' }
    ],
    // Token存储key
    tokenKey: 'rbac_token',
    // 登录过期时间(毫秒)
    expireTime: 24 * 60 * 60 * 1000
  },
  
  // API配置
  api: {
    baseUrl: './json/',
    timeout: 5000
  },
  
  // 菜单配置
  menu: {
    // 根据角色显示不同菜单
    roleMenus: {
      'super_admin': ['dashboard', 'user/list', 'role/list', 'permission/list', 'menu/list', 'profile/info', 'profile/password'],
      'manager': ['dashboard', 'user/list', 'role/list', 'profile/info', 'profile/password'],
      'user': ['dashboard', 'profile/info', 'profile/password']
    }
  },
  
  // 页面配置
  page: {
    // 默认主页
    defaultHome: 'dashboard',
    // 页面大小
    pageSize: 15,
    // 页面大小选项
    pageSizes: [10, 15, 20, 30, 50]
  }
};
