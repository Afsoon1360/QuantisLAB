import type { ReactNode } from 'react';

import { useAuth } from './AuthContext';
import { ForbiddenPage } from '../pages/errors/ErrorPages';

/**
 * Route-level capability gate (011 US2, A34).
 *
 * This is a usability guard, not the security boundary: the server still decides every
 * request, and a direct call to the API answers 403 on its own.
 */
export default function RequireCapability({
  capability,
  children,
}: {
  capability: string;
  children: ReactNode;
}) {
  const { user } = useAuth();

  if (!user || !user.capabilities.includes(capability)) {
    return <ForbiddenPage />;
  }
  return <>{children}</>;
}
