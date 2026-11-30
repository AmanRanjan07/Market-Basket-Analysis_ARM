import React from 'react';

export const BrandLogo = ({ size = 40, showWordmark = false, dark = false, className = '' }) => (
  <div className={`inline-flex items-center gap-2.5 ${className}`}>
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className="flex-shrink-0"
    >
      <rect width="40" height="40" rx="11" fill={dark ? '#1B4D3E' : '#10271F'} />
      {/* Structured market basket silhouette */}
      <path
        d="M9.5 17.5H30.5L27.8 29.2C27.5 30.3 26.5 31 25.4 31H14.6C13.5 31 12.5 30.3 12.2 29.2L9.5 17.5Z"
        stroke="#A3E635"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <path
        d="M14.5 17.5L19.4 10.2C19.7 9.8 20.3 9.8 20.6 10.2L25.5 17.5"
        stroke="#FFFFFF"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Connected intelligence pairing nodes */}
      <path d="M16 24.5L20 21.8L24 24.5" stroke="#FFFFFF" strokeWidth="1.3" strokeOpacity="0.65" strokeLinecap="round" />
      <circle cx="16" cy="24.5" r="1.75" fill="#A3E635" />
      <circle cx="20" cy="21.8" r="1.85" fill="#FFFFFF" />
      <circle cx="24" cy="24.5" r="1.75" fill="#A3E635" />
    </svg>
    {showWordmark && (
      <div className="leading-none">
        <span className={`text-xl font-extrabold tracking-tight block ${dark ? 'text-white' : 'text-charcoal'}`}>
          Basket<span className={dark ? 'text-limeaccent' : 'text-brand-600'}>IQ</span>
        </span>
        <span
          className={`text-[10px] uppercase tracking-[0.14em] font-semibold block mt-0.5 ${
            dark ? 'text-brand-200' : 'text-gray-600'
          }`}
        >
          Smarter Baskets
        </span>
      </div>
    )}
  </div>
);
