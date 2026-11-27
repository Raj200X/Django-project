// API client with session cookie & CSRF support
const API_BASE = '/api';

export async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
  const config = {
    headers: {},
    credentials: 'include', // send cookies for Django sessions
    ...options,
  };

  if (!(options.body instanceof FormData)) {
    config.headers['Content-Type'] = 'application/json';
    if (options.body && typeof options.body === 'object') {
      config.body = JSON.stringify(options.body);
    }
  }

  try {
    const res = await fetch(url, config);
    const contentType = res.headers.get('content-type');
    
    if (contentType && contentType.includes('application/json')) {
      const data = await res.json();
      if (!res.ok || !data.success) {
        let errorMsg = data.error;
        if ((!errorMsg || errorMsg === 'Registration failed' || errorMsg === 'Request failed') && data.details) {
          const firstKey = Object.keys(data.details)[0];
          if (firstKey && Array.isArray(data.details[firstKey]) && data.details[firstKey][0]?.message) {
            errorMsg = data.details[firstKey][0].message;
          } else if (typeof data.details === 'string') {
            errorMsg = data.details;
          }
        }
        throw new Error(errorMsg || 'Request failed');
      }
      return data.data;
    }

    if (!res.ok) {
      throw new Error(`HTTP Error ${res.status}`);
    }

    return res;
  } catch (err) {
    console.error(`API Error on ${url}:`, err);
    throw err;
  }
}

export const api = {
  // Auth
  getMe: () => request('/auth/me/'),
  login: (email, password) => request('/auth/login/', { method: 'POST', body: { email, password } }),
  register: (email, password, display_name) => request('/auth/register/', { method: 'POST', body: { email, password, display_name } }),
  logout: () => request('/auth/logout/', { method: 'POST' }),
  updateProfile: (data) => request('/auth/profile/', { method: 'POST', body: data }),
  verifySelf: () => request('/auth/verify-self/', { method: 'POST' }),

  // Dashboard
  getDashboard: () => request('/dashboard/'),

  // Capsules
  getCapsules: () => request('/capsules/'),
  createCapsule: (data) => request('/capsules/create/', { method: 'POST', body: data }),
  getCapsuleDetail: (id) => request(`/capsules/${id}/`),
  updateCapsule: (id, data) => request(`/capsules/${id}/update/`, { method: 'PATCH', body: data }),
  publishCapsule: (id) => request(`/capsules/${id}/publish/`, { method: 'POST' }),
  cancelCapsule: (id) => request(`/capsules/${id}/cancel/`, { method: 'POST' }),
  archiveCapsule: (id, archived = true) => request(`/capsules/${id}/archive/`, { method: 'POST', body: { archived } }),
  leaveCapsule: (id) => request(`/capsules/${id}/leave/`, { method: 'POST' }),

  // Invitations
  inviteMember: (capsuleId, email) => request(`/capsules/${capsuleId}/invite/`, { method: 'POST', body: { email } }),
  previewInvite: (token) => request(`/invitations/${token}/preview/`),
  acceptInvite: (token) => request(`/invitations/${token}/accept/`, { method: 'POST' }),
  declineInvite: (token) => request(`/invitations/${token}/decline/`, { method: 'POST' }),
  revokeInvite: (id) => request(`/invitations/${id}/revoke/`, { method: 'POST' }),

  // Contributions & Memories
  getContribution: (capsuleId) => request(`/capsules/${capsuleId}/contribution/`),
  saveContribution: (capsuleId, data) => request(`/capsules/${capsuleId}/contribution/`, { method: 'POST', body: data }),
  uploadAttachment: (capsuleId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request(`/capsules/${capsuleId}/attachments/`, { method: 'POST', body: formData });
  },
  deleteAttachment: (attachmentId) => request(`/attachments/${attachmentId}/delete/`, { method: 'POST' }),
  addPrediction: (capsuleId, data) => request(`/capsules/${capsuleId}/predictions/`, { method: 'POST', body: data }),
  deletePrediction: (predictionId) => request(`/predictions/${predictionId}/delete/`, { method: 'POST' }),
  getRevealContent: (capsuleId) => request(`/capsules/${capsuleId}/reveal/`),
  addReflection: (capsuleId, data) => request(`/capsules/${capsuleId}/reflections/`, { method: 'POST', body: data }),

  // Predictions & Timeline
  getPredictions: () => request('/predictions/'),
  getTimeline: () => request('/timeline/'),

  // Notifications
  getNotifications: () => request('/notifications/'),
  markNotificationRead: (id) => request(`/notifications/${id}/read/`, { method: 'POST' }),
  markAllNotificationsRead: () => request('/notifications/read-all/', { method: 'POST' }),
};
