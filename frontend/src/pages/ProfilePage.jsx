import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Package, Bookmark, LogOut, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiClient } from '../api/client';

export const ProfilePage = () => {
  const { user, logout } = useAuth();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null);

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setMessage(null);

    if (newPassword !== confirmPassword) {
      setMessage({ type: 'error', text: 'New passwords do not match.' });
      return;
    }
    if (newPassword.length < 8) {
      setMessage({ type: 'error', text: 'New password must be at least 8 characters long.' });
      return;
    }

    setLoading(true);
    try {
      const res = await apiClient.put('/auth/password', {
        currentPassword,
        newPassword,
      });

      if (res.data.success) {
        setMessage({ type: 'success', text: 'Password updated successfully.' });
        setCurrentPassword('');
        setNewPassword('');
        setConfirmPassword('');
      } else {
        setMessage({ type: 'error', text: res.data.message || 'Failed to update password.' });
      }
    } catch (err) {
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Error updating password. Verify your current password.',
      });
    } finally {
      setLoading(false);
    }
  };

  if (!user) {
    return (
      <div className="max-w-4xl mx-auto py-16 text-center">
        <p className="text-gray-700 text-sm font-semibold">Please sign in to view your account.</p>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-16">
      <div className="border-b border-slateborder pb-4 flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-charcoal tracking-tight">My Account</h1>
          <p className="text-xs sm:text-sm text-gray-600 mt-1">
            Manage your BasketIQ credentials and jump to saved shopping activity
          </p>
        </div>
        <button
          type="button"
          onClick={logout}
          className="self-start sm:self-auto px-4 py-2 rounded-xl border border-slateborder bg-white hover:bg-red-50 hover:text-red-700 hover:border-red-200 text-xs font-bold text-charcoal inline-flex items-center gap-1.5 transition-colors"
        >
          <LogOut className="w-3.5 h-3.5" /> Sign Out
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Account Overview & Quick Navigation */}
        <div className="lg:col-span-5 space-y-6">
          <div className="bg-white rounded-3xl shadow-card border border-slateborder p-6 space-y-5">
            <div className="flex items-center gap-4">
              <div className="h-14 w-14 rounded-2xl bg-brand-900 text-limeaccent flex items-center justify-center font-black text-xl flex-shrink-0">
                {user.name ? user.name[0].toUpperCase() : 'U'}
              </div>
              <div className="min-w-0">
                <h2 className="text-lg font-extrabold text-charcoal truncate">{user.name}</h2>
                <p className="text-xs text-gray-600 truncate">{user.email}</p>
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 mt-1.5 text-[11px] font-bold rounded-full bg-brand-50 text-brand-800 border border-brand-200">
                  <ShieldCheck className="w-3 h-3" />
                  {user.role === 'ROLE_ADMIN' ? 'Administrator' : 'Verified Shopper'}
                </span>
              </div>
            </div>

            <div className="pt-4 border-t border-gray-100 grid grid-cols-1 gap-2.5 text-xs">
              <Link
                to="/orders"
                className="flex items-center justify-between p-3 rounded-xl bg-ivory hover:bg-brand-50 border border-slateborder font-bold text-charcoal transition-colors"
              >
                <span className="flex items-center gap-2">
                  <Package className="w-4 h-4 text-brand-700" /> Order History
                </span>
                <span className="text-brand-700">&rarr;</span>
              </Link>
              <Link
                to="/shopping-lists"
                className="flex items-center justify-between p-3 rounded-xl bg-ivory hover:bg-brand-50 border border-slateborder font-bold text-charcoal transition-colors"
              >
                <span className="flex items-center gap-2">
                  <Bookmark className="w-4 h-4 text-brand-700" /> Saved Shopping Lists
                </span>
                <span className="text-brand-700">&rarr;</span>
              </Link>
            </div>
          </div>
        </div>

        {/* Password Security Card */}
        <div className="lg:col-span-7 bg-white rounded-3xl shadow-card border border-slateborder p-6 sm:p-8 space-y-5">
          <div>
            <h2 className="text-base font-extrabold text-charcoal">Account Password</h2>
            <p className="text-xs text-gray-600 mt-0.5">Update your password using at least 8 characters.</p>
          </div>

          {message && (
            <div
              role="status"
              className={`p-3.5 rounded-xl text-xs font-semibold ${
                message.type === 'success'
                  ? 'bg-brand-50 text-brand-900 border border-brand-200'
                  : 'bg-red-50 text-red-800 border border-red-200'
              }`}
            >
              {message.text}
            </div>
          )}

          <form onSubmit={handlePasswordChange} className="space-y-4 max-w-md text-xs">
            <div>
              <label htmlFor="profile-curr-pass" className="block font-bold text-gray-700 mb-1.5">
                Current Password
              </label>
              <input
                id="profile-curr-pass"
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="w-full px-3.5 py-2.5 border border-slateborder rounded-xl bg-ivory focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
            </div>
            <div>
              <label htmlFor="profile-new-pass" className="block font-bold text-gray-700 mb-1.5">
                New Password (min. 8 characters)
              </label>
              <input
                id="profile-new-pass"
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full px-3.5 py-2.5 border border-slateborder rounded-xl bg-ivory focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
            </div>
            <div>
              <label htmlFor="profile-conf-pass" className="block font-bold text-gray-700 mb-1.5">
                Confirm New Password
              </label>
              <input
                id="profile-conf-pass"
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full px-3.5 py-2.5 border border-slateborder rounded-xl bg-ivory focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2.5 bg-brand-900 hover:bg-brand-800 text-white rounded-xl font-bold transition-colors disabled:opacity-50"
            >
              {loading ? 'Updating Password...' : 'Update Password'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default ProfilePage;
