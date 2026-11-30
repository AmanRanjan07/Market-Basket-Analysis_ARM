import React from 'react';
import { Navigate, Link } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="py-20 flex justify-center">
        <div className="w-9 h-9 border-4 border-brand-700 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
};

export const AdminRoute = ({ children }) => {
  const { user, loading, isAdmin } = useAuth();
  const wantsOffline =
    typeof window !== 'undefined' && window.location.search.includes('offline=1');
  const [offlineStatus, setOfflineStatus] = React.useState(
    wantsOffline ? 'checking' : 'idle'
  );

  React.useEffect(() => {
    if (loading || user || !wantsOffline) return;
    let active = true;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 3000);
    setOfflineStatus('checking');
    const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8081/api';
    fetch(`${apiBase}/categories`, { signal: controller.signal })
      .then(() => {
        // Backend is reachable — enforce normal admin login
        if (active) {
          window.__BASKETIQ_OFFLINE_ADMIN__ = false;
          setOfflineStatus('denied');
        }
      })
      .catch(() => {
        // Backend is genuinely unreachable and ?offline=1 requested
        if (active) {
          window.__BASKETIQ_OFFLINE_ADMIN__ = true;
          setOfflineStatus('allowed');
        }
      })
      .finally(() => clearTimeout(timer));
    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
      if (typeof window !== 'undefined') {
        window.__BASKETIQ_OFFLINE_ADMIN__ = false;
      }
    };
  }, [loading, user, wantsOffline]);

  // If backend reconnects while viewing offline presentation mode, immediately revoke access
  React.useEffect(() => {
    if (offlineStatus !== 'allowed') return;
    const onOfflineChange = (e) => {
      if (e?.detail?.reconnected || e?.detail?.active === false) {
        window.__BASKETIQ_OFFLINE_ADMIN__ = false;
        setOfflineStatus('denied');
      }
    };
    window.addEventListener('basketiq:offline-mode', onOfflineChange);
    return () => window.removeEventListener('basketiq:offline-mode', onOfflineChange);
  }, [offlineStatus]);

  if (loading || (!user && wantsOffline && offlineStatus === 'checking')) {
    return (
      <div className="py-20 flex justify-center">
        <div className="w-9 h-9 border-4 border-brand-700 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!user && offlineStatus === 'allowed') {
    return children;
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (!isAdmin) {
    return (
      <div className="max-w-lg mx-auto my-16 bg-white border border-gray-200 rounded-2xl p-8 text-center space-y-4 shadow-sm">
        <div className="w-12 h-12 rounded-xl bg-red-50 text-red-700 flex items-center justify-center mx-auto">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <h1 className="text-xl font-extrabold text-charcoal">Administrator Access Required</h1>
        <p className="text-sm text-gray-600">
          Your account does not have permission to view the BasketIQ administration and analytics console.
        </p>
        <Link
          to="/catalogue"
          className="inline-block px-5 py-2.5 bg-brand-900 text-white text-xs font-bold rounded-lg hover:bg-brand-800 transition-colors"
        >
          Return to Catalogue
        </Link>
      </div>
    );
  }

  return children;
};
