import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, AuthResponse, Role, tokens, User } from "./api";

interface AuthState {
  user: User | null;
  ready: boolean;
  signIn: (email: string, password: string) => Promise<User>;
  signUp: (name: string, email: string, password: string, role: Role) => Promise<User>;
  demo: (role: Role) => Promise<User>;
  signOut: () => void;
  refreshUser: () => Promise<void>;
  setUser: (user: User) => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  const adopt = useCallback((response: AuthResponse) => {
    tokens.save(response.access_token, response.refresh_token);
    setUser(response.user);
    return response.user;
  }, []);

  const refreshUser = useCallback(async () => {
    if (!tokens.access()) {
      setUser(null);
      return;
    }
    try {
      setUser(await api.me());
    } catch {
      if (tokens.access()) tokens.markExpired();
      tokens.clear();
      setUser(null);
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    (async () => {
      await refreshUser();
      if (mounted) setReady(true);
    })();
    const onSignedOut = () => setUser(null);
    window.addEventListener("cc:signed-out", onSignedOut);
    return () => {
      mounted = false;
      window.removeEventListener("cc:signed-out", onSignedOut);
    };
  }, [refreshUser]);

  const value = useMemo<AuthState>(
    () => ({
      user,
      ready,
      signIn: async (email, password) => adopt(await api.login(email, password)),
      signUp: async (name, email, password, role) => adopt(await api.register(name, email, password, role)),
      demo: async (role) => adopt(await api.demo(role)),
      signOut: () => {
        tokens.clear();
        setUser(null);
      },
      refreshUser,
      setUser,
    }),
    [user, ready, adopt, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
