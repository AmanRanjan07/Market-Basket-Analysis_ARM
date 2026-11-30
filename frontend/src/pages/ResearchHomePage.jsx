import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  FlaskConical,
  ShoppingBag,
  BarChart3,
  CheckCircle2,
  XCircle,
  Database,
  Lock,
  Unlock,
  AlertTriangle,
  Compass,
  ChevronRight,
} from 'lucide-react';
import { HeroAssociationGraph } from '../components/research/HeroAssociationGraph';
import { BvsFormulaSection } from '../components/research/BvsFormulaSection';
import {
  ACADEMIC_IDENTITY,
  VERIFIED_OVERVIEW_METRICS,
  METHODOLOGY_STAGES,
  DATASETS_COMPARISON,
  RESEARCH_WORKSPACES,
  RESEARCH_LIMITATIONS,
} from '../data/researchArtifacts';

const SUPERMARKET_WORKFLOW_STEPS = [
  'A customer selects products in the BasketIQ grocery storefront.',
  'Mined association rules (FP-Growth / ECLAT) identify candidate product recommendations.',
  'Customer purchasing history (RFM & segment affinity) and business factors are evaluated.',
  'Business Value Score (BVS) ranks candidate products with missing-factor renormalization.',
  'Explainable recommendations and per-factor breakdowns are displayed in the basket.',
  'Payment-free demo purchases update persisted customer order history in MySQL.',
  'Subsequent recommendations adapt dynamically to the updated purchasing behavior.',
];

const FACULTY_JOURNEY = [
  'Research Homepage',
  'Problem Statement',
  'Methodology',
  'Dataset',
  'Preprocessing',
  'FP-Growth & ECLAT',
  'Customer Segmentation',
  'Temporal Intelligence',
  'Business Value Score',
  'Experimental Results',
  'Supermarket Demonstration',
];

export const ResearchHomePage = () => {
  const [activeStageIdx, setActiveStageIdx] = useState(1); // Default highlight: Data Preprocessing
  const activeStage = METHODOLOGY_STAGES[activeStageIdx];

  return (
    <div className="space-y-16 sm:space-y-20 pb-12">
      {/* 1. Research Hero */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center pt-2 sm:pt-4">
        <div className="lg:col-span-6 space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-900 text-limeaccent text-[11px] font-extrabold tracking-wider uppercase">
            <span>{ACADEMIC_IDENTITY.eyebrow}</span>
          </div>

          <h1 className="text-3xl sm:text-4xl lg:text-[2.75rem] font-extrabold text-charcoal tracking-tight leading-[1.12]">
            {ACADEMIC_IDENTITY.title}
          </h1>

          <p className="text-base sm:text-lg text-gray-700 leading-relaxed max-w-2xl">
            {ACADEMIC_IDENTITY.subtitle}
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/analytics"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-brand-900 text-white hover:bg-brand-800 text-sm font-bold shadow-card transition-colors"
            >
              <FlaskConical className="w-4 h-4 text-limeaccent" />
              Open Analytics Workspace
            </Link>
            <Link
              to="/shop"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-limeaccent text-brand-900 hover:bg-limeaccent/90 text-sm font-extrabold shadow-card transition-colors"
            >
              <ShoppingBag className="w-4 h-4" />
              Launch Supermarket Demo
            </Link>
            <Link
              to="/results"
              className="inline-flex items-center gap-2 px-4 py-3 rounded-xl bg-white border border-slateborder text-charcoal hover:border-brand-600 text-sm font-bold transition-colors"
            >
              <BarChart3 className="w-4 h-4 text-brand-700" />
              View Experimental Results
            </Link>
          </div>

          <div className="pt-2 flex flex-wrap items-center gap-4 text-xs text-gray-600">
            <Link to="/research" className="font-semibold hover:text-brand-800">
              Full Methodology &amp; Datasets →
            </Link>
          </div>
        </div>

        <div className="lg:col-span-6">
          <HeroAssociationGraph />
        </div>
      </section>

      {/* 2. Verified Research Overview Metrics */}
      <section aria-label="Verified Research Overview Metrics" className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {VERIFIED_OVERVIEW_METRICS.map((m) => (
            <div
              key={m.label}
              className="bg-white rounded-2xl border border-slateborder p-5 shadow-card flex flex-col justify-between"
            >
              <div>
                <div className="flex items-baseline justify-between gap-2">
                  <span className="text-3xl font-extrabold text-brand-900 tracking-tight">
                    {m.value}
                  </span>
                  {m.isSnapshot && (
                    <span className="text-[10px] font-extrabold uppercase tracking-wider px-2 py-0.5 rounded-full bg-brand-50 text-brand-800 border border-brand-200">
                      Snapshot
                    </span>
                  )}
                </div>
                <h2 className="text-sm font-extrabold text-charcoal mt-1.5">{m.label}</h2>
              </div>
              <p className="text-xs text-gray-600 mt-2 leading-relaxed">{m.detail}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 3. Problem Statement: Traditional MBA vs Proposed Enhanced MBA */}
      <section id="problem-statement" className="space-y-6">
        <div className="max-w-3xl space-y-2">
          <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
            Research Problem Statement
          </span>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal tracking-tight">
            Why Traditional Market-Basket Analysis Is Insufficient
          </h2>
          <p className="text-sm sm:text-base text-gray-600 leading-relaxed">
            Frequently purchased products are not necessarily the most appropriate recommendations for every customer. Pure co-occurrence ranking ignores customer history, margin sustainability, rule stability across time, and recommendation novelty.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Traditional MBA */}
          <div className="bg-white rounded-3xl border border-slateborder p-6 sm:p-8 space-y-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-gray-100 text-gray-700">
                Baseline Approach
              </span>
              <span className="text-xs font-bold text-gray-500">Single-Objective Co-Occurrence</span>
            </div>
            <h3 className="text-xl font-extrabold text-charcoal">Traditional MBA</h3>
            <ul className="space-y-3 text-sm text-gray-700">
              {[
                'Support — global transaction frequency only',
                'Confidence — conditional co-occurrence probability',
                'Lift — independence ratio without business context',
                'Historical product co-occurrence treated identically for all shoppers',
              ].map((item) => (
                <li key={item} className="flex items-start gap-2.5">
                  <XCircle className="w-4 h-4 text-gray-400 flex-shrink-0 mt-0.5" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
            <p className="text-xs text-gray-500 pt-3 border-t border-gray-100">
              Result: Over-recommends obvious high-volume staples regardless of shopper affinity, margin, or temporal drift.
            </p>
          </div>

          {/* Proposed Enhanced MBA */}
          <div className="bg-brand-900 text-white rounded-3xl border border-brand-800 p-6 sm:p-8 space-y-5 shadow-card">
            <div className="flex items-center justify-between">
              <span className="text-xs font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-limeaccent text-brand-900">
                Proposed Framework
              </span>
              <span className="text-xs font-bold text-brand-200">Multi-Factor BVS Ranking</span>
            </div>
            <h3 className="text-xl font-extrabold text-white">Proposed Enhanced MBA</h3>
            <ul className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm text-brand-100">
              {[
                'Association strength (A)',
                'Customer relevance (R)',
                'Profitability (P)',
                'Association stability (S)',
                'Recommendation novelty (N)',
                'Temporal relevance (T)',
              ].map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <CheckCircle2 className="w-4 h-4 text-limeaccent flex-shrink-0 mt-0.5" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
            <p className="text-xs text-brand-200 pt-3 border-t border-brand-800">
              Result: Explainable per-factor scoring that adapts to repeat vs. cold-start shoppers and surfaces balanced, stable recommendations.
            </p>
          </div>
        </div>
      </section>

      {/* 4. Interactive Research Methodology Pipeline */}
      <section id="methodology" className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-2 max-w-3xl">
            <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
              End-to-End Architecture
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal tracking-tight">
              Interactive Research Methodology Pipeline
            </h2>
            <p className="text-sm text-gray-600">
              Select any stage below to inspect its exact purpose, inputs, implementation technique (including missing, duplicate, cancelled, and invalid transaction preprocessing), and outputs.
            </p>
          </div>
          <Link
            to="/research"
            className="inline-flex items-center gap-1.5 text-xs sm:text-sm font-extrabold text-brand-800 hover:text-brand-900"
          >
            Deep-Dive Methodology <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        {/* 9-Stage Stepper */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-9 gap-2">
          {METHODOLOGY_STAGES.map((stage, idx) => {
            const active = idx === activeStageIdx;
            return (
              <button
                key={stage.step}
                type="button"
                onClick={() => setActiveStageIdx(idx)}
                className={`text-left p-3 rounded-2xl border transition-all ${
                  active
                    ? 'bg-brand-900 text-white border-brand-900 shadow-card'
                    : 'bg-white text-charcoal border-slateborder hover:border-brand-500'
                }`}
              >
                <span
                  className={`text-[10px] font-extrabold uppercase tracking-wider ${
                    active ? 'text-limeaccent' : 'text-gray-500'
                  }`}
                >
                  Stage {stage.step}
                </span>
                <p className="text-xs font-extrabold mt-1 leading-snug">{stage.shortTitle}</p>
              </button>
            );
          })}
        </div>

        {/* Active Stage Inspector */}
        <div className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-8 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-gray-100">
            <div>
              <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
                Stage {activeStage.step} of 9
              </span>
              <h3 className="text-xl font-extrabold text-charcoal mt-0.5">{activeStage.title}</h3>
            </div>
            <Link
              to={activeStage.link}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-50 text-brand-900 hover:bg-brand-100 text-xs font-extrabold border border-brand-200 transition-colors"
            >
              {activeStage.linkLabel}
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { label: 'Purpose', body: activeStage.purpose },
              { label: 'Input', body: activeStage.input },
              { label: 'Processing Technique', body: activeStage.technique },
              { label: 'Output', body: activeStage.output },
            ].map((cell) => (
              <div key={cell.label} className="bg-ivory rounded-2xl border border-slateborder p-4">
                <p className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
                  {cell.label}
                </p>
                <p className="text-xs sm:text-sm text-gray-700 mt-1.5 leading-relaxed">
                  {cell.body}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. Business Value Score (Primary Research Contribution) */}
      <BvsFormulaSection />

      {/* 6. Evaluated Datasets (3 Separate Cards — Never Pooled) */}
      <section id="datasets" className="space-y-6">
        <div className="space-y-2 max-w-3xl">
          <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
            Empirical Benchmarks
          </span>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal tracking-tight">
            Three Independently Evaluated Datasets
          </h2>
          <p className="text-sm text-gray-600">
            Metrics are reported strictly per dataset without pooling, because SKU sparsity (30 vs. 180 vs. 4,723), currency, and cost/category availability differ fundamentally.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {DATASETS_COMPARISON.map((ds) => (
            <div
              key={ds.datasetId}
              className="bg-white rounded-3xl border border-slateborder shadow-card p-6 flex flex-col justify-between space-y-5"
            >
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
                    {ds.groupLabel}
                  </span>
                  <span
                    className={`text-[10px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-full ${
                      ds.isSynthetic
                        ? 'bg-amber-50 text-amber-800 border border-amber-200'
                        : 'bg-brand-900 text-limeaccent'
                    }`}
                  >
                    {ds.provenanceBadge}
                  </span>
                </div>

                <h3 className="text-lg font-extrabold text-charcoal leading-snug">{ds.title}</h3>
                <p className="text-xs text-gray-600">{ds.attribution}</p>

                <div className="grid grid-cols-2 gap-2.5 pt-2">
                  <div className="bg-ivory rounded-xl p-2.5 border border-slateborder">
                    <p className="text-[10px] font-bold text-gray-500">Raw → Cleaned</p>
                    <p className="text-xs font-extrabold text-charcoal mt-0.5">
                      {ds.rawRecords.toLocaleString()} → {ds.cleanInvoices.toLocaleString()}
                    </p>
                  </div>
                  <div className="bg-ivory rounded-xl p-2.5 border border-slateborder">
                    <p className="text-[10px] font-bold text-gray-500">Train / Test Split</p>
                    <p className="text-xs font-extrabold text-charcoal mt-0.5">
                      {ds.trainCount.toLocaleString()} / {ds.testCount.toLocaleString()}
                    </p>
                  </div>
                  <div className="bg-ivory rounded-xl p-2.5 border border-slateborder">
                    <p className="text-[10px] font-bold text-gray-500">Unique SKUs</p>
                    <p className="text-xs font-extrabold text-charcoal mt-0.5">
                      {ds.uniqueProducts.toLocaleString()}
                    </p>
                  </div>
                  <div className="bg-ivory rounded-xl p-2.5 border border-slateborder">
                    <p className="text-[10px] font-bold text-gray-500">Customers</p>
                    <p className="text-xs font-extrabold text-charcoal mt-0.5">
                      {ds.identifiedCustomers.toLocaleString()}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5 pt-1">
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-gray-100 text-gray-700">
                    Currency: {ds.currency}
                  </span>
                  <span
                    className={`text-[11px] font-semibold px-2 py-0.5 rounded-md ${
                      ds.costsAvailable
                        ? 'bg-brand-50 text-brand-800'
                        : 'bg-red-50 text-red-700'
                    }`}
                  >
                    {ds.costsAvailable ? 'Costs: Synthetic Proxy' : 'Costs: Unavailable'}
                  </span>
                  <span
                    className={`text-[11px] font-semibold px-2 py-0.5 rounded-md ${
                      ds.categoriesAvailable
                        ? 'bg-brand-50 text-brand-800'
                        : 'bg-gray-100 text-gray-600'
                    }`}
                  >
                    {ds.categoriesAvailable ? 'Categories: Yes' : 'Categories: None'}
                  </span>
                </div>
              </div>

              <p className="text-xs text-gray-600 leading-relaxed pt-3 border-t border-gray-100">
                {ds.scientificInterpretation}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* 7. Experimental Results Preview */}
      <section className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-10 space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1.5 max-w-2xl">
            <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
              Held-Out Phase 9 Evaluation Snapshot
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal tracking-tight">
              Truthful Comparative Evaluation
            </h2>
            <p className="text-sm text-gray-600">
              On held-out BasketIQ Synthetic (n = 1,761 baskets), Enhanced MBA improves Hit Rate@5 from 28.73% to 30.27% (p = 0.057, not statistically significant at α = 0.05), while Traditional MBA leads on raw UCI Online Retail II ranking metrics.
            </p>
          </div>

          <Link
            to="/results"
            className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-brand-900 text-white hover:bg-brand-800 text-sm font-bold transition-colors self-start md:self-auto"
          >
            <BarChart3 className="w-4 h-4 text-limeaccent" />
            View Full Experimental Results
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              label: 'Traditional Hit Rate@5 (Dataset C)',
              value: '28.73%',
              sub: 'Baseline association ranking',
            },
            {
              label: 'Enhanced Hit Rate@5 (Dataset C)',
              value: '30.27%',
              sub: 'Directional +5.34% rel (p = 0.057 NS)',
            },
            {
              label: 'Traditional NDCG@5 (Dataset C)',
              value: '0.1763',
              sub: 'Baseline normalized discounted gain',
            },
            {
              label: 'Enhanced NDCG@5 (Dataset C)',
              value: '0.1848',
              sub: 'Directional +4.80% rel (p = 0.1464 NS)',
            },
          ].map((stat) => (
            <div key={stat.label} className="bg-ivory rounded-2xl border border-slateborder p-4">
              <p className="text-xs font-bold text-gray-600">{stat.label}</p>
              <p className="text-2xl font-extrabold text-brand-900 mt-1">{stat.value}</p>
              <p className="text-[11px] text-gray-500 mt-1">{stat.sub}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 8. Research Workspace Discovery */}
      <section id="workspaces" className="space-y-6">
        <div className="space-y-2 max-w-3xl">
          <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-700">
            Authorized Interactive Modules
          </span>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal tracking-tight">
            Research Workspace Discovery
          </h2>
          <p className="text-sm text-gray-600">
            Direct entry points to BasketIQ&apos;s interactive research laboratories, BI dashboards, and analytical modules. Protected labs enforce existing admin role-based authorization.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {RESEARCH_WORKSPACES.map((ws) => (
            <Link
              key={ws.id}
              to={ws.to}
              className="group bg-white rounded-2xl border border-slateborder p-4 shadow-card hover:shadow-cardHover hover:border-brand-600 transition-all flex flex-col justify-between space-y-3"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[10px] font-extrabold uppercase tracking-wider text-brand-700">
                    {ws.protected ? 'Admin Lab' : 'Public Demo'}
                  </span>
                  {ws.protected ? (
                    <Lock className="w-3.5 h-3.5 text-gray-400 group-hover:text-brand-700" />
                  ) : (
                    <Unlock className="w-3.5 h-3.5 text-brand-600" />
                  )}
                </div>
                <h3 className="text-sm font-extrabold text-charcoal group-hover:text-brand-900">
                  {ws.title}
                </h3>
                <p className="text-xs text-gray-600 leading-relaxed">{ws.description}</p>
              </div>
              <div className="inline-flex items-center gap-1 text-xs font-extrabold text-brand-800 pt-2">
                Open Workspace <ChevronRight className="w-3.5 h-3.5" />
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* 9. From Research to Real-World Application */}
      <section className="bg-brand-900 text-white rounded-3xl p-6 sm:p-10 space-y-8">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <span className="text-[11px] font-extrabold uppercase tracking-wider text-limeaccent">
              Applied Supermarket Environment
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
              From Research to Real-World Application
            </h2>
            <p className="text-sm sm:text-base text-brand-100 leading-relaxed">
              The BasketIQ grocery storefront serves as the live experimental testbed where mined rules, persisted MySQL order histories, and BVS rankings adapt in real time.
            </p>
          </div>
          <Link
            to="/shop"
            className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-limeaccent text-brand-900 hover:bg-limeaccent/90 text-sm font-extrabold shadow-lg transition-colors self-start lg:self-auto"
          >
            <ShoppingBag className="w-4 h-4" />
            Launch Supermarket Demo
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-7 gap-3">
          {SUPERMARKET_WORKFLOW_STEPS.map((step, i) => (
            <div
              key={i}
              className="bg-brand-800/80 border border-brand-700 rounded-2xl p-4 space-y-2"
            >
              <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-limeaccent text-brand-900 text-xs font-extrabold">
                {i + 1}
              </span>
              <p className="text-xs text-brand-100 leading-relaxed">{step}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 10. Faculty Review Journey & Limitations */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 bg-white rounded-3xl border border-slateborder p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Compass className="w-4 h-4 text-brand-700" />
            <h2 className="text-lg font-extrabold text-charcoal">Faculty Review Journey</h2>
          </div>
          <p className="text-xs text-gray-600 leading-relaxed">
            Recommended evaluation sequence for capstone defense and projector walkthroughs:
          </p>
          <div className="flex flex-wrap gap-1.5">
            {FACULTY_JOURNEY.map((step, idx) => (
              <span
                key={step}
                className="inline-flex items-center gap-1 text-[11px] font-bold px-2.5 py-1 rounded-lg bg-ivory border border-slateborder text-charcoal"
              >
                <span className="text-brand-700">{idx + 1}.</span> {step}
              </span>
            ))}
          </div>
          <div className="pt-2">
            <Link
              to="/analytics"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-900 text-white hover:bg-brand-800 text-xs font-bold transition-colors"
            >
              <FlaskConical className="w-4 h-4 text-limeaccent" />
              Open Analytics Workspace
            </Link>
          </div>
        </div>

        <div className="lg:col-span-7 bg-white rounded-3xl border border-slateborder p-6 space-y-4">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            <h2 className="text-lg font-extrabold text-charcoal">
              Research Limitations &amp; Transparency
            </h2>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {RESEARCH_LIMITATIONS.map((lim) => (
              <div
                key={lim.title}
                className="bg-ivory rounded-2xl border border-slateborder p-3.5 space-y-1"
              >
                <h3 className="text-xs font-extrabold text-charcoal">{lim.title}</h3>
                <p className="text-[11px] text-gray-600 leading-relaxed">{lim.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
};
