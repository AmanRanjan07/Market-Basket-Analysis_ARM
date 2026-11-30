import React, { useState, useEffect, useRef } from 'react';
import { Link, NavLink, useNavigate, useLocation, useSearchParams } from 'react-router-dom';
import {
  ShoppingBag,
  Search,
  Sparkles,
  User as UserIcon,
  LogOut,
  Bookmark,
  ShieldCheck,
  Menu,
  X,
  ChevronDown,
  Package,
  FlaskConical,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import { apiClient } from '../api/client';
import { BrandLogo } from './BrandLogo';
import { formatINR } from '../utils/currency';

export const Navbar = () => {
  const { user, logout, isAdmin } = useAuth();
  const { cart, setIsCartOpen, setIsAiOpen } = useCart();
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState(searchParams.get('search') || '');
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [activeSuggestIdx, setActiveSuggestIdx] = useState(-1);
  const [categories, setCategories] = useState([]);
  const [aislesOpen, setAislesOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const searchBoxRef = useRef(null);
  const aislesRef = useRef(null);

  // Keep search input synchronized with URL search parameter
  useEffect(() => {
    const urlSearch = searchParams.get('search') || '';
    setSearchQuery(urlSearch);
  }, [searchParams, location.pathname]);

  // Fetch 10 categories once for desktop quick-aisle dropdown
  useEffect(() => {
    let mounted = true;
    apiClient
      .get('/categories')
      .then((res) => {
        if (mounted && res.data?.success && Array.isArray(res.data.data)) {
          setCategories(res.data.data);
        }
      })
      .catch(() => {});
    return () => {
      mounted = false;
    };
  }, []);

  // Debounced catalogue product suggestions (never makes AI/semantic claims)
  useEffect(() => {
    const q = searchQuery.trim();
    if (q.length < 2) {
      setSuggestions([]);
      setActiveSuggestIdx(-1);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await apiClient.get('/products', { params: { search: q, page: 0, size: 5 } });
        if (res.data?.success && res.data?.data?.content) {
          setSuggestions(res.data.data.content);
        }
      } catch {
        setSuggestions([]);
      }
    }, 260);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  // Close popovers on outside click or Escape
  useEffect(() => {
    const onDocClick = (e) => {
      if (searchBoxRef.current && !searchBoxRef.current.contains(e.target)) {
        setShowSuggestions(false);
      }
      if (aislesRef.current && !aislesRef.current.contains(e.target)) {
        setAislesOpen(false);
      }
    };
    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        setShowSuggestions(false);
        setAislesOpen(false);
        setMobileMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', onDocClick);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onDocClick);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, []);

  const handleSearch = (e) => {
    e.preventDefault();
    setShowSuggestions(false);
    setMobileMenuOpen(false);
    const trimmed = searchQuery.trim();
    if (trimmed) {
      navigate(`/catalogue?search=${encodeURIComponent(trimmed)}`);
    } else {
      navigate('/catalogue');
    }
  };

  const handleSearchKeyDown = (e) => {
    if (!showSuggestions || suggestions.length === 0) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActiveSuggestIdx((prev) => (prev + 1) % suggestions.length);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActiveSuggestIdx((prev) => (prev <= 0 ? suggestions.length - 1 : prev - 1));
    } else if (e.key === 'Enter' && activeSuggestIdx >= 0 && suggestions[activeSuggestIdx]) {
      e.preventDefault();
      const target = suggestions[activeSuggestIdx];
      setShowSuggestions(false);
      navigate(`/products/${target.id}`);
    }
  };

  const navLinkClass = ({ isActive }) =>
    `text-xs lg:text-sm font-semibold px-2.5 py-1.5 rounded-lg transition-colors whitespace-nowrap ${
      isActive ? 'bg-brand-50 text-brand-800' : 'text-gray-700 hover:text-brand-800 hover:bg-gray-50'
    }`;

  const itemCount = cart?.totalItemCount || 0;
  const browseTotal = cart?.subtotal ?? 0;
  const isResearchRoute =
    location.pathname === '/' ||
    location.pathname === '/research' ||
    location.pathname === '/results';

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-xs border-b border-slateborder shadow-xs">
      <div className="max-w-[1440px] mx-auto px-3 sm:px-6 lg:px-10">
        <div className="flex items-center justify-between h-16 sm:h-[72px] gap-2 sm:gap-4 min-w-0">
          {/* Left: Brand & Context-Aware Primary Navigation */}
          <div className="flex items-center gap-3 lg:gap-5 flex-shrink-0">
            <Link to="/" className="flex items-center gap-2 focus-visible:rounded-xl" aria-label="BasketIQ Research Home">
              <BrandLogo size={36} showWordmark />
              {isResearchRoute && (
                <span className="hidden sm:inline-flex items-center px-2 py-0.5 rounded-md bg-brand-900 text-limeaccent text-[10px] font-extrabold uppercase tracking-wider">
                  Research
                </span>
              )}
            </Link>

            {isResearchRoute ? (
              <nav className="hidden lg:flex items-center gap-1" aria-label="Primary Research Navigation">
                <NavLink to="/" end className={navLinkClass}>
                  Overview
                </NavLink>
                <NavLink to="/research" className={navLinkClass}>
                  Methodology
                </NavLink>
                <Link
                  to="/analytics"
                  className="text-xs lg:text-sm font-semibold px-2.5 py-1.5 rounded-lg text-gray-700 hover:text-brand-800 hover:bg-gray-50 transition-colors whitespace-nowrap inline-flex items-center gap-1"
                >
                  <FlaskConical className="w-3.5 h-3.5 text-brand-700" />
                  Analytics Workspace
                </Link>
                <NavLink to="/results" className={navLinkClass}>
                  Results
                </NavLink>
              </nav>
            ) : (
              <nav className="hidden lg:flex items-center gap-1" aria-label="Primary Storefront Navigation">
                <NavLink to="/" end className={navLinkClass}>
                  Research
                </NavLink>
                <NavLink to="/shop" className={navLinkClass}>
                  Shop Home
                </NavLink>
                <div className="relative" ref={aislesRef}>
                  <button
                    type="button"
                    onClick={() => setAislesOpen((v) => !v)}
                    aria-expanded={aislesOpen}
                    className="flex items-center gap-1 text-sm font-semibold text-gray-800 hover:text-brand-800 hover:bg-gray-50 px-2.5 py-1.5 rounded-lg transition-colors"
                  >
                    <span>Aisles</span>
                    <ChevronDown className={`w-4 h-4 transition-transform ${aislesOpen ? 'rotate-180' : ''}`} />
                  </button>
                  {aislesOpen && categories.length > 0 && (
                    <div className="absolute left-0 top-full mt-2 w-72 bg-white rounded-2xl border border-slateborder shadow-lg p-2 z-50 grid grid-cols-1 gap-0.5">
                      {categories.map((cat) => (
                        <Link
                          key={cat.id}
                          to={`/catalogue?categoryId=${cat.id}`}
                          onClick={() => setAislesOpen(false)}
                          className="flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-brand-50 text-xs font-semibold text-charcoal transition-colors"
                        >
                          <img
                            src={cat.imageUrl || '/images/products/placeholder.svg'}
                            alt=""
                            width={24}
                            height={24}
                            className="w-6 h-6 rounded object-contain bg-ivory"
                          />
                          <span className="truncate">{cat.name}</span>
                        </Link>
                      ))}
                    </div>
                  )}
                </div>

                <NavLink to="/catalogue" className={navLinkClass}>
                  Catalogue
                </NavLink>
              </nav>
            )}
          </div>

          {/* Center: Debounced Search (Storefront routes only) */}
          {!isResearchRoute && (
          <div className="hidden md:block flex-1 max-w-lg lg:max-w-xl relative" ref={searchBoxRef}>
            <form onSubmit={handleSearch} role="search">
              <div className="relative">
                <input
                  type="search"
                  aria-label="Search retail catalogue"
                  placeholder="Search rice, atta, butter, tea, detergents..."
                  value={searchQuery}
                  onFocus={() => setShowSuggestions(true)}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    setShowSuggestions(true);
                  }}
                  onKeyDown={handleSearchKeyDown}
                  className="w-full pl-10 pr-16 py-2 rounded-xl border border-slateborder focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-600 text-sm bg-ivory focus:bg-white transition-colors"
                />
                <Search className="w-4 h-4 text-gray-500 absolute left-3.5 top-2.5 pointer-events-none" />
                {searchQuery && (
                  <button
                    type="button"
                    aria-label="Clear search query"
                    onClick={() => {
                      setSearchQuery('');
                      setSuggestions([]);
                      if (location.pathname === '/catalogue') navigate('/catalogue');
                    }}
                    className="absolute right-2.5 top-1.5 text-[11px] font-bold text-gray-500 hover:text-charcoal px-1.5 py-1 rounded"
                  >
                    Clear
                  </button>
                )}
              </div>
            </form>

            {showSuggestions && suggestions.length > 0 && (
              <div
                role="listbox"
                aria-label="Search suggestions"
                className="absolute left-0 right-0 top-full mt-1.5 bg-white rounded-2xl border border-slateborder shadow-lg overflow-hidden z-50"
              >
                {suggestions.map((item, idx) => (
                  <button
                    key={item.id}
                    type="button"
                    role="option"
                    aria-selected={idx === activeSuggestIdx}
                    onClick={() => {
                      setShowSuggestions(false);
                      navigate(`/products/${item.id}`);
                    }}
                    className={`w-full flex items-center justify-between gap-3 px-3.5 py-2.5 text-left transition-colors ${
                      idx === activeSuggestIdx ? 'bg-brand-50' : 'hover:bg-ivory'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <img
                        src={item.imageUrl || '/images/products/placeholder.svg'}
                        alt=""
                        width={36}
                        height={36}
                        className="w-9 h-9 rounded-lg object-contain bg-ivory border border-gray-100 flex-shrink-0"
                      />
                      <div className="min-w-0">
                        <p className="text-xs font-bold text-charcoal truncate">{item.name}</p>
                        <p className="text-[11px] text-gray-500 truncate">{item.category?.name}</p>
                      </div>
                    </div>
                    <span className="text-xs font-extrabold text-brand-900 flex-shrink-0">
                      {formatINR(item.price)}
                    </span>
                  </button>
                ))}
                <button
                  type="button"
                  onClick={handleSearch}
                  className="w-full px-3.5 py-2 text-left text-xs font-bold text-brand-700 bg-ivory border-t border-gray-100 hover:bg-brand-50"
                >
                  View all results for &ldquo;{searchQuery.trim()}&rdquo;
                </button>
              </div>
            )}
          </div>
          )}

          {/* Right Action Controls (compact on 390px and 768px to eliminate clipping/overflow) */}
          <div className="flex items-center gap-1 sm:gap-1.5 lg:gap-2.5 flex-shrink-0">
            {isResearchRoute ? (
              <Link
                to="/shop"
                className="flex items-center gap-1.5 px-3 lg:px-4 py-2 rounded-xl bg-limeaccent text-brand-900 font-extrabold text-xs hover:bg-limeaccent/90 transition-colors whitespace-nowrap"
              >
                <ShoppingBag className="w-3.5 h-3.5 flex-shrink-0" />
                <span><span className="hidden sm:inline">Launch </span>Supermarket</span>
              </Link>
            ) : (
              <button
                type="button"
                onClick={() => setIsAiOpen(true)}
                aria-label="Open BasketIQ Meal and Shopping Assistant"
                className="flex items-center gap-1.5 px-2.5 lg:px-3.5 py-2 rounded-xl bg-brand-900 text-white font-bold text-xs hover:bg-brand-800 transition-colors whitespace-nowrap"
              >
                <Sparkles className="w-3.5 h-3.5 text-limeaccent flex-shrink-0" />
                <span className="hidden lg:inline">Meal Assistant</span>
              </button>
            )}

            {user && (
              <Link
                to="/shopping-lists"
                className="hidden sm:flex p-2 rounded-xl text-gray-700 hover:text-brand-800 hover:bg-brand-50 transition-colors"
                title="Saved Shopping Lists"
                aria-label="Saved Shopping Lists"
              >
                <Bookmark className="w-4 h-4" />
              </Link>
            )}

            {isAdmin && (
              <Link
                to="/admin"
                className="hidden sm:flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-cream border border-slateborder text-brand-900 text-xs font-bold hover:bg-brand-50 transition-colors whitespace-nowrap"
              >
                <ShieldCheck className="w-3.5 h-3.5 text-brand-700" />
                <span className="hidden lg:inline">Admin</span>
              </Link>
            )}

            {/* Cart trigger displaying subtotal (item total before delivery) */}
            <button
              type="button"
              onClick={() => setIsCartOpen(true)}
              aria-label={`Open shopping basket (${itemCount} ${itemCount === 1 ? 'item' : 'items'})`}
              className="flex items-center gap-1.5 px-2.5 sm:px-3.5 py-2 rounded-xl border border-slateborder hover:border-brand-600 hover:bg-brand-50 text-charcoal transition-colors relative"
            >
              <div className="relative flex items-center">
                <ShoppingBag className="w-4 h-4 sm:w-5 sm:h-5 text-brand-800" />
                {itemCount > 0 && (
                  <span className="absolute -top-2 -right-2 bg-brand-900 text-limeaccent text-[10px] font-extrabold min-w-[18px] h-[18px] px-1 rounded-full flex items-center justify-center">
                    {itemCount}
                  </span>
                )}
              </div>
              <span className="text-xs font-extrabold text-charcoal hidden sm:inline whitespace-nowrap">
                {formatINR(browseTotal)}
              </span>
            </button>

            {user ? (
              <div className="hidden md:flex items-center gap-1">
                <Link to="/orders" className="text-xs font-semibold text-gray-700 hover:text-brand-800 px-2 py-1.5 rounded-lg hover:bg-gray-50 whitespace-nowrap">
                  Orders
                </Link>
                <Link
                  to="/profile"
                  className="flex items-center gap-1 text-xs font-bold text-charcoal hover:text-brand-800 px-2 py-1.5 rounded-lg hover:bg-gray-50 whitespace-nowrap"
                  aria-label="Account Profile"
                >
                  <UserIcon className="w-4 h-4 text-brand-600" />
                  <span>{user.name.split(' ')[0]}</span>
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  aria-label="Sign out"
                  title="Sign out"
                  className="p-2 rounded-lg text-gray-500 hover:text-red-700 hover:bg-red-50 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <div className="hidden sm:flex items-center gap-1.5">
                <Link
                  to="/login"
                  className="text-xs font-bold text-charcoal hover:text-brand-700 px-2.5 py-2 rounded-xl whitespace-nowrap"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="text-xs font-bold bg-brand-900 text-white px-3.5 py-2 rounded-xl hover:bg-brand-800 transition-colors whitespace-nowrap"
                >
                  Create Account
                </Link>
              </div>
            )}

            {/* Mobile menu toggle */}
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={mobileMenuOpen}
              className="md:hidden p-2 rounded-xl text-charcoal hover:bg-gray-100"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Search & Navigation Panel */}
        {mobileMenuOpen && (
          <div className="md:hidden pb-4 pt-3 border-t border-gray-100 space-y-3">
            <form onSubmit={handleSearch}>
              <div className="relative">
                <input
                  type="search"
                  aria-label="Search supermarket catalogue"
                  placeholder="Search staples, snacks, dairy..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 rounded-xl border border-slateborder text-sm bg-ivory"
                />
                <Search className="w-4 h-4 text-gray-500 absolute left-3 top-2.5" />
              </div>
            </form>

            <div className="grid grid-cols-2 gap-2 text-xs font-bold">
              <Link
                to="/"
                onClick={() => setMobileMenuOpen(false)}
                className="px-3 py-2.5 rounded-xl bg-brand-900 text-limeaccent"
              >
                Research Overview
              </Link>
              <Link
                to="/shop"
                onClick={() => setMobileMenuOpen(false)}
                className="px-3 py-2.5 rounded-xl bg-limeaccent text-brand-900"
              >
                Launch Supermarket
              </Link>
              <Link
                to="/research"
                onClick={() => setMobileMenuOpen(false)}
                className="px-3 py-2.5 rounded-xl bg-ivory text-charcoal hover:bg-brand-50"
              >
                Methodology
              </Link>
              <Link
                to="/results"
                onClick={() => setMobileMenuOpen(false)}
                className="px-3 py-2.5 rounded-xl bg-ivory text-charcoal hover:bg-brand-50"
              >
                Results
              </Link>
              <Link
                to="/catalogue"
                onClick={() => setMobileMenuOpen(false)}
                className="px-3 py-2.5 rounded-xl bg-ivory text-charcoal hover:bg-brand-50"
              >
                Browse Catalogue
              </Link>
              {user ? (
                <>
                  <Link
                    to="/shopping-lists"
                    onClick={() => setMobileMenuOpen(false)}
                    className="px-3 py-2.5 rounded-xl bg-ivory text-charcoal hover:bg-brand-50 flex items-center gap-1.5"
                  >
                    <Bookmark className="w-3.5 h-3.5 text-brand-700" /> Shopping Lists
                  </Link>
                  <Link
                    to="/orders"
                    onClick={() => setMobileMenuOpen(false)}
                    className="px-3 py-2.5 rounded-xl bg-ivory text-charcoal hover:bg-brand-50 flex items-center gap-1.5"
                  >
                    <Package className="w-3.5 h-3.5 text-brand-700" /> Orders
                  </Link>
                  <Link
                    to="/profile"
                    onClick={() => setMobileMenuOpen(false)}
                    className="px-3 py-2.5 rounded-xl bg-ivory text-charcoal hover:bg-brand-50 flex items-center gap-1.5"
                  >
                    <UserIcon className="w-3.5 h-3.5 text-brand-700" /> Profile
                  </Link>
                  {isAdmin && (
                    <Link
                      to="/admin"
                      onClick={() => setMobileMenuOpen(false)}
                      className="px-3 py-2.5 rounded-xl bg-brand-50 text-brand-900 col-span-2"
                    >
                      Admin &amp; Research Console
                    </Link>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      logout();
                    }}
                    className="px-3 py-2.5 rounded-xl bg-red-50 text-red-700 text-left col-span-2"
                  >
                    Sign Out ({user.name.split(' ')[0]})
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to="/login"
                    onClick={() => setMobileMenuOpen(false)}
                    className="px-3 py-2.5 rounded-xl bg-ivory text-charcoal text-center"
                  >
                    Sign In
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setMobileMenuOpen(false)}
                    className="px-3 py-2.5 rounded-xl bg-brand-900 text-white text-center col-span-2"
                  >
                    Create Account
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </header>
  );
};
