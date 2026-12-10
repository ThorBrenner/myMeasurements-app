import { apiRequest, SESSION_EXPIRED_EVENT } from "@/lib/api";
import { CONSENT_VERSION } from "@/lib/consent";
import React, { createContext, useContext, useState, useEffect, ReactNode } from "react";

interface User {
  id: string;
  email: string;
  name: string;
  has_photo_consent: boolean;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => void;
  deleteAccount: (password: string) => Promise<void>;
  grantPhotoConsent: () => Promise<void>;
  withdrawPhotoConsent: () => Promise<void>;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const isAuthenticated = !!user;

  const saveUser = (data: User) => {
    setUser(data);
    localStorage.setItem("user", JSON.stringify(data));
  };

  useEffect(() => {
    window.addEventListener(SESSION_EXPIRED_EVENT, logout);
    if (localStorage.getItem("token")) {
      apiRequest<User>("/auth/me", { signal: AbortSignal.timeout(5000) })
        .then(saveUser)
        .catch((err) => {
          console.error("/auth/me error:", err);
          logout();
        })
        .finally(() => setIsLoading(false));
    } else {
      setIsLoading(false);
    }
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, logout);
  }, []);

  const login = async (email: string, password: string): Promise<void> => {
    setIsLoading(true);
    try {
      const { access_token } = await apiRequest<{ access_token: string }>("/auth/login", {
        method: "POST",
        json: { email, password },
        auth: false,
        signal: AbortSignal.timeout(5000),
        fallback: "Invalid credentials",
      });
      localStorage.setItem("token", access_token);
      saveUser(await apiRequest<User>("/auth/me", { signal: AbortSignal.timeout(5000) }));
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (email: string, password: string, name: string): Promise<void> => {
    setIsLoading(true);
    try {
      await apiRequest("/auth/register", {
        method: "POST",
        json: { email, password, name },
        auth: false,
        signal: AbortSignal.timeout(5000),
        fallback: "Registration failed",
      });
      await login(email, password);
    } finally {
      setIsLoading(false);
    }
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem("user");
    localStorage.removeItem("token");
  };

  /**
   * Permanently delete the account and its measurements, then sign out.
   * @param password - Current password, required by the API.
   * @throws Error when the API refuses the deletion.
   */
  const deleteAccount = async (password: string): Promise<void> => {
    await apiRequest("/auth/me", {
      method: "DELETE",
      json: { password },
      fallback: "Could not delete the account",
    });
    logout();
  };

  /** Record consent to the current text in `lib/consent.ts`. */
  const grantPhotoConsent = async (): Promise<void> => {
    saveUser(
      await apiRequest<User>("/auth/me/consent", {
        method: "POST",
        json: { version: CONSENT_VERSION },
      }),
    );
  };

  const withdrawPhotoConsent = async (): Promise<void> => {
    await apiRequest("/auth/me/consent", { method: "DELETE" });
    if (user) saveUser({ ...user, has_photo_consent: false });
  };

  const value = {
    user,
    isAuthenticated,
    login,
    register,
    logout,
    deleteAccount,
    grantPhotoConsent,
    withdrawPhotoConsent,
    isLoading,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};
