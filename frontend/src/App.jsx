import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { CheckCircle2, Info, AlertCircle, X } from 'lucide-react';
import { AuthProvider } from './context/AuthContext';
import { CartProvider, useCart } from './context/CartContext';
import { Navbar } from './components/Navbar';
import { Footer } from './components/Footer';
import { CartDrawer } from './components/CartDrawer';
import { AiAssistantDrawer } from './components/AiAssistantDrawer';
import { ProtectedRoute, AdminRoute } from './components/ProtectedRoute';

// Pages
import { ResearchHomePage } from './pages/ResearchHomePage';
import { ResearchMethodologyPage } from './pages/ResearchMethodologyPage';
import { ResearchResultsPage } from './pages/ResearchResultsPage';
import { HomePage } from './pages/HomePage';
import { CataloguePage } from './pages/CataloguePage';
import { ProductDetailPage } from './pages/ProductDetailPage';
import { CheckoutPage } from './pages/CheckoutPage';
import { OrderHistoryPage } from './pages/OrderHistoryPage';
import { ShoppingListsPage } from './pages/ShoppingListsPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ProfilePage } from './pages/ProfilePage';
import { NotFoundPage } from './pages/NotFoundPage';

const ToastBanner = () => {
  const { toast, dismissToast } = useCart();
  if (!toast) return null;

  const styles =
    toast.type === 'success'
      ? 'bg-brand-900 text-white border-brand-700'
      : toast.type === 'error'
      ? 'bg-red-900 text-white border-red-700'
      : 'bg-charcoal text-white border-gray-700';

  const Icon =
    toast.type === 'success' ? CheckCircle2 : toast.type === 'error' ? AlertCircle : Info;

  return (
    <div
      role="status"
      aria-live="polite"
      className={`fixed bottom-5 right-5 z-50 max-w-sm rounded-2xl border px-4 py-3 shadow-lg flex items-center gap-3 bq-fade-up ${styles}`}
    >
      <Icon className="w-4 h-4 text-limeaccent flex-shrink-0" />
      <span className="text-xs font-semibold leading-snug flex-1">{toast.message}</span>
      {toast.action?.to && (
        <Link
          to={toast.action.to}
          onClick={dismissToast}
          className="text-xs font-extrabold text-limeaccent hover:underline flex-shrink-0"
        >
          {toast.action.label}
        </Link>
      )}
      {toast.action?.onClick && (
        <button
          type="button"
          onClick={() => {
            toast.action.onClick();
            dismissToast();
          }}
          className="text-xs font-extrabold text-limeaccent hover:underline flex-shrink-0"
        >
          {toast.action.label}
        </button>
      )}
      <button
        type="button"
        onClick={dismissToast}
        aria-label="Dismiss notification"
        className="text-gray-300 hover:text-white p-0.5"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </div>
  );
};

const OfflineBanner = () => {
  const [offlineActive, setOfflineActive] = React.useState(
    typeof window !== 'undefined' && Boolean(window.__BASKETIQ_OFFLINE_SNAPSHOT__)
  );

  React.useEffect(() => {
    const handler = (e) => setOfflineActive(Boolean(e?.detail?.active));
    window.addEventListener('basketiq:offline-mode', handler);
    return () => window.removeEventListener('basketiq:offline-mode', handler);
  }, []);

  if (!offlineActive) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="bg-amber-950 text-amber-100 border-b border-amber-800 px-4 py-2 text-xs font-semibold flex items-center justify-center gap-2 text-center"
    >
      <AlertCircle className="w-4 h-4 text-amber-300 flex-shrink-0" />
      <span>
        Offline Projector Snapshot Mode (Backend Unavailable) — Viewing verified cached catalogue &amp; research data. Checkout &amp; live AI assistant require the local backend.
      </span>
    </div>
  );
};

const AppContent = () => {
  return (
    <div className="min-h-screen flex flex-col bg-ivory text-charcoal">
      <OfflineBanner />
      <Navbar />
      <main className="flex-1 max-w-[1440px] w-full mx-auto px-3 sm:px-6 lg:px-10 pt-6">
        <Routes>
          <Route path="/" element={<ResearchHomePage />} />
          <Route path="/shop" element={<HomePage />} />
          <Route path="/research" element={<ResearchMethodologyPage />} />
          <Route path="/results" element={<ResearchResultsPage />} />
          <Route path="/catalogue" element={<CataloguePage />} />
          <Route path="/products/:id" element={<ProductDetailPage />} />
          <Route
            path="/checkout"
            element={
              <ProtectedRoute>
                <CheckoutPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/orders"
            element={
              <ProtectedRoute>
                <OrderHistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/shopping-lists"
            element={
              <ProtectedRoute>
                <ShoppingListsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/analytics"
            element={
              <AdminRoute>
                <AdminDashboardPage />
              </AdminRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <AdminRoute>
                <AdminDashboardPage />
              </AdminRoute>
            }
          />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
      <Footer />
      <CartDrawer />
      <AiAssistantDrawer />
      <ToastBanner />
    </div>
  );
};

export const App = () => {
  return (
    <Router>
      <AuthProvider>
        <CartProvider>
          <AppContent />
        </CartProvider>
      </AuthProvider>
    </Router>
  );
};

export default App;
