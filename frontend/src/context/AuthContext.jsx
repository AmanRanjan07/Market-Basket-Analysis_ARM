import React, { createContext, useContext, useState, useEffect } from 'react';
import { apiClient } from '../api/client';

const AuthContext = createContext(undefined);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('smart_grocery_token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCurrentUser = async () => {
      const storedToken = localStorage.getItem('smart_grocery_token');
      if (!storedToken) {
        setLoading(false);
        return;
      }
      try {
        const res = await apiClient.get('/auth/me');
        if (res.data.success && res.data.data) {
          setUser(res.data.data);
        } else {
          logout();
        }
      } catch (err) {
        logout();
      } finally {
        setLoading(false);
      }
    };

    fetchCurrentUser();
  }, []);

  const login = async (email, password) => {
    const res = await apiClient.post('/auth/login', {
      email,
      password,
    });
    if (res.data.success && res.data.data) {
      const newToken = res.data.data.token;
      localStorage.setItem('smart_grocery_token', newToken);
      setToken(newToken);
      setUser(res.data.data.user);
      return res.data.data.user;
    }
    return null;
  };

  const register = async (name, email, password) => {
    const res = await apiClient.post('/auth/register', {
      name,
      email,
      password,
    });
    if (res.data.success && res.data.data) {
      const newToken = res.data.data.token;
      localStorage.setItem('smart_grocery_token', newToken);
      setToken(newToken);
      setUser(res.data.data.user);
      return res.data.data.user;
    }
    return null;
  };

  const googleLogin = async (credential) => {
    const res = await apiClient.post('/auth/google', {
      credential,
    });
    if (res.data.success && res.data.data) {
      const newToken = res.data.data.token;
      localStorage.setItem('smart_grocery_token', newToken);
      setToken(newToken);
      setUser(res.data.data.user);
      return res.data.data.user;
    }
    return null;
  };

  const logout = () => {
    localStorage.removeItem('smart_grocery_token');
    setToken(null);
    setUser(null);
  };

  const isAdmin = user?.role === 'ROLE_ADMIN';

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        login,
        register,
        googleLogin,
        logout,
        isAdmin,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
