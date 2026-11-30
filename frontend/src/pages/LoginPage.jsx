import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Lock, Mail, ArrowRight, Eye, EyeOff, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { BrandLogo } from '../components/BrandLogo';

export const LoginPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const loggedIn = await login(email.trim(), password);
      const from = location.state?.from;
      const fromPath = from ? `${from.pathname || ''}${from.search || ''}` : null;
      if (fromPath && fromPath !== '/login') {
        navigate(fromPath, { replace: true });
      } else if (loggedIn?.role === 'ROLE_ADMIN') {
        navigate('/analytics', { replace: true });
      } else {
        navigate('/catalogue');
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Invalid email address or password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto py-10 px-4">
      <div className="bg-white rounded-3xl border border-slateborder shadow-card overflow-hidden grid grid-cols-1 md:grid-cols-12">
        {/* Brand Panel */}
        <div className="md:col-span-5 bg-brand-900 text-white p-8 flex flex-col justify-between space-y-6">
          <BrandLogo size={40} showWordmark dark />
          <div className="space-y-3">
            <h1 className="text-2xl font-black tracking-tight leading-tight">
              Welcome back to <span className="text-limeaccent">BasketIQ</span>
            </h1>
            <p className="text-xs text-brand-100 leading-relaxed">
              Sign in to access your persistent shopping basket, saved pantry lists, and verified order history.
            </p>
          </div>
          <div className="flex items-center gap-2 text-[11px] text-brand-200">
            <ShieldCheck className="w-4 h-4 text-limeaccent flex-shrink-0" />
            <span>Protected JWT session authentication</span>
          </div>
        </div>

        {/* Form Panel */}
        <div className="md:col-span-7 p-6 sm:p-10 space-y-5">
          <div>
            <h2 className="text-xl font-extrabold text-charcoal">Sign In</h2>
            <p className="text-xs text-gray-600 mt-0.5">Enter your account email and password</p>
          </div>

          {error && (
            <div role="alert" className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs font-semibold rounded-xl">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4 text-xs">
            <div>
              <label htmlFor="login-email" className="font-bold text-gray-700 block mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@example.com"
                  className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slateborder focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-600 bg-ivory focus:bg-white"
                  required
                />
                <Mail className="w-4 h-4 text-gray-500 absolute left-3 top-2.5" />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="font-bold text-gray-700 block mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full pl-9 pr-10 py-2.5 rounded-xl border border-slateborder focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-600 bg-ivory focus:bg-white"
                  required
                />
                <Lock className="w-4 h-4 text-gray-500 absolute left-3 top-2.5" />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-2.5 top-2 text-gray-500 hover:text-charcoal p-0.5"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-brand-900 hover:bg-brand-800 text-white rounded-xl font-bold text-xs flex items-center justify-center gap-1.5 transition-colors disabled:opacity-60"
            >
              {loading ? 'Signing in...' : 'Sign In'}
              <ArrowRight className="w-4 h-4 text-limeaccent" />
            </button>
          </form>

          <div className="pt-3 border-t border-gray-100 text-center">
            <p className="text-xs text-gray-600">
              New to BasketIQ?{' '}
              <Link to="/register" className="font-bold text-brand-700 hover:underline">
                Create a shopper account
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
