import axios from 'axios';

const axiosClient = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Flag and queue to prevent multiple simultaneous refresh calls
let isRefreshing = false;
let failedQueue = [];

const processQueue = (error, token = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

// Request interceptor to attach tab-scoped JWT token from sessionStorage
axiosClient.interceptors.request.use(
  (config) => {
    const token = sessionStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor with seamless refresh-token rotation
axiosClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response && error.response.status === 401 && !originalRequest._retry) {
      const reqUrl = originalRequest.url || '';

      // Skip refresh for public auth endpoints to prevent loops
      const isPublicAuthEndpoint =
        reqUrl.includes('/auth/login') ||
        reqUrl.includes('/auth/register') ||
        reqUrl.includes('/auth/google') ||
        reqUrl.includes('/auth/forgot-password') ||
        reqUrl.includes('/auth/verify-otp') ||
        reqUrl.includes('/auth/reset-password') ||
        reqUrl.includes('/auth/refresh');

      if (!isPublicAuthEndpoint) {
        const storedRefreshToken = sessionStorage.getItem('refresh_token');

        if (storedRefreshToken) {
          if (isRefreshing) {
            // Queue request until refresh finishes
            return new Promise((resolve, reject) => {
              failedQueue.push({ resolve, reject });
            })
              .then((token) => {
                originalRequest.headers.Authorization = `Bearer ${token}`;
                return axiosClient(originalRequest);
              })
              .catch((err) => Promise.reject(err));
          }

          originalRequest._retry = true;
          isRefreshing = true;

          try {
            // Use bare axios to avoid interceptor recursion
            const res = await axios.post(
              '/api/auth/refresh',
              { refresh_token: storedRefreshToken },
              { headers: { 'Content-Type': 'application/json' } }
            );

            const { token: newAccessToken, refresh_token: newRefreshToken, user: updatedUser } = res.data;

            sessionStorage.setItem('token', newAccessToken);
            if (newRefreshToken) {
              sessionStorage.setItem('refresh_token', newRefreshToken);
            }
            if (updatedUser) {
              sessionStorage.setItem('user', JSON.stringify(updatedUser));
            }

            processQueue(null, newAccessToken);

            originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
            return axiosClient(originalRequest);
          } catch (refreshErr) {
            processQueue(refreshErr, null);
            sessionStorage.removeItem('token');
            sessionStorage.removeItem('refresh_token');
            sessionStorage.removeItem('user');
            sessionStorage.removeItem('session_id');

            const currentPath = window.location.pathname;
            const isPublicPath =
              currentPath === '/' ||
              currentPath === '/login' ||
              currentPath === '/register';

            if (!isPublicPath) {
              window.location.href = '/login?expired=true';
            }
            return Promise.reject(refreshErr);
          } finally {
            isRefreshing = false;
          }
        } else {
          // No refresh token available, terminate session safely
          sessionStorage.removeItem('token');
          sessionStorage.removeItem('user');
          sessionStorage.removeItem('session_id');

          const currentPath = window.location.pathname;
          const isPublicPath =
            currentPath === '/' ||
            currentPath === '/login' ||
            currentPath === '/register';

          if (!isPublicPath) {
            window.location.href = '/login?expired=true';
          }
        }
      }
    }
    return Promise.reject(error);
  }
);

export default axiosClient;
