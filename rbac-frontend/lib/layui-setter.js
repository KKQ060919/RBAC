/*
 Minimal LayUI Admin setter for this demo so that lib/admin.js and lib/view.js work.
 Must be loaded after RBACConfig and before using modules that reference layui.setter.
*/
(function () {
  if (typeof window.layui === 'undefined') {
    window.layui = {};
  }
  var tokenKey = (window.RBACConfig && window.RBACConfig.login && window.RBACConfig.login.tokenKey) || 'rbac_token';

  window.layui.setter = {
    // container id used by admin.js/view.js
    container: 'LAY_app',
    MOD_NAME: 'admin',

    // view config for view.js
    views: 'views/',
    engine: '.html',
    entry: 'index',
    pageTabs: true,

    // local storage table name used by layui.data
    tableName: 'layuiAdmin',

    // request/response defaults used by view.req
    request: { tokenName: tokenKey },
    response: {
      statusName: 'code',
      statusCode: { ok: 0, logout: 1001 },
      msgName: 'msg'
    },

    // theme (kept simple)
    theme: {
      initColorIndex: 0,
      color: [
        { main: '#20222A', selected: '#009688', alias: 'default', logo: '#20222A', header: '#20222A' }
      ]
    },

    debug: false
  };
})();


