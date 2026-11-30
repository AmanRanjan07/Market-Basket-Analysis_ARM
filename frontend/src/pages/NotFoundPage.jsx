import React from 'react';
import { useNavigate } from 'react-router-dom';

export const NotFoundPage = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center px-4 py-16 text-center">
      <div className="inline-flex items-center justify-center w-24 h-24 rounded-full bg-emerald-50 text-emerald-600 mb-6">
        <span className="text-5xl font-black">404</span>
      </div>
      <h1 className="text-3xl font-extrabold text-gray-900 tracking-tight sm:text-4xl mb-3">
        Page Not Found
      </h1>
      <p className="max-w-md text-base text-gray-600 mb-8">
        The grocery shelf you are looking for doesn't exist or has been moved to a new aisle.
      </p>
      <div className="flex gap-4">
        <button
          onClick={() => navigate('/')}
          className="px-6 py-3 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded-lg shadow-sm transition"
        >
          Return to Home
        </button>
        <button
          onClick={() => navigate('/catalogue')}
          className="px-6 py-3 border border-gray-300 hover:bg-gray-50 text-gray-700 font-semibold rounded-lg transition"
        >
          Browse Catalogue
        </button>
      </div>
    </div>
  );
};

export default NotFoundPage;
