import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import {
  ensureCsrfToken,
  fetchCurrentUser,
  signIn as signInRequest,
  signOut as signOutRequest,
  type CurrentUser,
} from '../api/auth';
import { setUnauthorizedHandler } from '../api/client';

interface AuthValue {
  user: CurrentUser | null;
  /** True while the first session probe is still running. */
  loading: boolean;
  signIn: (username: string, password: string) => Promise<CurrentUser>;
  signOut: () => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthValue | null>(null);

/**
 * Holds the signed-in identity for the whole SPA (011 FR-004).
 *
 * The identity always comes from the server (`/api/accounts/me`); the shell and the menu
 * never invent a role. A 401 from any request clears it, so a session that expired in
 * another tab sends this tab to the sign-in page on its next call.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setUnauthorizedHandler(() => setUser(null));

    const probe = async () => {
      try {
        await ensureCsrfToken();
        const me = await fetchCurrentUser();
        if (!cancelled) {
          setUser(me);
        }
      } catch {
        // No session (or no server) is a normal state: the sign-in page is shown.
        if (!cancelled) {
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };
    void probe();

    return () => {
      cancelled = true;
      setUnauthorizedHandler(null);
    };
  }, []);

  const signIn = useCallback(async (username: string, password: string) => {
    const me = await signInRequest(username, password);
    setUser(me);
    return me;
  }, []);

  const signOut = useCallback(async () => {
    try {
      await signOutRequest();
    } finally {
      setUser(null);
    }
  }, []);

  const refresh = useCallback(async () => {
    const me = await fetchCurrentUser();
    setUser(me);
  }, []);

  const value = useMemo(
    () => ({ user, loading, signIn, signOut, refresh }),
    [user, loading, signIn, signOut, refresh],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (value === null) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return value;
}
