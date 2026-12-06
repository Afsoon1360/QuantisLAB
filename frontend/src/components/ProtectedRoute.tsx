import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { Spin, Typography } from 'antd';

import { useAuth } from './AuthContext';

/**
 * Gate for every signed-in route (011 FR-004).
 *
 * While the session is being probed a spinner is shown — never the protected page and
 * never a flash of the sign-in page. Without a session the user goes to sign-in with the
 * original path, so the return after signing in lands where it started.
 */
export default function ProtectedRoute() {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center' }}>
        <div style={{ textAlign: 'center' }}>
          <Spin size="large" />
          <div style={{ marginTop: 12 }}>
            <Typography.Text type="secondary">در حال بررسی نشست…</Typography.Text>
          </div>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    );
  }

  return <Outlet />;
}
