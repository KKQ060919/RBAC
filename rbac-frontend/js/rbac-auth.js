/**
 * RBAC权限认证模块
 * @Author: AI Assistant
 */

window.RBACAuth = {
  
  // 检查是否已登录
  isLoggedIn: function() {
    var token = localStorage.getItem(RBACConfig.login.tokenKey);
    var user = this.getCurrentUser();
    return token && user;
  },
  
  // 获取当前登录用户信息
  getCurrentUser: function() {
    var userStr = localStorage.getItem('rbac_user');
    if (userStr) {
      try {
        return JSON.parse(userStr);
      } catch(e) {
        return null;
      }
    }
    return null;
  },
  
  // 获取用户角色
  getUserRole: function() {
    var user = this.getCurrentUser();
    return user ? user.role : null;
  },
  
  // 检查权限
  hasPermission: function(permissionCode) {
    var user = this.getCurrentUser();
    if (!user) return false;
    
    console.log('权限检查 - 用户:', user);
    console.log('权限检查 - 权限代码:', permissionCode);
    
    // 超级管理员拥有所有权限
    if (user.role === 'super_admin') {
      console.log('超级管理员，直接返回true');
      return true;
    }
    
    // 根据角色获取权限列表
    var rolePermissions = this.getRolePermissions(user.role);
    console.log('角色权限列表:', rolePermissions);
    var hasPermission = rolePermissions.includes(permissionCode);
    console.log('权限检查结果:', hasPermission);
    return hasPermission;
  },
  
  // 获取角色权限列表
  getRolePermissions: function(roleCode) {
    // 从模拟数据中获取角色权限
    if (!window.MockData) return [];
    
    var role = MockData.roles.find(function(r) {
      return r.code === roleCode;
    });
    
    if (!role) return [];
    
    // 获取权限代码列表
    var permissions = [];
    role.permissionIds.forEach(function(permId) {
      var permission = MockData.permissions.find(function(p) {
        return p.id === permId;
      });
      if (permission) {
        permissions.push(permission.code);
      }
    });
    
    return permissions;
  },
  
  // 获取用户菜单
  getUserMenus: function() {
    var user = this.getCurrentUser();
    if (!user) return [];
    
    if (!window.MockData) return [];
    
    // 获取角色对应的菜单权限
    var roleMenuCodes = RBACConfig.menu.roleMenus[user.role] || [];
    console.log('用户角色:', user.role);
    console.log('角色菜单权限:', roleMenuCodes);
    
    // 构建菜单树
    var menus = [];
    var allMenus = MockData.menus.filter(function(menu) {
      return menu.status === 1;
    });
    
    // 获取一级菜单
    var topMenus = allMenus.filter(function(menu) {
      return menu.parentId === 0;
    });
    
    topMenus.forEach(function(topMenu) {
      // 获取子菜单
      var children = allMenus.filter(function(menu) {
        return menu.parentId === topMenu.id;
      });
      
      // 检查是否有权限访问
      var hasPermission = false;
      if (topMenu.href && roleMenuCodes.includes(topMenu.href)) {
        hasPermission = true;
      }
      
      // 检查子菜单权限
      var validChildren = children.filter(function(child) {
        return child.href && roleMenuCodes.includes(child.href);
      });
      
      // 如果有权限或有有效子菜单，则显示
      if (hasPermission || validChildren.length > 0) {
        menus.push({
          id: topMenu.id,
          title: topMenu.title,
          icon: topMenu.icon,
          href: topMenu.href,
          children: validChildren.map(function(child) {
            return {
              id: child.id,
              title: child.title,
              icon: child.icon,
              href: child.href
            };
          })
        });
      }
    });
    
    return menus;
  },
  
  // 登出
  logout: function(callback) {
    localStorage.removeItem(RBACConfig.login.tokenKey);
    localStorage.removeItem('rbac_user');
    if (callback) callback();
  },
  
  // 跳转到登录页面
  redirectToLogin: function() {
    location.href = 'login.html';
  },
  
  // 检查页面访问权限
  checkPagePermission: function(page) {
    if (!this.isLoggedIn()) {
      this.redirectToLogin();
      return false;
    }
    
    var user = this.getCurrentUser();
    var roleMenus = RBACConfig.menu.roleMenus[user.role] || [];
    
    // 检查是否有访问该页面的权限
    var hasAccess = roleMenus.includes(page);
    
    // 允许访问dashboard和profile相关页面
    var isProfilePage = page.indexOf('profile/') === 0;
    if (!hasAccess && page !== 'dashboard' && !isProfilePage) {
      layui.layer && layui.layer.msg('您没有访问该页面的权限', {icon: 2});
      return false;
    }
    
    return true;
  }
};
