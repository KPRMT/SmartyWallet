// Lightweight fetch wrapper for the SmartyWallet API.
// - Injects the Bearer token from localStorage.
// - Parses {code, message} AppErrors and FastAPI {detail:[...]} validation errors
//   into thrown Error objects (with .code and .status attached).

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');

const TOKEN_KEY = 'sw_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  constructor(message, { code, status } = {}) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

function buildQuery(params) {
  if (!params) return '';
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') qs.append(k, v);
  });
  const s = qs.toString();
  return s ? `?${s}` : '';
}

function extractMessage(body, status) {
  if (!body) return `Request failed (${status})`;
  // AppError shape: {code, message}
  if (typeof body.message === 'string') return body.message;
  // FastAPI validation: {detail: [{loc, msg, type}, ...]} or {detail: "..."}
  if (body.detail) {
    if (typeof body.detail === 'string') return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail
        .map((d) => {
          const field = Array.isArray(d.loc) ? d.loc.slice(1).join('.') : '';
          return field ? `${field}: ${d.msg}` : d.msg;
        })
        .join('; ');
    }
  }
  return `Request failed (${status})`;
}

async function request(method, path, { body, params, auth = true } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (auth) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let res;
  try {
    res = await fetch(`${BASE_URL}${path}${buildQuery(params)}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    throw new ApiError('Network error: unable to reach the server.', { status: 0 });
  }

  let data = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!res.ok) {
    const message = typeof data === 'object' ? extractMessage(data, res.status) : data || `Request failed (${res.status})`;
    throw new ApiError(message, { code: data && data.code, status: res.status });
  }

  return data;
}

export const api = {
  get: (path, opts) => request('GET', path, opts),
  post: (path, body, opts) => request('POST', path, { ...opts, body }),
  put: (path, body, opts) => request('PUT', path, { ...opts, body }),
  del: (path, opts) => request('DELETE', path, opts),
};

// ------------------------- Endpoint helpers ------------------------------- //
export const AuthApi = {
  register: (payload) => api.post('/auth/register', payload, { auth: false }),
  login: (payload) => api.post('/auth/login', payload, { auth: false }),
  me: () => api.get('/auth/me'),
};

export const WalletApi = {
  list: () => api.get('/wallet'),
  balance: (merchant_group_id) => api.get('/wallet/balance', { params: { merchant_group_id } }),
  recharge: (payload) => api.post('/wallet/recharge', payload),
  spend: (payload) => api.post('/wallet/spend', payload),
  transactions: (params) => api.get('/wallet/transactions', { params }),
};

export const CatalogApi = {
  groups: () => api.get('/catalog/merchant-groups'),
  stores: (merchant_group_id) => api.get('/catalog/stores', { params: { merchant_group_id } }),
  items: (store_id) => api.get(`/catalog/stores/${store_id}/items`),
};

export const AdminApi = {
  listGroups: () => api.get('/admin/merchant-groups'),
  createGroup: (payload) => api.post('/admin/merchant-groups', payload),
  listStores: (merchant_group_id) => api.get('/admin/stores', { params: { merchant_group_id } }),
  createStore: (payload) => api.post('/admin/stores', payload),
  listRules: (params) => api.get('/admin/discount-rules', { params }),
  createRule: (payload) => api.post('/admin/discount-rules', payload),
  listWallets: (params) => api.get('/admin/wallets', { params }),
  adjustWallet: (payload) => api.post('/admin/wallet/adjust', payload),
  listTransactions: (params) => api.get('/admin/transactions', { params }),
};
