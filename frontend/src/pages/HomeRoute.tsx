import { Navigate } from 'react-router-dom';

import { useAuth } from '../components/AuthContext';
import DashboardPage from './dashboard/DashboardPage';

/**
 * The home route: the laboratory roles land on the dashboard, the reception role
 * lands on the sample list because the dashboard needs `import.view` (025 US4).
 */
export default function HomeRoute() {
  const { user } = useAuth();
  if (!user?.capabilities.includes('import.view')) {
    return <Navigate to="/samples" replace />;
  }
  return <DashboardPage />;
}
