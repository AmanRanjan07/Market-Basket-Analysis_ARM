import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Database,
  GitMerge,
  ShieldCheck,
  FlaskConical,
  BarChart3,
  ShoppingBag,
} from 'lucide-react';
import {
  ACADEMIC_IDENTITY,
  METHODOLOGY_STAGES,
  DATASETS_COMPARISON,
} from '../data/researchArtifacts';
import { BvsFormulaSection } from '../components/research/BvsFormulaSection';

export const ResearchMethodologyPage = () => {
  return (
    <div className="space-y-14 pb-12">
      {/* Header */}
      <section className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-10 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="inline-flex items-center px-3 py-1 rounded-full bg-brand-900 text-limeaccent text-[11px] font-extrabold tracking-wider uppercase">
            {ACADEMIC_IDENTITY.eyebrow}
          </span>
          <Link
            to="/"
            className="text-xs font-extrabold text-brand-800 hover:underline"
          >
            ← Back to Research Overview
          </Link>
        </div>

        <h1 className="text-2xl sm:text-4xl font-extrabold text-charcoal tracking-tight">
          Research Methodology &amp; System Architecture
        </h1>
        <p className="text-sm sm:text-base text-gray-600 max-w-3xl leading-relaxed">
          Detailed specification of BasketIQ&apos;s nine-stage pipeline: leakage-free preprocessing, dual FP-Growth &amp; ECLAT frequent itemset mining, RFM + K-Means customer segmentation, temporal context modeling, and multi-factor Business Value Score (BVS) ranking.
        </p>

        <div className="flex flex-wrap gap-3 pt-1">
          <Link
            to="/admin?tab=research_lab"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-900 text-white hover:bg-brand-800 text-xs sm:text-sm font-bold"
          >
            <FlaskConical className="w-4 h-4 text-limeaccent" />
            Open Interactive MBA Lab
          </Link>
          <Link
            to="/results"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-ivory border border-slateborder text-charcoal hover:border-brand-600 text-xs sm:text-sm font-bold"
          >
            <BarChart3 className="w-4 h-4 text-brand-700" />
            View Experimental Results
          </Link>
          <Link
            to="/shop"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-limeaccent text-brand-900 hover:bg-limeaccent/90 text-xs sm:text-sm font-extrabold"
          >
            <ShoppingBag className="w-4 h-4" />
            Launch Supermarket Demo
          </Link>
        </div>
      </section>

      {/* Complete 9-Stage Specification */}
      <section className="space-y-5">
        <div className="flex items-center gap-2">
          <GitMerge className="w-5 h-5 text-brand-700" />
          <h2 className="text-xl sm:text-2xl font-extrabold text-charcoal">
            Nine-Stage Processing Pipeline
          </h2>
        </div>

        <div className="space-y-4">
          {METHODOLOGY_STAGES.map((stage) => (
            <div
              key={stage.step}
              className="bg-white rounded-2xl border border-slateborder p-5 sm:p-6 shadow-card space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <span className="w-8 h-8 rounded-xl bg-brand-900 text-limeaccent text-xs font-extrabold flex items-center justify-center">
                    {stage.step}
                  </span>
                  <h3 className="text-base sm:text-lg font-extrabold text-charcoal">
                    {stage.title}
                  </h3>
                </div>
                <Link
                  to={stage.link}
                  className="inline-flex items-center gap-1 text-xs font-extrabold text-brand-800 hover:text-brand-900"
                >
                  {stage.linkLabel} <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                <div className="bg-ivory rounded-xl p-3 border border-slateborder">
                  <p className="font-extrabold text-brand-700 uppercase tracking-wider text-[10px]">
                    Purpose
                  </p>
                  <p className="text-gray-700 mt-1 leading-relaxed">{stage.purpose}</p>
                </div>
                <div className="bg-ivory rounded-xl p-3 border border-slateborder">
                  <p className="font-extrabold text-brand-700 uppercase tracking-wider text-[10px]">
                    Input
                  </p>
                  <p className="text-gray-700 mt-1 leading-relaxed">{stage.input}</p>
                </div>
                <div className="bg-ivory rounded-xl p-3 border border-slateborder">
                  <p className="font-extrabold text-brand-700 uppercase tracking-wider text-[10px]">
                    Processing Technique
                  </p>
                  <p className="text-gray-700 mt-1 leading-relaxed">{stage.technique}</p>
                </div>
                <div className="bg-ivory rounded-xl p-3 border border-slateborder">
                  <p className="font-extrabold text-brand-700 uppercase tracking-wider text-[10px]">
                    Output
                  </p>
                  <p className="text-gray-700 mt-1 leading-relaxed">{stage.output}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* BVS Contribution */}
      <BvsFormulaSection />

      {/* Dataset Comparison Table */}
      <section className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-8 space-y-5">
        <div className="flex items-center gap-2">
          <Database className="w-5 h-5 text-brand-700" />
          <h2 className="text-xl sm:text-2xl font-extrabold text-charcoal">
            Dataset Specifications &amp; Attribute Availability
          </h2>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slateborder text-[11px] uppercase tracking-wider text-gray-500">
                <th className="py-3 pr-4 font-extrabold">Dataset</th>
                <th className="py-3 px-3 font-extrabold">Provenance</th>
                <th className="py-3 px-3 font-extrabold">Raw → Clean</th>
                <th className="py-3 px-3 font-extrabold">Train / Test</th>
                <th className="py-3 px-3 font-extrabold">SKUs</th>
                <th className="py-3 px-3 font-extrabold">Customers</th>
                <th className="py-3 px-3 font-extrabold">Costs / Categories</th>
                <th className="py-3 pl-3 font-extrabold">FP-Growth / ECLAT (s)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {DATASETS_COMPARISON.map((ds) => (
                <tr key={ds.datasetId} className="align-top">
                  <td className="py-3.5 pr-4 font-extrabold text-charcoal">
                    {ds.groupLabel}: {ds.title}
                  </td>
                  <td className="py-3.5 px-3 text-gray-600">{ds.provenanceBadge}</td>
                  <td className="py-3.5 px-3 font-semibold text-charcoal">
                    {ds.rawRecords.toLocaleString()} → {ds.cleanInvoices.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-3 font-semibold text-charcoal">
                    {ds.trainCount.toLocaleString()} / {ds.testCount.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-3 font-semibold text-charcoal">
                    {ds.uniqueProducts.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-3 font-semibold text-charcoal">
                    {ds.identifiedCustomers.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-3 text-gray-600">
                    {ds.costsAvailable ? 'Synthetic Proxy' : 'Unavailable'} /{' '}
                    {ds.categoriesAvailable ? 'Available' : 'None'}
                  </td>
                  <td className="py-3.5 pl-3 font-mono text-xs text-brand-900">
                    {ds.fpGrowthMiningSec.toFixed(2)}s / {ds.eclatMiningSec.toFixed(2)}s
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="flex items-start gap-2 bg-ivory border border-slateborder rounded-2xl p-4 text-xs text-gray-700">
          <ShieldCheck className="w-4 h-4 text-brand-700 flex-shrink-0 mt-0.5" />
          <span>
            <strong>Zero-Leakage Guarantee:</strong> All Phase 4 itemsets/rules, Phase 5 RFM/K-Means/temporal profiles, and Phase 6 stability/novelty parameters are fitted strictly on training splits with 0 transaction-ID overlap against held-out test sets.
          </span>
        </div>
      </section>
    </div>
  );
};
