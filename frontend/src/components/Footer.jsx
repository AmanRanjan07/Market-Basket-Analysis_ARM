import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldCheck, Layers, Sparkles, SlidersHorizontal } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import { BrandLogo } from './BrandLogo';

export const Footer = () => {
  const { user } = useAuth();
  const { setIsAiOpen } = useCart();

  return (
    <footer className="bg-brand-900 text-gray-200 pt-14 pb-10 mt-20 border-t border-brand-800">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-10 space-y-10">
        {/* Core Capabilities */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 pb-10 border-b border-brand-800">
          <div className="flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-brand-800 flex items-center justify-center text-limeaccent flex-shrink-0">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-white text-sm font-bold">Market Basket Analysis</h3>
              <p className="text-xs text-brand-200 mt-0.5 leading-relaxed">
                FP-Growth and ECLAT association-rule product discovery.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-brand-800 flex items-center justify-center text-limeaccent flex-shrink-0">
              <SlidersHorizontal className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-white text-sm font-bold">Multi-Factor BVS Ranking</h3>
              <p className="text-xs text-brand-200 mt-0.5 leading-relaxed">
                Balances rule reliability, shopper context, stability, and novelty.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-brand-800 flex items-center justify-center text-limeaccent flex-shrink-0">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-white text-sm font-bold">Catalogue Meal Assistant</h3>
              <p className="text-xs text-brand-200 mt-0.5 leading-relaxed">
                Ingredient matching grounded in verified store availability and INR prices.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-brand-800 flex items-center justify-center text-limeaccent flex-shrink-0">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-white text-sm font-bold">Protected Checkout</h3>
              <p className="text-xs text-brand-200 mt-0.5 leading-relaxed">
                Signature-verified Razorpay integration with role-based data privacy.
              </p>
            </div>
          </div>
        </div>

        {/* Navigation Links & Academic Positioning */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 pb-8 border-b border-brand-800 items-start">
          <div className="md:col-span-5 space-y-2.5">
            <BrandLogo size={36} showWordmark dark />
            <p className="text-xs text-brand-200 max-w-md leading-relaxed">
              BasketIQ is an intelligent Indian supermarket storefront and retail analytics demonstration platform
              built in Indian Rupees (INR). Seeded catalogue figures represent academic demonstration data.
            </p>
          </div>

          <div className="md:col-span-3 space-y-2 text-xs">
            <h4 className="text-white font-bold uppercase tracking-wider text-[11px]">Research &amp; Shop</h4>
            <ul className="space-y-1.5 text-brand-200">
              <li><Link to="/" className="hover:text-limeaccent transition-colors">Research Overview</Link></li>
              <li><Link to="/research" className="hover:text-limeaccent transition-colors">Methodology &amp; Datasets</Link></li>
              <li><Link to="/results" className="hover:text-limeaccent transition-colors">Experimental Results</Link></li>
              <li><Link to="/shop" className="hover:text-limeaccent transition-colors">Supermarket Demo</Link></li>
              <li><Link to="/catalogue" className="hover:text-limeaccent transition-colors">All Supermarket Products</Link></li>
              <li>
                <button
                  type="button"
                  onClick={() => setIsAiOpen(true)}
                  className="hover:text-limeaccent transition-colors text-left"
                >
                  Meal-to-Cart Assistant
                </button>
              </li>
            </ul>
          </div>

          <div className="md:col-span-4 space-y-2 text-xs">
            <h4 className="text-white font-bold uppercase tracking-wider text-[11px]">Account</h4>
            <ul className="space-y-1.5 text-brand-200">
              {user ? (
                <>
                  <li><Link to="/profile" className="hover:text-limeaccent transition-colors">My Profile</Link></li>
                  <li><Link to="/shopping-lists" className="hover:text-limeaccent transition-colors">Saved Shopping Lists</Link></li>
                  <li><Link to="/orders" className="hover:text-limeaccent transition-colors">Order History</Link></li>
                </>
              ) : (
                <>
                  <li><Link to="/login" className="hover:text-limeaccent transition-colors">Sign In</Link></li>
                  <li><Link to="/register" className="hover:text-limeaccent transition-colors">Create Shopper Account</Link></li>
                </>
              )}
            </ul>
          </div>
        </div>

        {/* Academic Attribution */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-brand-200">
          <span>Smarter baskets. Better decisions.</span>
          <span className="text-center">
            Market-Basket Analysis and Association-Rule Mining · KL University · CSE-1 · Batch 95 · DSCI-07
          </span>
        </div>
      </div>
    </footer>
  );
};
