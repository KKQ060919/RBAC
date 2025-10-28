/**
 * RBAC API请求模块 - 对接Django后端
 * @Author: AI Assistant
 */

window.RBACAPI = {
  
  /**
   * 发送API请求
   * @param {Object} options 请求选项
   * @returns {Promise}
   */
  request: function(options) {
    var self = this;
    var config = window.RBACConfig.api;
    
    // 构建完整URL（容错，确保只有一个斜杠，且始终指向绝对路径）
    var url = options.url || '';
    if (!/^https?:\/\//i.test(url)) {
      var base = String(config.baseUrl || '/api/');
      // 允许用户把 baseUrl 写成 'api'、'/api' 或 '/api/'，都统一为以一个斜杠开头且以一个斜杠结尾
      if (!/^https?:\/\//i.test(base)) {
        // 仅在非http(s)前缀时处理为绝对路径，避免破坏完整URL
        base = '/' + base.replace(/^\/+/, '');
      }
      base = base.replace(/\/?$/, '/');
      url = base + String(url).replace(/^\//, '');
    }
    
    // 获取Token（允许显式跳过，比如登录接口）
    var token = options && options.skipAuth ? null : localStorage.getItem(RBACConfig.login.tokenKey);
    
    // 默认配置
    var ajaxOptions = {
      url: url,
      type: options.method || 'GET',
      timeout: config.timeout,
      headers: {},
      success: function(response) {
        // Django后端返回格式：{code: 0, msg: '', data: {}, count: 0}
        if (response.code === 0) {
          options.success && options.success(response);
        } else {
          // 登录失效
          if (response.code === 401 || response.code === 403) {
            self.handleUnauthorized();
          } else {
            options.error && options.error(response.msg || '请求失败');
          }
        }
      },
      error: function(xhr, status, error) {
        console.error('API请求失败:', xhr, status, error);
        
        // 优先展示后端返回的错误消息
        var respMsg = '';
        try {
          var json = xhr.responseJSON || (xhr.responseText ? JSON.parse(xhr.responseText) : null);
          if (json && (json.msg || json.detail)) {
            respMsg = json.msg || json.detail;
          }
        } catch(e) {}

        // 处理HTTP状态码
        if (xhr.status === 401) {
          self.handleUnauthorized();
        } else if (xhr.status === 403) {
          options.error && options.error(respMsg || '您没有权限访问，请联系管理员开通权限~');
        } else if (xhr.status === 404) {
          options.error && options.error(respMsg || '请求的资源不存在');
        } else if (xhr.status >= 500) {
          options.error && options.error(respMsg || '服务器错误，请稍后重试');
        } else if (xhr.status >= 400) {
          options.error && options.error(respMsg || '请求参数错误');
        } else {
          options.error && options.error(respMsg || '网络请求失败，请检查网络连接');
        }
      }
    };
    
    // 添加Token到请求头
    if (token) {
      ajaxOptions.headers['rbac_token'] = token;
      // 同时附带标准的 Authorization 头，兼容各类代理/后端读取方式
      ajaxOptions.headers['Authorization'] = 'Bearer ' + token;
    }
    
    // 添加请求数据
    if (options.data) {
      if (options.method === 'GET') {
        ajaxOptions.data = options.data;
      } else {
        ajaxOptions.contentType = 'application/json';
        ajaxOptions.data = JSON.stringify(options.data);
      }
    }
    
    // 发送请求
    return $.ajax(ajaxOptions);
  },
  
  /**
   * 处理未授权（登录失效）
   */
  handleUnauthorized: function() {
    localStorage.removeItem(RBACConfig.login.tokenKey);
    localStorage.removeItem('rbac_user');
    localStorage.removeItem('rbac_roles');
    localStorage.removeItem('rbac_permissions');
    
    if (window.layui && layui.layer) {
      layui.layer.msg('登录已过期，请重新登录', {icon: 2}, function() {
        window.location.href = '/login.html';
      });
    } else {
      alert('登录已过期，请重新登录');
      window.location.href = '/login.html';
    }
  },
  
  /**
   * 用户登录
   */
  login: function(username, password, success, error) {
    return this.request({
      url: 'auth/login/',
      method: 'POST',
      skipAuth: true, // 登录接口不携带旧Token，避免被后端JWT认证拦截
      data: {
        username: username,
        password: password
      },
      success: function(response) {
        // 保存Token和用户信息
        if (response.data && response.data.token) {
          localStorage.setItem(RBACConfig.login.tokenKey, response.data.token);
          localStorage.setItem('rbac_user', JSON.stringify(response.data.user || {}));
          localStorage.setItem('rbac_roles', JSON.stringify(response.data.roles || []));
          localStorage.setItem('rbac_permissions', JSON.stringify(response.data.permissions || []));
          // 后端未返回menus时，不覆盖已有缓存
          if (response.data.menus && Array.isArray(response.data.menus)) {
            localStorage.setItem('rbac_menus', JSON.stringify(response.data.menus));
          }
        }
        success && success(response);
      },
      error: error
    });
  },
  
  /**
   * 用户退出
   */
  logout: function(success, error) {
    return this.request({
      url: 'auth/logout/',
      method: 'POST',
      success: function(response) {
        // 清除本地数据
        localStorage.removeItem(RBACConfig.login.tokenKey);
        localStorage.removeItem('rbac_user');
        localStorage.removeItem('rbac_roles');
        localStorage.removeItem('rbac_permissions');
        localStorage.removeItem('rbac_menus');
        success && success(response);
      },
      error: error
    });
  },
  
  /**
   * 获取用户信息
   */
  getUserInfo: function(success, error) {
    return this.request({
      url: 'auth/info/',
      method: 'GET',
      success: function(response) {
        // 更新本地用户信息
        if (response.data) {
          localStorage.setItem('rbac_user', JSON.stringify(response.data.user || {}));
          localStorage.setItem('rbac_roles', JSON.stringify(response.data.roles || []));
          localStorage.setItem('rbac_permissions', JSON.stringify(response.data.permissions || []));
          // 仅当后端返回了菜单数组时才覆盖
          if (response.data.menus && Array.isArray(response.data.menus)) {
            localStorage.setItem('rbac_menus', JSON.stringify(response.data.menus));
          }
        }
        success && success(response);
      },
      error: error
    });
  },
  
  /**
   * 获取用户列表
   */
  getUserList: function(params, success, error) {
    return this.request({
      url: 'users/',
      method: 'GET',
      data: params,
      success: success,
      error: error
    });
  },
  
  /**
   * 获取用户详情
   */
  getUser: function(id, success, error) {
    return this.request({
      url: 'users/' + id + '/',
      method: 'GET',
      success: success,
      error: error
    });
  },
  
  /**
   * 创建用户
   */
  createUser: function(data, success, error) {
    return this.request({
      url: 'users/',
      method: 'POST',
      data: data,
      success: success,
      error: error
    });
  },
  
  /**
   * 更新用户
   */
  updateUser: function(id, data, success, error) {
    return this.request({
      url: 'users/' + id + '/',
      method: 'PATCH',
      data: data,
      success: success,
      error: error
    });
  },
  
  /**
   * 删除用户
   */
  deleteUser: function(id, success, error) {
    return this.request({
      url: 'users/' + id + '/',
      method: 'DELETE',
      success: success,
      error: error
    });
  },
  
  /**
   * 修改密码
   */
  changePassword: function(id, data, success, error) {
    return this.request({
      url: 'users/' + id + '/change_password/',
      method: 'POST',
      data: data,
      success: success,
      error: error
    });
  },
  
  /**
   * 重置密码
   */
  resetPassword: function(id, success, error) {
    return this.request({
      url: 'users/' + id + '/reset_password/',
      method: 'POST',
      success: success,
      error: error
    });
  },
  
  /**
   * 获取角色列表
   */
  getRoleList: function(params, success, error) {
    return this.request({
      url: 'roles/',
      method: 'GET',
      data: params,
      success: success,
      error: error
    });
  },
  
  /**
   * 获取角色详情
   */
  getRole: function(id, success, error) {
    return this.request({
      url: 'roles/' + id + '/',
      method: 'GET',
      success: success,
      error: error
    });
  },
  
  /**
   * 创建角色
   */
  createRole: function(data, success, error) {
    return this.request({
      url: 'roles/',
      method: 'POST',
      data: data,
      success: success,
      error: error
    });
  },
  
  /**
   * 更新角色
   */
  updateRole: function(id, data, success, error) {
    return this.request({
      url: 'roles/' + id + '/',
      method: 'PATCH',
      data: data,
      success: success,
      error: error
    });
  },
  
  /**
   * 删除角色
   */
  deleteRole: function(id, success, error) {
    return this.request({
      url: 'roles/' + id + '/',
      method: 'DELETE',
      success: success,
      error: error
    });
  },
  
  /**
   * 获取权限列表
   */
  getPermissionList: function(params, success, error) {
    return this.request({
      url: 'permissions/',
      method: 'GET',
      data: params,
      success: success,
      error: error
    });
  },
  
  /**
   * 获取权限树
   */
  getPermissionTree: function(success, error) {
    return this.request({
      url: 'permissions/tree/',
      method: 'GET',
      success: success,
      error: error
    });
  },
  
  /**
   * 获取菜单列表
   */
  getMenuList: function(params, success, error) {
    return this.request({
      url: 'menus/',
      method: 'GET',
      data: params,
      success: success,
      error: error
    });
  },

  /**
   * 新增菜单
   */
  createMenu: function(data, success, error) {
    return this.request({
      url: 'menus/',
      method: 'POST',
      data: data,
      success: success,
      error: error
    });
  },

  /**
   * 更新菜单
   */
  updateMenu: function(id, data, success, error) {
    return this.request({
      url: 'menus/' + id + '/',
      method: 'PATCH',
      data: data,
      success: success,
      error: error
    });
  },

  /**
   * 删除菜单
   */
  deleteMenu: function(id, success, error) {
    return this.request({
      url: 'menus/' + id + '/',
      method: 'DELETE',
      success: success,
      error: error
    });
  },
  
  /**
   * 获取菜单树
   */
  getMenuTree: function(success, error) {
    return this.request({
      url: 'menus/tree/',
      method: 'GET',
      success: success,
      error: error
    });
  },
  
  /**
   * 获取用户菜单
   */
  getUserMenus: function(success, error) {
    return this.request({
      url: 'menus/user_menus/',
      method: 'GET',
      success: function(response){
        // 兼容后端返回 data 为数组或 { menus: [] }
        var menus = Array.isArray(response.data)
          ? response.data
          : (response.data && Array.isArray(response.data.menus) ? response.data.menus : []);
        // 规范化为数组返回，便于上层统一处理
        response.data = menus;
        success && success(response);
      },
      error: error
    });
  },
  
  /**
   * 获取登录日志
   */
  getLoginLogs: function(params, success, error) {
    return this.request({
      url: 'login-logs/',
      method: 'GET',
      data: params,
      success: success,
      error: error
    });
  },
  
  /**
   * 获取操作日志
   */
  getOperationLogs: function(params, success, error) {
    return this.request({
      url: 'operation-logs/',
      method: 'GET',
      data: params,
      success: success,
      error: error
    });
  },
  
  /**
   * 获取仪表板统计数据
   */
  getDashboardStats: function(success, error) {
    return this.request({
      url: 'dashboard/stats/',
      method: 'GET',
      success: success,
      error: error
    });
  },

  /**
   * 创建权限
   */
  createPermission: function(data, success, error) {
    return this.request({
      url: 'permissions/',
      method: 'POST',
      data: data,
      success: success,
      error: error
    });
  },

  /**
   * 更新权限
   */
  updatePermission: function(id, data, success, error) {
    return this.request({
      url: 'permissions/' + id + '/',
      method: 'PATCH',
      data: data,
      success: success,
      error: error
    });
  },

  /**
   * 删除权限
   */
  deletePermission: function(id, success, error) {
    return this.request({
      url: 'permissions/' + id + '/',
      method: 'DELETE',
      success: success,
      error: error
    });
  },
  
  /**
   * 获取用户个人信息
   */
  getUserProfile: function(success, error) {
    return this.request({
      url: 'auth/profile/',
      method: 'GET',
      success: success,
      error: error
    });
  },
  
  /**
   * 更新用户个人信息
   */
  updateUserProfile: function(data, success, error) {
    return this.request({
      url: 'auth/profile/',
      method: 'PUT',
      data: data,
      success: success,
      error: error
    });
  },
  
  /**
   * 检查用户权限（动态权限码支持）
   */
  checkPermission: function(permissionCode, success, error) {
    return this.request({
      url: 'menus/check_permission/',
      method: 'POST',
      data: { permission_code: permissionCode },
      success: success,
      error: error
    });
  }
};

