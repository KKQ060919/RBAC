/**
 * RBAC权限认证模块
 * @Author: AI Assistant
 */

window.RBACAuth = {
  
  // 检查是否已登录
  isLoggedIn: function() {
    var token = localStorage.getItem(RBACConfig.login.tokenKey);
    return !!token; // 仅以token为准，避免因用户信息尚未拉取而误判未登录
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
  
  // 获取用户角色（优先后端roles，再退化到旧字段role）
  getUserRole: function() {
    var user = this.getCurrentUser();
    if (!user) return null;
    try {
      var roles = JSON.parse(localStorage.getItem('rbac_roles') || '[]');
      if (roles && roles.length) {
        return roles[0].code || roles[0].name || roles[0];
      }
    } catch(e) {}
    return user.role || null;
  },
  
  // 检查权限（读取后端返回的权限）
  hasPermission: function(permissionCode) {
    var user = this.getCurrentUser();
    if (!user) return false;
    
    // 超级管理员直接放行
    if (user.is_superuser === true || user.is_superuser === 1) {
      return true;
    }

    try {
      var permissions = JSON.parse(localStorage.getItem('rbac_permissions') || '[]');
      if (Array.isArray(permissions)) {
        return permissions.some(function(p){ return (p && p.code) ? p.code === permissionCode : p === permissionCode; });
      }
    } catch(e) {}
    return false;
  },
  
  // 不再支持模拟数据角色权限
  getRolePermissions: function(roleCode) { return []; },
  
  // 获取用户菜单
  getUserMenus: function() {
    var user = this.getCurrentUser();
    if (!user) return [];
    
    // 读取后端已缓存的菜单
    try {
      var menus = JSON.parse(localStorage.getItem('rbac_menus') || '[]');
      if (Array.isArray(menus) && menus.length) return menus;
    } catch(e) {}
    return [];
  },

  // 更新本地缓存的当前用户
  updateCurrentUser: function(user){
    try { localStorage.setItem('rbac_user', JSON.stringify(user || {})); } catch(e) {}
  },
  
  // 登出
  logout: function(callback) {
    // 调用后端API退出登录
    if (window.RBACAPI) {
      RBACAPI.logout(
        function(response) {
          // 退出成功
          if (callback) callback();
        },
        function(errorMsg) {
          // 即使失败也清除本地数据
          localStorage.removeItem(RBACConfig.login.tokenKey);
          localStorage.removeItem('rbac_user');
          localStorage.removeItem('rbac_roles');
          localStorage.removeItem('rbac_permissions');
          localStorage.removeItem('rbac_menus');
          if (callback) callback();
        }
      );
    } else {
      // RBACAPI未加载，直接清除本地数据
      localStorage.removeItem(RBACConfig.login.tokenKey);
      localStorage.removeItem('rbac_user');
      localStorage.removeItem('rbac_roles');
      localStorage.removeItem('rbac_permissions');
      localStorage.removeItem('rbac_menus');
      if (callback) callback();
    }
  },
  
  // 跳转到登录页面
  redirectToLogin: function() {
    location.href = 'login.html';
  },
  
  // 检查页面访问权限（改为基于后端返回菜单）
  checkPagePermission: function(page) {
    if (!this.isLoggedIn()) {
      this.redirectToLogin();
      return false;
    }

    // 超级管理员直接放行
    var current = this.getCurrentUser();
    if (current && (current.is_superuser === true || current.is_superuser === 1)) {
      return true;
    }

    // 统一规范：将 views/*.html 规范为路由名，如 views/user/list.html -> user/list
    var normalize = function(p){
      if (!p) return '';
      p = String(p);
      // 兼容中文/URL编码路由（如 “快递柜” 被编码为 %E5%BF%AB%E9%80%92%E6%9F%9C）
      try { p = decodeURIComponent(p); } catch(e) {}
      // 去掉查询串和 hash 片段
      var qIdx = p.indexOf('?');
      if (qIdx >= 0) p = p.substring(0, qIdx);
      var hIdx = p.indexOf('#');
      if (hIdx >= 0) p = p.substring(0, hIdx);
      // 剥离前导/
      p = p.replace(/^\/+/, '');
      // 如果是 views/*.html 形式，提取中间路径
      var m = p.match(/^views\/(.+?)\.html$/);
      if (m && m[1]) return m[1];
      // 如果已是 user/list 或 dashboard 等，直接返回
      // 同时去掉末尾 .html
      return p.replace(/\.html$/, '');
    };
    var rawPage = page;
    page = normalize(page);

    try { console.log('[RBAC] checkPagePermission:', { raw: rawPage, page: page }); } catch(e){}

    // 允许 dashboard 和 profile/*
    if (page === 'dashboard' || page.indexOf('profile/') === 0) return true;

    // 动态：从本地菜单中解析当前页面所需的 permission_code 并校验
    try {
      var menus = JSON.parse(localStorage.getItem('rbac_menus') || '[]');
      var requiredCode = null;
      var allowed = false;
      var visit = function(list){
        for (var i = 0; i < list.length; i++) {
          var m = list[i];
          var href = normalize(m.href);
          if (href && href === page) {
            // 命中页面节点：若带有 permission_code 则按权限校验
            requiredCode = (m.permission_code || '').trim();
            if (requiredCode) {
              allowed = RBACAuth.hasPermission(requiredCode);
            } else {
              // 未配置权限码的纯页面（不建议）默认允许
              allowed = true;
            }
            return;
          }
          if (m.children && m.children.length) visit(m.children);
          if (allowed) return;
        }
      };
      visit(menus || []);
      try { console.log('[RBAC] menu-derived check:', { page: page, required: requiredCode, allowed: allowed }); } catch(e){}
      if (!allowed) {
        layui.layer && layui.layer.msg('您没有权限访问，请联系管理员开通权限~', {icon: 2});
      }
      return allowed;
    } catch(e) {
      return true; // 解析失败时放行，避免死循环
    }
  }
};
