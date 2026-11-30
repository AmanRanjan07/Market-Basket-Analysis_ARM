import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Sparkles,
  ShoppingBasket,
  Layers,
  Clock,
  Compass,
  ChevronRight,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { ProductCard } from '../components/ProductCard';
import { RecommendationExplainPopover } from '../components/RecommendationExplainPopover';

const INTELLIGENCE_PILLARS = [
  {
    icon: ShoppingBasket,
    title: 'Complete Your Basket',
    body: 'Surfaces complementary items frequently paired with what is already in your cart.',
  },
  {
    icon: Layers,
    title: 'Association-Rule Grounded',
    body: 'Rankings stem from verified FP-Growth & ECLAT patterns across 7,620 simulated training orders.',
  },
  {
    icon: Compass,
    title: 'Balanced Product Discovery',
    body: 'Combines rule strength, freshness of discovery, and historical pattern stability.',
  },
  {
    icon: Clock,
    title: 'Context-Aware Timing',
    body: 'Incorporates shopping-period context when sufficient empirical evidence exists.',
  },
];

export const HomePage = () => {
  const { setIsAiOpen } = useCart();
  const { user } = useAuth();
  const [categories, setCategories] = useState([]);
  const [essentials, setEssentials] = useState([]);
  const [pairingsAnchor, setPairingsAnchor] = useState(null);
  const [pairings, setPairings] = useState([]);
  const [personalized, setPersonalized] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    const loadHomeData = async () => {
      setLoading(true);
      try {
        const [catRes, page0Res, page1Res] = await Promise.all([
          apiClient.get('/categories'),
          apiClient.get('/products?page=0&size=100&sortBy=id&sortDir=asc'),
          apiClient.get('/products?page=1&size=100&sortBy=id&sortDir=asc'),
        ]);

        const cats = catRes.data?.success ? catRes.data.data || [] : [];
        const allProds = [
          ...(page0Res.data?.success ? page0Res.data.data?.content || [] : []),
          ...(page1Res.data?.success ? page1Res.data.data?.content || [] : []),
        ];

        if (!mounted) return;
        setCategories(cats);

        // Pick 12 balanced essentials spanning ALL 10 supermarket aisles (3x4 desktop, 4x3 tablet, 6x2 mobile -> zero orphan row)
        const picked = [];
        const seenSkus = new Set();
        const allCategoriesOrder = [
          'staples-essentials',
          'dairy-breakfast',
          'beverages',
          'household-essentials',
          'fresh-produce',
          'snacks-packaged-foods',
          'cooking-oils-spices',
          'instant-ready-to-cook',
          'personal-care',
          'bakery-cereals',
        ];
        for (const slug of allCategoriesOrder) {
          const inCat = allProds.filter((p) => p.category?.slug === slug && p.stockQuantity > 0);
          const match = inCat.find((p) => String(p.imageUrl || '').endsWith('.webp')) || inCat[0];
          if (match) {
            seenSkus.add(match.sku);
            picked.push(match);
          }
        }
        // Fill remaining slots cleanly to 12 using verified photorealistic staples (e.g. Toor Dal, Sugar)
        const extraCandidates = allProds.filter(
          (p) => p.stockQuantity > 0 && !seenSkus.has(p.sku) && String(p.imageUrl || '').endsWith('.webp')
        );
        for (const extra of extraCandidates.concat(allProds.filter((p) => p.stockQuantity > 0 && !seenSkus.has(p.sku)))) {
          if (picked.length >= 12) break;
          seenSkus.add(extra.sku);
          picked.push(extra);
        }
        setEssentials(picked.length > 0 ? picked : allProds.slice(0, 12));

        // Fetch genuine association pairings for anchor SKU (Basmati Rice or first BIQ product)
        const anchor = allProds.find((p) => p.sku === 'BIQ-001') || allProds[0];
        if (anchor) {
          setPairingsAnchor(anchor);
          try {
            const recRes = await apiClient.get(`/recommendations/products/${anchor.id}?limit=4`);
            if (mounted && recRes.data?.success && Array.isArray(recRes.data.data)) {
              const ruleRecs = recRes.data.data.filter((r) => r.isAssociationRule);
              setPairings(ruleRecs.slice(0, 4));
            }
          } catch {
            // Leave empty cleanly when AI service unavailable
          }
        }

        // Only query personalized recommendations if authenticated AND actual personal history exists
        if (user) {
          try {
            const persRes = await apiClient.get('/recommendations/personalized?limit=4');
            const pData = persRes.data?.data;
            if (
              mounted &&
              pData &&
              Array.isArray(pData.recommendations) &&
              pData.recommendations.some((r) => r.personalizedHistoryUsed)
            ) {
              setPersonalized(pData.recommendations.slice(0, 4));
            } else if (mounted) {
              setPersonalized([]);
            }
          } catch {
            if (mounted) setPersonalized([]);
          }
        } else if (mounted) {
          setPersonalized([]);
        }
      } catch (err) {
        console.error('Failed to load homepage:', err);
      } finally {
        if (mounted) setLoading(false);
      }
    };
    loadHomeData();
    return () => {
      mounted = false;
    };
  }, [user]);

  return (
    <div className="space-y-12 sm:space-y-14 pb-10">
      {/* Discreet Return to Research Bar */}
      <div className="flex items-center justify-between gap-3 bg-white border border-slateborder rounded-2xl px-4 py-2 text-xs">
        <span className="text-gray-600 font-medium">
          Applied Supermarket Demonstration · 80 curated SKUs (180-SKU research taxonomy)
        </span>
        <Link
          to="/"
          className="font-extrabold text-brand-800 hover:text-brand-900 whitespace-nowrap"
        >
          ← Back to Research
        </Link>
      </div>

      {/* Hero Composition (Projector-ready balance on 1366x768 and 1920x1080) */}
      <section className="bg-brand-900 rounded-3xl overflow-hidden text-white shadow-card border border-brand-800">
        <div className="grid grid-cols-1 lg:grid-cols-12 items-center gap-6 p-6 sm:p-8 lg:p-10">
          {/* Editorial Copy */}
          <div className="lg:col-span-6 space-y-5 bq-fade-up">
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-800 text-limeaccent text-[11px] font-bold tracking-wider uppercase border border-brand-700">
              BasketIQ Indian Supermarket
            </span>

            <h1 className="text-3xl sm:text-4xl lg:text-[2.75rem] font-black tracking-tight leading-[1.08] text-white">
              Every basket,{' '}
              <span className="text-limeaccent">a little smarter.</span>
            </h1>

            <p className="text-sm sm:text-base text-brand-100 leading-relaxed max-w-xl">
              Discover everyday essentials and intelligent product pairings designed to make
              shopping simpler. Built with transparent Market Basket Analysis across 80 curated
              Indian groceries (backed by our 180-SKU research catalogue).
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                to="/catalogue"
                className="px-5 py-3 rounded-xl bg-limeaccent text-brand-900 hover:bg-lime-300 font-extrabold text-xs sm:text-sm inline-flex items-center gap-2 transition-colors shadow-sm"
              >
                <span>Browse Supermarket</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
              <button
                type="button"
                onClick={() => setIsAiOpen(true)}
                className="px-5 py-3 rounded-xl bg-brand-800 hover:bg-brand-700 text-white border border-brand-700 font-bold text-xs sm:text-sm inline-flex items-center gap-2 transition-colors"
              >
                <Sparkles className="w-4 h-4 text-limeaccent" />
                <span>Meal-to-Cart Assistant</span>
              </button>
            </div>
          </div>

          {/* Local Editorial Packaging Visual */}
          <div className="lg:col-span-6">
            <div className="relative rounded-2xl overflow-hidden bg-brand-800 border border-brand-700/70 shadow-lg max-h-[340px] lg:max-h-[360px]">
              <img
                src="/images/hero/basketiq-hero-editorial.jpg"
                alt="Curated Indian supermarket staples including grain pouch, golden ghee jar, tea caddy, and dairy carafe in dark woven basket"
                width={1200}
                height={896}
                className="w-full h-full max-h-[340px] lg:max-h-[360px] object-cover"
              />
              <div className="absolute bottom-3 left-3 right-3 sm:right-auto bg-brand-900/90 backdrop-blur-xs text-white px-3.5 py-2 rounded-xl border border-brand-700/80 text-[11px] font-semibold">
                {categories.length || 10} supermarket aisles · Indian Rupee (INR) retail pricing
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Shop by Category (2 cols mobile, 5 cols tablet/desktop -> 0 orphan cards) */}
      <section className="space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h2 className="text-xl sm:text-2xl font-black text-charcoal tracking-tight">
              Shop by Category
            </h2>
            <p className="text-xs sm:text-sm text-gray-600 mt-0.5">
              Packaged pantry staples, snacks, dairy, beverages, oils &amp; spices, and household care
            </p>
          </div>
          <Link
            to="/catalogue"
            className="text-xs sm:text-sm font-bold text-brand-700 hover:text-brand-900 inline-flex items-center gap-1 whitespace-nowrap"
          >
            View All <ChevronRight className="w-4 h-4" />
          </Link>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-3 sm:gap-4">
          {categories.map((cat) => (
            <Link
              key={cat.id}
              to={`/catalogue?categoryId=${cat.id}`}
              className="bg-white p-3.5 sm:p-4 rounded-2xl border border-slateborder hover:border-brand-600 hover:shadow-cardHover transition-all flex flex-col items-center text-center group"
            >
              <div className="w-20 h-20 rounded-xl bg-ivory overflow-hidden mb-3 border border-gray-100 flex items-center justify-center">
                <img
                  src={cat.imageUrl || `/images/categories/${cat.slug}.svg`}
                  alt={cat.name}
                  width={80}
                  height={80}
                  onError={(e) => {
                    e.currentTarget.onerror = null;
                    e.currentTarget.src = '/images/products/placeholder.svg';
                  }}
                  className="w-full h-full object-contain group-hover:scale-105 transition-transform duration-200"
                />
              </div>
              <span className="text-xs sm:text-[13px] font-bold text-charcoal group-hover:text-brand-700 line-clamp-2 leading-snug">
                {cat.name}
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* Personalized "Recommended for You" ONLY when authenticated shopper has real history */}
      {personalized.length > 0 && (
        <section className="space-y-5">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-brand-700">
              Personal History Signals
            </span>
            <h2 className="text-xl sm:text-2xl font-black text-charcoal tracking-tight">
              Recommended for You
            </h2>
            <p className="text-xs sm:text-sm text-gray-600 mt-0.5">
              Generated from your completed BasketIQ order history paired with association rules
            </p>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4 sm:gap-5">
            {personalized.map((rec) => (
              <ProductCard
                key={rec.product.id}
                product={rec.product}
                footerSlot={<RecommendationExplainPopover rec={rec} compact />}
              />
            ))}
          </div>
        </section>
      )}

      {/* Everyday Essentials (Diverse Cross-Aisle Catalogue Selection) */}
      <section className="space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h2 className="text-xl sm:text-2xl font-black text-charcoal tracking-tight">
              Everyday Supermarket Essentials
            </h2>
            <p className="text-xs sm:text-sm text-gray-600 mt-0.5">
              Representative groceries selected across our packaged retail aisles
            </p>
          </div>
          <Link
            to="/catalogue"
            className="text-xs sm:text-sm font-bold text-brand-700 hover:text-brand-900 inline-flex items-center gap-1 whitespace-nowrap"
          >
            Browse Full Catalogue <ChevronRight className="w-4 h-4" />
          </Link>
        </div>

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4 sm:gap-5">
            {Array.from({ length: 12 }, (_, idx) => idx + 1).map((i) => (
              <div key={i} className="h-72 bg-white border border-slateborder rounded-2xl animate-pulse" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4 sm:gap-5">
            {essentials.map((product, idx) => (
              <ProductCard key={product.id} product={product} priority={idx < 4} />
            ))}
          </div>
        )}
      </section>

      {/* Discover Smart Pairings (Genuine Rule-Backed Recommendations) */}
      {pairings.length > 0 && pairingsAnchor && (
        <section className="bg-white rounded-3xl border border-slateborder p-5 sm:p-8 space-y-5 shadow-card">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 border-b border-gray-100 pb-4">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-brand-700">
                Enhanced Market Basket Analysis
              </span>
              <h2 className="text-xl sm:text-2xl font-black text-charcoal tracking-tight mt-0.5">
                Discover Smart Pairings
              </h2>
              <p className="text-xs sm:text-sm text-gray-600 mt-0.5">
                Commonly paired with{' '}
                <Link to={`/products/${pairingsAnchor.id}`} className="font-bold text-brand-800 hover:underline">
                  {pairingsAnchor.name.split(' — ')[0]}
                </Link>{' '}
                based on simulated BasketIQ training transactions
              </p>
            </div>
            <Link
              to={`/products/${pairingsAnchor.id}`}
              className="text-xs font-bold text-brand-700 hover:text-brand-900 inline-flex items-center gap-1 whitespace-nowrap"
            >
              Inspect Anchor Item <ChevronRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5">
            {pairings.map((rec) => (
              <ProductCard
                key={rec.product.id}
                product={rec.product}
                footerSlot={<RecommendationExplainPopover rec={rec} compact />}
              />
            ))}
          </div>
        </section>
      )}

      {/* Consumer-Friendly Intelligence Explainer */}
      <section className="space-y-5">
        <div>
          <h2 className="text-xl sm:text-2xl font-black text-charcoal tracking-tight">
            How BasketIQ Makes Shopping Simpler
          </h2>
          <p className="text-xs sm:text-sm text-gray-600 mt-0.5">
            Transparent product discovery grounded in verified basket associations
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {INTELLIGENCE_PILLARS.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.title}
                className="bg-white p-5 rounded-2xl border border-slateborder shadow-card space-y-2.5"
              >
                <div className="w-10 h-10 rounded-xl bg-brand-50 text-brand-800 flex items-center justify-center border border-brand-100">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-extrabold text-charcoal">{item.title}</h3>
                <p className="text-xs text-gray-600 leading-relaxed">{item.body}</p>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
};
