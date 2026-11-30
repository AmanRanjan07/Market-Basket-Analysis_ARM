import React, { useState, useEffect, useCallback } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Filter,
  ArrowUpDown,
  Search,
  ChevronLeft,
  ChevronRight,
  SlidersHorizontal,
  X,
  RefreshCw,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { ProductCard } from '../components/ProductCard';

export const CataloguePage = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState(null);
  const [page, setPage] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [totalElements, setTotalElements] = useState(0);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const categoryParam = searchParams.get('categoryId') || '';
  const searchParam = searchParams.get('search') || '';

  const [selectedCategory, setSelectedCategory] = useState(categoryParam);
  const [searchKeyword, setSearchKeyword] = useState(searchParam);
  const [minPrice, setMinPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [inStockOnly, setInStockOnly] = useState(false);
  const [dietaryFilter, setDietaryFilter] = useState('');
  const [sortBy, setSortBy] = useState('id');
  const [sortDir, setSortDir] = useState('asc');

  useEffect(() => {
    apiClient
      .get('/categories')
      .then((res) => {
        if (res.data.success) setCategories(res.data.data || []);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    setSelectedCategory(categoryParam);
    setSearchKeyword(searchParam);
    setPage(0);
  }, [categoryParam, searchParam]);

  const fetchProducts = useCallback(
    async (targetPage = page) => {
      setLoading(true);
      setErrorMsg(null);
      try {
        const params = {
          page: targetPage,
          size: 24,
          sortBy,
          sortDir,
        };
        if (selectedCategory) params.categoryId = selectedCategory;
        if (searchKeyword.trim()) params.search = searchKeyword.trim();
        if (minPrice !== '') params.minPrice = minPrice;
        if (maxPrice !== '') params.maxPrice = maxPrice;

        const res = await apiClient.get('/products', { params });
        if (res.data.success && res.data.data) {
          setProducts(res.data.data.content || []);
          setTotalPages(res.data.data.totalPages || 0);
          setTotalElements(res.data.data.totalElements || 0);
        }
      } catch (err) {
        setErrorMsg(err.response?.data?.message || 'Unable to load products right now.');
      } finally {
        setLoading(false);
      }
    },
    [selectedCategory, searchKeyword, minPrice, maxPrice, sortBy, sortDir, page]
  );

  useEffect(() => {
    fetchProducts(page);
  }, [selectedCategory, sortBy, sortDir, page, fetchProducts]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(0);
    setMobileFiltersOpen(false);
    const next = new URLSearchParams();
    if (selectedCategory) next.set('categoryId', selectedCategory);
    if (searchKeyword.trim()) next.set('search', searchKeyword.trim());
    setSearchParams(next);
  };

  const clearFilters = () => {
    setSelectedCategory('');
    setSearchKeyword('');
    setMinPrice('');
    setMaxPrice('');
    setInStockOnly(false);
    setDietaryFilter('');
    setSortBy('id');
    setSortDir('asc');
    setPage(0);
    setSearchParams({});
  };

  const visibleProducts = products.filter((p) => {
    if (inStockOnly && (p.stockQuantity ?? 0) <= 0) return false;
    if (dietaryFilter && !(p.dietaryTags || '').toUpperCase().includes(dietaryFilter)) return false;
    return true;
  });

  const activeCategoryObj = categories.find((c) => String(c.id) === String(selectedCategory));
  const activeFilterCount =
    (selectedCategory ? 1 : 0) +
    (searchKeyword.trim() ? 1 : 0) +
    (minPrice || maxPrice ? 1 : 0) +
    (inStockOnly ? 1 : 0) +
    (dietaryFilter ? 1 : 0);

  const filterPanelBody = (
    <div className="space-y-5">
      <div className="flex items-center justify-between pb-3 border-b border-gray-100">
        <span className="text-sm font-extrabold text-charcoal flex items-center gap-2">
          <Filter className="w-4 h-4 text-brand-700" /> Refine Catalogue
        </span>
        {activeFilterCount > 0 && (
          <button
            type="button"
            onClick={clearFilters}
            className="text-xs text-brand-700 hover:underline font-bold"
          >
            Reset ({activeFilterCount})
          </button>
        )}
      </div>

      {/* Keyword Filter */}
      <form onSubmit={handleSearchSubmit}>
        <label htmlFor="catalogue-search" className="text-xs font-bold text-gray-700 block mb-1.5">
          Search Keyword
        </label>
        <div className="relative">
          <input
            id="catalogue-search"
            type="search"
            placeholder="Product or brand..."
            value={searchKeyword}
            onChange={(e) => setSearchKeyword(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-xs rounded-xl border border-slateborder focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          />
          <Search className="w-3.5 h-3.5 text-gray-500 absolute left-3 top-2.5" />
        </div>
      </form>

      {/* Aisles */}
      <div>
        <span className="text-xs font-bold text-gray-700 block mb-2">Supermarket Aisles</span>
        <div className="space-y-1">
          <button
            type="button"
            onClick={() => {
              setSelectedCategory('');
              setPage(0);
              setMobileFiltersOpen(false);
            }}
            className={`w-full text-left px-3 py-2 rounded-xl text-xs font-semibold transition-colors ${
              selectedCategory === ''
                ? 'bg-brand-900 text-white font-bold'
                : 'text-gray-700 hover:bg-ivory'
            }`}
          >
            All Aisles
          </button>
          {categories.map((c) => (
            <button
              type="button"
              key={c.id}
              onClick={() => {
                setSelectedCategory(String(c.id));
                setPage(0);
                setMobileFiltersOpen(false);
              }}
              className={`w-full text-left px-3 py-2 rounded-xl text-xs font-semibold transition-colors ${
                String(selectedCategory) === String(c.id)
                  ? 'bg-brand-900 text-white font-bold'
                  : 'text-gray-700 hover:bg-ivory'
              }`}
            >
              {c.name}
            </button>
          ))}
        </div>
      </div>

      {/* Price Range */}
      <div>
        <span className="text-xs font-bold text-gray-700 block mb-2">Price Range (₹)</span>
        <div className="flex items-center gap-2">
          <input
            type="number"
            aria-label="Minimum price in INR"
            placeholder="Min"
            value={minPrice}
            onChange={(e) => setMinPrice(e.target.value)}
            className="w-full px-2.5 py-2 text-xs rounded-xl border border-slateborder bg-ivory"
          />
          <span className="text-gray-400">–</span>
          <input
            type="number"
            aria-label="Maximum price in INR"
            placeholder="Max"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            className="w-full px-2.5 py-2 text-xs rounded-xl border border-slateborder bg-ivory"
          />
        </div>
        <button
          type="button"
          onClick={() => {
            setPage(0);
            setMobileFiltersOpen(false);
            fetchProducts(0);
          }}
          className="mt-2.5 w-full py-2 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800 transition-colors"
        >
          Apply Price Filter
        </button>
      </div>

      {/* Availability & Dietary Preferences */}
      <div className="space-y-2.5 pt-2 border-t border-gray-100">
        <span className="text-xs font-bold text-gray-700 block">Availability &amp; Dietary</span>
        <label className="flex items-center gap-2 text-xs text-gray-700 cursor-pointer">
          <input
            type="checkbox"
            checked={inStockOnly}
            onChange={(e) => setInStockOnly(e.target.checked)}
            className="rounded border-gray-300 text-brand-700 focus:ring-brand-600"
          />
          <span>In-stock items only</span>
        </label>
        <select
          aria-label="Filter by dietary attribute"
          value={dietaryFilter}
          onChange={(e) => setDietaryFilter(e.target.value)}
          className="w-full px-2.5 py-2 text-xs rounded-xl border border-slateborder bg-ivory font-semibold text-charcoal"
        >
          <option value="">All Dietary / Household Types</option>
          <option value="VEGETARIAN">Vegetarian Food</option>
          <option value="GLUTEN_FREE">Gluten Free</option>
          <option value="NON_FOOD">Household &amp; Personal Care</option>
        </select>
      </div>
    </div>
  );

  return (
    <div className="space-y-6 pb-14">
      {/* Breadcrumbs */}
      <nav aria-label="Breadcrumb" className="text-xs text-gray-600 flex items-center gap-1.5 flex-wrap">
        <Link to="/" className="hover:text-brand-800 font-semibold">Home</Link>
        <span>/</span>
        <Link to="/catalogue" className="hover:text-brand-800 font-semibold">Catalogue</Link>
        {activeCategoryObj && (
          <>
            <span>/</span>
            <span className="text-charcoal font-bold">{activeCategoryObj.name}</span>
          </>
        )}
      </nav>

      {/* Header & Controls */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-slateborder pb-5">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-charcoal tracking-tight">
            {activeCategoryObj ? activeCategoryObj.name : 'Supermarket Catalogue'}
          </h1>
          <p className="text-xs sm:text-sm text-gray-600 mt-1 max-w-2xl">
            {activeCategoryObj?.description ||
              (totalElements > 0
                ? `Showing ${visibleProducts.length} items on this page (${totalElements} matching SKUs across the store)`
                : 'Explore Indian supermarket staples, snacks, dairy, beverages, oils, and daily home care')}
          </p>
        </div>

        <div className="flex items-center gap-2.5 self-start md:self-auto">
          {/* Mobile/Tablet Collapsible Filter Trigger */}
          <button
            type="button"
            onClick={() => setMobileFiltersOpen((v) => !v)}
            className="lg:hidden flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slateborder text-xs font-bold text-charcoal shadow-xs"
          >
            <SlidersHorizontal className="w-3.5 h-3.5 text-brand-700" />
            <span>Filters{activeFilterCount > 0 ? ` (${activeFilterCount})` : ''}</span>
          </button>

          <div className="flex items-center gap-2 bg-white px-3.5 py-2 rounded-xl border border-slateborder shadow-xs">
            <ArrowUpDown className="w-3.5 h-3.5 text-gray-500" />
            <select
              aria-label="Sort products"
              value={`${sortBy}-${sortDir}`}
              onChange={(e) => {
                const [by, dir] = e.target.value.split('-');
                setSortBy(by);
                setSortDir(dir);
                setPage(0);
              }}
              className="text-xs font-bold text-charcoal bg-transparent focus:outline-none cursor-pointer"
            >
              <option value="id-asc">Default Store Order</option>
              <option value="price-asc">Price: Low to High</option>
              <option value="price-desc">Price: High to Low</option>
              <option value="name-asc">Name: A to Z</option>
            </select>
          </div>
        </div>
      </div>

      {/* Mobile / Tablet Collapsible Filter Drawer Panel */}
      {mobileFiltersOpen && (
        <div className="lg:hidden bg-white p-5 rounded-2xl border border-slateborder shadow-card bq-fade-up">
          <div className="flex justify-end mb-2">
            <button
              type="button"
              onClick={() => setMobileFiltersOpen(false)}
              className="text-xs font-bold text-gray-500 inline-flex items-center gap-1"
            >
              <X className="w-4 h-4" /> Close
            </button>
          </div>
          {filterPanelBody}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-7 items-start">
        {/* Desktop Sidebar */}
        <aside className="hidden lg:block lg:col-span-3 bg-white p-5 rounded-2xl border border-slateborder shadow-card sticky top-24">
          {filterPanelBody}
        </aside>

        {/* Product Grid Section (valid non-nested landmark) */}
        <section className="lg:col-span-9 space-y-6" aria-label="Product Results">
          {loading ? (
            <div className="grid grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <div key={i} className="h-72 bg-white border border-slateborder rounded-2xl animate-pulse" />
              ))}
            </div>
          ) : errorMsg ? (
            <div className="py-16 text-center bg-white rounded-2xl border border-red-200 p-6 space-y-3">
              <p className="text-sm font-bold text-red-800">{errorMsg}</p>
              <button
                type="button"
                onClick={() => fetchProducts(page)}
                className="px-4 py-2 bg-brand-900 text-white rounded-xl text-xs font-bold inline-flex items-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Retry
              </button>
            </div>
          ) : visibleProducts.length === 0 ? (
            <div className="py-20 text-center bg-white rounded-2xl border border-slateborder p-6 space-y-2">
              <h2 className="text-base font-extrabold text-charcoal">No matching products found</h2>
              <p className="text-xs text-gray-600 max-w-md mx-auto">
                No supermarket items match your current filters. Try clearing keywords or adjusting your price range.
              </p>
              <button
                type="button"
                onClick={clearFilters}
                className="mt-3 px-4 py-2 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800"
              >
                Reset All Filters
              </button>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
                {visibleProducts.map((product, idx) => (
                  <ProductCard key={product.id} product={product} priority={idx < 3} />
                ))}
              </div>

              {totalPages > 1 && (
                <div className="flex items-center justify-between bg-white px-4 py-3 rounded-2xl border border-slateborder shadow-xs">
                  <button
                    type="button"
                    disabled={page === 0}
                    onClick={() => setPage((p) => Math.max(0, p - 1))}
                    className="flex items-center gap-1 px-3 py-1.5 rounded-xl border border-slateborder text-xs font-bold text-charcoal disabled:opacity-40 hover:bg-ivory"
                  >
                    <ChevronLeft className="w-4 h-4" /> Previous
                  </button>
                  <span className="text-xs font-bold text-gray-700">
                    Page {page + 1} of {totalPages}
                  </span>
                  <button
                    type="button"
                    disabled={page + 1 >= totalPages}
                    onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                    className="flex items-center gap-1 px-3 py-1.5 rounded-xl border border-slateborder text-xs font-bold text-charcoal disabled:opacity-40 hover:bg-ivory"
                  >
                    Next <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
};
