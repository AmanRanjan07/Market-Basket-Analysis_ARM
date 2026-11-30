import React, { useMemo, useState } from 'react';
import {
  FlaskConical,
  Upload,
  Download,
  CheckCircle2,
  AlertCircle,
  Play,
  Sliders,
  Users,
  Clock,
  BarChart3,
  GitMerge,
  Sparkles,
  FileSpreadsheet,
  ShieldCheck,
} from 'lucide-react';
import { apiClient } from '../../api/client';
import { StatCard } from './AnalyticsCharts';

const STAGES = [
  { id: 'A', label: 'A. Dataset' },
  { id: 'B', label: 'B. Quality' },
  { id: 'C', label: 'C. EDA' },
  { id: 'D', label: 'D. Mining' },
  { id: 'E', label: 'E. Intel' },
  { id: 'F', label: 'F. BVS Lab' },
  { id: 'G', label: 'G. Export' },
];

const DATASET_OPTIONS = [
  { id: 'classroom_demo', label: 'Classroom Mini-Dataset (30 rows, demo anomalies)', badge: 'Recommended Demo' },
  { id: 'basketiq_synthetic', label: 'BasketIQ Synthetic Retail (Cleaned Corpus)', badge: 'Built-in' },
  { id: 'legacy_instacart', label: 'Legacy Instacart (Cleaned Corpus)', badge: 'Built-in' },
  { id: 'uci_online_retail_ii', label: 'UCI Online Retail II (Cleaned Corpus)', badge: 'Built-in' },
  { id: 'upload_csv', label: 'Upload Custom Transaction CSV (Max 5 MB / 50k rows)', badge: 'Custom CSV' },
];

const MAPPING_FIELDS = [
  { key: 'transaction_id', label: 'Transaction / Order ID', required: true },
  { key: 'product_id', label: 'Product ID / SKU', required: false },
  { key: 'product_name', label: 'Product Name', required: false },
  { key: 'customer_id', label: 'Customer ID', required: false },
  { key: 'quantity', label: 'Quantity', required: false },
  { key: 'unit_price', label: 'Unit Price', required: false },
  { key: 'cost_price', label: 'Cost Price', required: false },
  { key: 'timestamp', label: 'Timestamp / Date', required: false },
  { key: 'status', label: 'Transaction Status', required: false },
];

export const ResearchLabTab = ({ initialStage = 'A' }) => {
  const [stage, setStage] = useState(initialStage);
  React.useEffect(() => {
    if (initialStage) setStage(initialStage);
  }, [initialStage]);
  const [datasetId, setDatasetId] = useState('classroom_demo');
  const [csvFile, setCsvFile] = useState(null);
  const [inspectInfo, setInspectInfo] = useState(null);
  const [mapping, setMapping] = useState({});
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  // Active session state
  const [session, setSession] = useState(null);
  const [previewMode, setPreviewMode] = useState('cleaned');
  const [eda, setEda] = useState(null);
  const [intel, setIntel] = useState(null);

  // Stage D mining controls & results
  const [algorithm, setAlgorithm] = useState('both');
  const [minSupport, setMinSupport] = useState(0.15);
  const [minConfidence, setMinConfidence] = useState(0.40);
  const [minLift, setMinLift] = useState(1.0);
  const [maxItemsetSize, setMaxItemsetSize] = useState(3);
  const [maxAntecedentSize, setMaxAntecedentSize] = useState(2);
  const [miningRes, setMiningRes] = useState(null);
  const [ruleSearch, setRuleSearch] = useState('');
  const [ruleSort, setRuleSort] = useState('lift');
  const [ruleView, setRuleView] = useState('rules');

  // Stage F recommendation controls & results
  const [basketInput, setBasketInput] = useState('');
  const [selectedCustomerId, setSelectedCustomerId] = useState('');
  const [timePeriod, setTimePeriod] = useState('');
  const [weightProfile, setWeightProfile] = useState('balanced');
  const [recRes, setRecRes] = useState(null);

  const downloadBlob = async (url, fallbackFilename) => {
    try {
      const res = await apiClient.get(url, { responseType: 'blob' });
      const blobUrl = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = blobUrl;
      a.setAttribute('download', fallbackFilename);
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(blobUrl);
    } catch (err) {
      setErrorMsg(err?.response?.data?.message || 'Download failed');
    }
  };

  const handleInspectCsv = async (file) => {
    if (!file) return;
    setCsvFile(file);
    setErrorMsg('');
    setBusy(true);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await apiClient.post('/admin/research-lab/inspect-csv', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setInspectInfo(res.data);
      setMapping(res.data?.suggested_mapping || {});
    } catch (err) {
      setErrorMsg(err?.response?.data?.message || 'Failed to inspect CSV file');
      setInspectInfo(null);
    } finally {
      setBusy(false);
    }
  };

  const handleCreateSession = async () => {
    setErrorMsg('');
    setBusy(true);
    try {
      const form = new FormData();
      form.append('datasetId', datasetId);
      if (datasetId === 'upload_csv') {
        if (!csvFile) {
          setErrorMsg('Please select a CSV file before initializing.');
          setBusy(false);
          return;
        }
        form.append('file', csvFile);
        form.append('columnMappingJson', JSON.stringify(mapping));
      }
      const res = await apiClient.post('/admin/research-lab/sessions', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      const sess = res.data;
      setSession(sess);
      setMiningRes(null);
      setRecRes(null);

      // Default thresholds tailored to dataset scale
      const isSmall = datasetId === 'classroom_demo' || datasetId === 'upload_csv';
      setMinSupport(isSmall ? 0.15 : 0.02);
      setMinConfidence(isSmall ? 0.40 : 0.25);

      const [edaRes, intelRes] = await Promise.all([
        apiClient.get(`/admin/research-lab/sessions/${sess.session_id}/eda`),
        apiClient.get(`/admin/research-lab/sessions/${sess.session_id}/intelligence`),
      ]);
      setEda(edaRes.data);
      setIntel(intelRes.data);

      const topProd = edaRes.data?.top_products?.[0]?.product_id || '';
      setBasketInput(topProd);
      setSelectedCustomerId('');
      setTimePeriod('');
      setStage('B');
    } catch (err) {
      setErrorMsg(err?.response?.data?.message || 'Failed to initialize Research Lab session');
    } finally {
      setBusy(false);
    }
  };

  const handleRunMining = async () => {
    if (!session?.session_id) return;
    setErrorMsg('');
    setBusy(true);
    try {
      const res = await apiClient.post(`/admin/research-lab/sessions/${session.session_id}/mine`, {
        algorithm,
        minSupport: Number(minSupport),
        minConfidence: Number(minConfidence),
        minLift: Number(minLift),
        maxItemsetSize: Number(maxItemsetSize),
        maxAntecedentSize: Number(maxAntecedentSize),
      });
      setMiningRes(res.data);
    } catch (err) {
      setErrorMsg(err?.response?.data?.message || 'Association mining failed');
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateRecommendations = async () => {
    if (!session?.session_id) return;
    const items = basketInput
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    if (items.length === 0) {
      setErrorMsg('Enter or select at least one product ID for the basket.');
      return;
    }
    setErrorMsg('');
    setBusy(true);
    try {
      const res = await apiClient.post(`/admin/research-lab/sessions/${session.session_id}/recommend`, {
        basketItems: items,
        customerId: selectedCustomerId || null,
        timePeriod: timePeriod || null,
        weightProfile,
        topK: 8,
      });
      setRecRes(res.data);
    } catch (err) {
      setErrorMsg(err?.response?.data?.message || 'Recommendation generation failed');
    } finally {
      setBusy(false);
    }
  };

  const filteredRules = useMemo(() => {
    const list = miningRes?.rules || [];
    const q = ruleSearch.trim().toLowerCase();
    const filtered = q
      ? list.filter(
          (r) =>
            r.antecedent.join(' ').toLowerCase().includes(q) ||
            r.consequent.join(' ').toLowerCase().includes(q) ||
            r.antecedent_names.join(' ').toLowerCase().includes(q) ||
            r.consequent_names.join(' ').toLowerCase().includes(q)
        )
      : list;
    return [...filtered].sort((a, b) => (b[ruleSort] ?? 0) - (a[ruleSort] ?? 0));
  }, [miningRes, ruleSearch, ruleSort]);

  const prep = session?.preprocessing;

  return (
    <div className="space-y-4">
      {/* Header Banner */}
      <div className="bg-[#10271F] text-[#FAFAF5] rounded-2xl p-4 sm:p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#A3E635]">
            <FlaskConical className="w-3.5 h-3.5" /> Interactive MBA Research Lab (Stages A–G)
          </div>
          <h2 className="text-lg font-extrabold mt-0.5">End-to-End Market Basket Analysis &amp; BVS Workbench</h2>
          <p className="text-xs text-[#D4DDD7] mt-0.5">
            Isolated exploratory sessions — frozen Phase 9 evaluation artifacts and live operational models remain untouched.
          </p>
        </div>
        {session && (
          <div className="bg-[#18201B] border border-[#2B3E34] rounded-xl px-3 py-2 text-[11px]">
            <div className="text-[#A3E635] font-bold">Active Session: {session.session_id}</div>
            <div className="text-[#D4DDD7] truncate max-w-[260px]">Source: {session.source_name}</div>
          </div>
        )}
      </div>

      {/* Stage Navigation Stepper */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] p-2 flex flex-wrap gap-1.5">
        {STAGES.map((st) => {
          const disabled = st.id !== 'A' && !session;
          const active = stage === st.id;
          return (
            <button
              key={st.id}
              type="button"
              disabled={disabled}
              onClick={() => setStage(st.id)}
              className={`px-3 py-2 rounded-xl text-xs font-bold transition-colors ${
                active
                  ? 'bg-[#10271F] text-[#A3E635]'
                  : disabled
                  ? 'text-[#9CA3AF] bg-[#FAFAF5] cursor-not-allowed'
                  : 'text-[#18201B] hover:bg-[#FAFAF5]'
              }`}
            >
              {st.label}
            </button>
          );
        })}
      </div>

      {errorMsg && (
        <div className="bg-red-50 border border-red-200 text-red-800 rounded-xl px-4 py-2.5 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* STAGE A: DATASET SELECTION & CSV UPLOAD */}
      {stage === 'A' && (
        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-extrabold text-[#10271F]">Stage A — Dataset Selection &amp; Schema Mapping</h3>
              <p className="text-xs text-[#525E57]">
                Choose a built-in benchmark, the 30-row classroom demo, or upload your own CSV with explicit column mapping.
              </p>
            </div>
            <button
              type="button"
              onClick={() => downloadBlob('/admin/research-lab/template', 'basketiq_research_lab_template.csv')}
              className="px-3 py-1.5 rounded-xl border border-[#D4DDD7] text-xs font-bold text-[#10271F] hover:bg-[#FAFAF5] inline-flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" /> Download CSV Template
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {DATASET_OPTIONS.map((opt) => (
              <label
                key={opt.id}
                className={`flex items-center justify-between p-3 rounded-xl border cursor-pointer text-xs ${
                  datasetId === opt.id
                    ? 'border-[#10271F] bg-[#FAFAF5]'
                    : 'border-[#E5E7E3] hover:bg-[#FAFAF5]'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <input
                    type="radio"
                    name="rl_dataset"
                    checked={datasetId === opt.id}
                    onChange={() => setDatasetId(opt.id)}
                  />
                  <span className="font-bold text-[#10271F]">{opt.label}</span>
                </div>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#E6F4EA] text-[#10271F]">
                  {opt.badge}
                </span>
              </label>
            ))}
          </div>

          {datasetId === 'upload_csv' && (
            <div className="border border-dashed border-[#9CA3AF] rounded-2xl p-4 bg-[#FAFAF5] space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="inline-flex items-center gap-2 px-3 py-2 rounded-xl bg-[#10271F] text-[#A3E635] text-xs font-bold cursor-pointer">
                  <Upload className="w-3.5 h-3.5" />
                  <span>{csvFile ? csvFile.name : 'Choose CSV File'}</span>
                  <input
                    type="file"
                    accept=".csv,text/csv"
                    className="hidden"
                    onChange={(e) => handleInspectCsv(e.target.files?.[0])}
                  />
                </label>
                {inspectInfo && (
                  <span className="text-xs text-[#525E57]">
                    Detected <strong>{inspectInfo.row_count.toLocaleString()}</strong> rows &bull;{' '}
                    <strong>{inspectInfo.columns.length}</strong> columns
                  </span>
                )}
              </div>

              {inspectInfo && (
                <div className="space-y-3">
                  <div className="text-xs font-extrabold text-[#10271F]">
                    Explicit Column Mapping (unmapped attributes remain unavailable — zero synthetic imputation)
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                    {MAPPING_FIELDS.map((f) => (
                      <div key={f.key} className="bg-white rounded-xl border border-[#E5E7E3] p-2.5">
                        <label className="block text-[11px] font-bold text-[#10271F] mb-1">
                          {f.label} {f.required && <span className="text-red-600">*</span>}
                        </label>
                        <select
                          value={mapping[f.key] || ''}
                          onChange={(e) => setMapping({ ...mapping, [f.key]: e.target.value || null })}
                          className="w-full text-xs border border-[#D4DDD7] rounded-lg px-2 py-1.5 bg-white"
                        >
                          <option value="">-- Not Present --</option>
                          {inspectInfo.columns.map((c) => (
                            <option key={c} value={c}>
                              {c}
                            </option>
                          ))}
                        </select>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="button"
              disabled={busy}
              onClick={handleCreateSession}
              className="px-4 py-2.5 rounded-xl bg-[#10271F] text-[#A3E635] text-xs font-extrabold inline-flex items-center gap-2 disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5" />
              {busy ? 'Initializing & Preprocessing...' : 'Initialize Session & Run Stage B Cleaning'}
            </button>
          </div>
        </div>
      )}

      {/* STAGE B: DATA QUALITY & PREPROCESSING */}
      {stage === 'B' && prep && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <StatCard label="Raw Rows" value={prep.before_after.raw_rows.toLocaleString()} />
            <StatCard label="Cleaned Rows" value={prep.before_after.cleaned_rows.toLocaleString()} accent />
            <StatCard label="Uniquely Removed" value={prep.uniquely_removed_rows.toLocaleString()} />
            <StatCard label="Overlapping Flags" value={prep.overlapping_anomaly_rows.toLocaleString()} />
            <StatCard label="Clean Baskets" value={prep.before_after.cleaned_transactions.toLocaleString()} />
            <StatCard label="Retention %" value={`${prep.before_after.retention_pct}%`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-2.5">
              <h3 className="text-sm font-extrabold text-[#10271F]">Anomaly Counts (Individual vs Unique Removals)</h3>
              <p className="text-[11px] text-[#525E57]">
                Rows may trigger multiple flags; <strong>{prep.uniquely_removed_rows}</strong> unique rows were dropped ({prep.overlapping_anomaly_rows} overlapped).
              </p>
              <div className="divide-y divide-[#F0F2EE] text-xs">
                {Object.entries(prep.anomaly_counts).map(([k, v]) => (
                  <div key={k} className="py-1.5 flex justify-between">
                    <span className="text-[#525E57] font-mono">{k}</span>
                    <strong className="text-[#10271F]">{v}</strong>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-2.5">
              <h3 className="text-sm font-extrabold text-[#10271F]">Cleaning Decisions &amp; Attribute Availability</h3>
              <ul className="space-y-1 text-xs text-[#525E57] list-disc pl-4">
                {prep.cleaning_rules_applied.map((rule, idx) => (
                  <li key={idx}>{rule}</li>
                ))}
              </ul>
              <div className="flex flex-wrap gap-1.5 pt-2">
                {Object.entries(prep.attribute_availability).map(([k, ok]) => (
                  <span
                    key={k}
                    className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      ok ? 'bg-[#E6F4EA] text-[#15803D]' : 'bg-amber-50 text-amber-800'
                    }`}
                  >
                    {k}: {ok ? 'YES' : 'UNAVAILABLE'}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setPreviewMode('cleaned')}
                  className={`px-3 py-1 rounded-lg text-xs font-bold ${previewMode === 'cleaned' ? 'bg-[#10271F] text-[#A3E635]' : 'bg-[#FAFAF5] text-[#18201B]'}`}
                >
                  Cleaned Preview (15 rows)
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewMode('raw')}
                  className={`px-3 py-1 rounded-lg text-xs font-bold ${previewMode === 'raw' ? 'bg-[#10271F] text-[#A3E635]' : 'bg-[#FAFAF5] text-[#18201B]'}`}
                >
                  Raw Preview (15 rows)
                </button>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => downloadBlob(`/admin/research-lab/sessions/${session.session_id}/export?type=cleaned_csv`, `cleaned_${session.session_id}.csv`)}
                  className="px-3 py-1.5 rounded-lg border border-[#D4DDD7] text-xs font-bold inline-flex items-center gap-1"
                >
                  <Download className="w-3.5 h-3.5" /> Cleaned CSV
                </button>
                <button
                  type="button"
                  onClick={() => setStage('C')}
                  className="px-3 py-1.5 rounded-lg bg-[#10271F] text-[#A3E635] text-xs font-bold"
                >
                  Proceed to Stage C (EDA) &rarr;
                </button>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-[11px]">
                <thead>
                  <tr className="border-b border-[#E5E7E3] text-[#525E57]">
                    {Object.keys((previewMode === 'cleaned' ? prep.cleaned_preview : prep.raw_preview)[0] || {}).map((col) => (
                      <th key={col} className="py-1.5 pr-3 font-bold whitespace-nowrap">{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F0F2EE]">
                  {(previewMode === 'cleaned' ? prep.cleaned_preview : prep.raw_preview).map((row, idx) => (
                    <tr key={idx}>
                      {Object.values(row).map((val, cIdx) => (
                        <td key={cIdx} className="py-1.5 pr-3 whitespace-nowrap text-[#18201B]">{String(val)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* STAGE C: EXPLORATORY DATA ANALYSIS */}
      {stage === 'C' && eda && (
        <div className="space-y-4">
          {eda.available ? (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                <StatCard label="Transactions" value={eda.summary.total_transactions.toLocaleString()} accent />
                <StatCard label="Line Items" value={eda.summary.total_line_items.toLocaleString()} />
                <StatCard label="Unique Products" value={eda.summary.unique_products.toLocaleString()} />
                <StatCard label="Avg Basket Size" value={eda.summary.avg_basket_size} />
                <StatCard label="Median Basket" value={eda.summary.median_basket_size} />
                <StatCard label="Max Basket" value={eda.summary.max_basket_size} />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-2.5">
                  <h3 className="text-sm font-extrabold text-[#10271F] flex items-center gap-1.5">
                    <BarChart3 className="w-4 h-4" /> Top Frequent Products
                  </h3>
                  <div className="space-y-2">
                    {eda.top_products.slice(0, 10).map((p) => (
                      <div key={p.product_id} className="text-xs">
                        <div className="flex justify-between mb-0.5">
                          <span className="font-semibold text-[#10271F] truncate">{p.product_name} ({p.product_id})</span>
                          <span className="font-mono text-[#525E57]">{p.transaction_count} tx ({p.support_pct}%)</span>
                        </div>
                        <div className="w-full h-2 bg-[#F0F2EE] rounded-full overflow-hidden">
                          <div className="h-full bg-[#10271F]" style={{ width: `${Math.min(100, p.support_pct)}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
                  <h3 className="text-sm font-extrabold text-[#10271F]">Availability-Aware EDA Dimensions</h3>
                  <div className="p-3 rounded-xl bg-[#FAFAF5] border border-[#E5E7E3] text-xs space-y-1">
                    <div className="font-bold text-[#10271F]">Customer Behavior</div>
                    {eda.customer_behavior.available ? (
                      <div className="text-[#525E57]">
                        Unique customers: <strong>{eda.customer_behavior.unique_customers}</strong> &bull; Avg orders/customer:{' '}
                        <strong>{eda.customer_behavior.avg_orders_per_customer}</strong> &bull; Repeat:{' '}
                        <strong>{eda.customer_behavior.repeat_customer_pct}%</strong>
                      </div>
                    ) : (
                      <div className="text-amber-800">{eda.customer_behavior.message}</div>
                    )}
                  </div>
                  <div className="p-3 rounded-xl bg-[#FAFAF5] border border-[#E5E7E3] text-xs space-y-1">
                    <div className="font-bold text-[#10271F]">Temporal Patterns</div>
                    {eda.temporal_patterns.available ? (
                      <div className="flex flex-wrap gap-2">
                        {eda.temporal_patterns.by_period.map((tp) => (
                          <span key={tp.period} className="px-2 py-0.5 rounded bg-white border border-[#E5E7E3]">
                            {tp.period}: <strong>{tp.transactions}</strong>
                          </span>
                        ))}
                      </div>
                    ) : (
                      <div className="text-amber-800">{eda.temporal_patterns.message}</div>
                    )}
                  </div>
                  <div className="p-3 rounded-xl bg-[#FAFAF5] border border-[#E5E7E3] text-xs space-y-1">
                    <div className="font-bold text-[#10271F]">Revenue &amp; Profitability</div>
                    {eda.revenue_profitability.available ? (
                      <div className="text-[#525E57]">
                        Total Revenue: <strong>{eda.revenue_profitability.total_revenue}</strong> &bull; Avg Order Value:{' '}
                        <strong>{eda.revenue_profitability.avg_order_value}</strong>
                        {eda.revenue_profitability.margin_available && (
                          <> &bull; Gross Margin: <strong>{eda.revenue_profitability.gross_margin_pct}%</strong></>
                        )}
                      </div>
                    ) : (
                      <div className="text-amber-800">{eda.revenue_profitability.message}</div>
                    )}
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-6 text-xs text-amber-800">{eda.message}</div>
          )}
        </div>
      )}

      {/* STAGE D: INTERACTIVE ASSOCIATION RULE MINING */}
      {stage === 'D' && (
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-extrabold text-[#10271F] flex items-center gap-1.5">
                <GitMerge className="w-4 h-4" /> Stage D — Live FP-Growth &amp; ECLAT Mining Controls
              </h3>
              <button
                type="button"
                disabled={busy}
                onClick={handleRunMining}
                className="px-4 py-2 rounded-xl bg-[#10271F] text-[#A3E635] text-xs font-extrabold inline-flex items-center gap-1.5 disabled:opacity-50"
              >
                <Play className="w-3.5 h-3.5" /> {busy ? 'Mining...' : 'Run Association Mining'}
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Algorithm</label>
                <select
                  value={algorithm}
                  onChange={(e) => setAlgorithm(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5 bg-white"
                >
                  <option value="both">Both (Parity Check)</option>
                  <option value="fp_growth">FP-Growth Only</option>
                  <option value="eclat">ECLAT Only</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Min Support</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.005"
                  max="1"
                  value={minSupport}
                  onChange={(e) => setMinSupport(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Min Confidence</label>
                <input
                  type="number"
                  step="0.05"
                  min="0"
                  max="1"
                  value={minConfidence}
                  onChange={(e) => setMinConfidence(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Min Lift</label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  value={minLift}
                  onChange={(e) => setMinLift(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Max Itemset Size</label>
                <input
                  type="number"
                  min="2"
                  max="5"
                  value={maxItemsetSize}
                  onChange={(e) => setMaxItemsetSize(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Max Antecedent</label>
                <input
                  type="number"
                  min="1"
                  max="4"
                  value={maxAntecedentSize}
                  onChange={(e) => setMaxAntecedentSize(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5"
                />
              </div>
            </div>
          </div>

          {miningRes && (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <StatCard label="Total Baskets" value={miningRes.total_baskets?.toLocaleString() || 0} />
                <StatCard label="Frequent Itemsets" value={miningRes.itemset_count?.toLocaleString() || 0} accent />
                <StatCard label="Association Rules" value={miningRes.rule_count?.toLocaleString() || 0} accent />
                <StatCard
                  label="Measured Runtime"
                  value={Object.entries(miningRes.runtimes_ms || {})
                    .map(([k, v]) => `${k === 'fp_growth' ? 'FP' : 'EC'}: ${v}ms`)
                    .join(' | ')}
                />
              </div>

              {miningRes.parity && (
                <div className="bg-[#FAFAF5] border border-[#D4DDD7] rounded-xl px-4 py-2.5 text-xs flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-[#10271F] inline-flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4 text-[#15803D]" />
                    FP-Growth vs ECLAT Parity: Itemsets Match = {miningRes.parity.itemset_exact_match ? 'EXACT MATCH' : 'DIFF'} ({miningRes.parity.fpgrowth_itemsets} vs {miningRes.parity.eclat_itemsets}) &bull; Rules Match = {miningRes.parity.rule_exact_match ? 'EXACT MATCH' : 'DIFF'} ({miningRes.parity.fpgrowth_rules} vs {miningRes.parity.eclat_rules})
                  </span>
                </div>
              )}

              {miningRes.message && (
                <div className="bg-amber-50 border border-amber-200 text-amber-800 rounded-xl px-4 py-2.5 text-xs">
                  {miningRes.message}
                </div>
              )}

              <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setRuleView('rules')}
                      className={`px-3 py-1 rounded-lg text-xs font-bold ${ruleView === 'rules' ? 'bg-[#10271F] text-[#A3E635]' : 'bg-[#FAFAF5]'}`}
                    >
                      Rules ({filteredRules.length})
                    </button>
                    <button
                      type="button"
                      onClick={() => setRuleView('itemsets')}
                      className={`px-3 py-1 rounded-lg text-xs font-bold ${ruleView === 'itemsets' ? 'bg-[#10271F] text-[#A3E635]' : 'bg-[#FAFAF5]'}`}
                    >
                      Itemsets ({miningRes.itemsets?.length || 0})
                    </button>
                  </div>
                  {ruleView === 'rules' && (
                    <div className="flex items-center gap-2">
                      <input
                        type="text"
                        placeholder="Search SKU or product..."
                        value={ruleSearch}
                        onChange={(e) => setRuleSearch(e.target.value)}
                        className="border border-[#D4DDD7] rounded-lg px-2.5 py-1 text-xs"
                      />
                      <select
                        value={ruleSort}
                        onChange={(e) => setRuleSort(e.target.value)}
                        className="border border-[#D4DDD7] rounded-lg px-2 py-1 text-xs bg-white"
                      >
                        <option value="lift">Sort: Lift</option>
                        <option value="confidence">Sort: Confidence</option>
                        <option value="support">Sort: Support</option>
                      </select>
                    </div>
                  )}
                </div>

                {ruleView === 'rules' ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-[#E5E7E3] text-[#525E57]">
                          <th className="py-2 pr-3">Antecedent</th>
                          <th className="py-2 pr-3">Consequent</th>
                          <th className="py-2 pr-3">Support</th>
                          <th className="py-2 pr-3">Confidence</th>
                          <th className="py-2 pr-3">Lift</th>
                          <th className="py-2 pr-3">Count</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#F0F2EE]">
                        {filteredRules.slice(0, 50).map((r) => (
                          <tr key={r.rule_id}>
                            <td className="py-2 pr-3 font-semibold text-[#10271F]">
                              {r.antecedent_names.join(' + ')} <span className="text-[10px] text-[#525E57] font-mono">({r.antecedent.join(', ')})</span>
                            </td>
                            <td className="py-2 pr-3 font-semibold text-[#15803D]">
                              {r.consequent_names.join(' + ')} <span className="text-[10px] text-[#525E57] font-mono">({r.consequent.join(', ')})</span>
                            </td>
                            <td className="py-2 pr-3 font-mono">{(r.support * 100).toFixed(2)}%</td>
                            <td className="py-2 pr-3 font-mono">{(r.confidence * 100).toFixed(1)}%</td>
                            <td className="py-2 pr-3 font-mono font-bold">{r.lift.toFixed(2)}x</td>
                            <td className="py-2 pr-3 font-mono">{r.support_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-[#E5E7E3] text-[#525E57]">
                          <th className="py-2 pr-3">Itemset</th>
                          <th className="py-2 pr-3">Length</th>
                          <th className="py-2 pr-3">Support Count</th>
                          <th className="py-2 pr-3">Support</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#F0F2EE]">
                        {(miningRes.itemsets || []).slice(0, 50).map((it, idx) => (
                          <tr key={idx}>
                            <td className="py-2 pr-3 font-semibold text-[#10271F]">{it.item_names.join(' + ')}</td>
                            <td className="py-2 pr-3 font-mono">{it.length}</td>
                            <td className="py-2 pr-3 font-mono">{it.support_count}</td>
                            <td className="py-2 pr-3 font-mono">{(it.support * 100).toFixed(2)}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      )}

      {/* STAGE E: CUSTOMER & TEMPORAL INTELLIGENCE */}
      {stage === 'E' && intel && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
            <h3 className="text-sm font-extrabold text-[#10271F] flex items-center gap-1.5">
              <Users className="w-4 h-4" /> Customer RFM &amp; Segmentation
            </h3>
            {intel.customer_intelligence.available ? (
              <>
                <div className="flex flex-wrap gap-2">
                  {intel.customer_intelligence.segment_summary.map((seg) => (
                    <span key={seg.segment} className="px-2.5 py-1 rounded-xl bg-[#FAFAF5] border border-[#E5E7E3] text-xs font-bold">
                      {seg.segment}: {seg.customers}
                    </span>
                  ))}
                </div>
                <div className="overflow-x-auto max-h-72">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#E5E7E3] text-[#525E57]">
                        <th className="py-1.5 pr-2">Customer</th>
                        <th className="py-1.5 pr-2">Segment</th>
                        <th className="py-1.5 pr-2">Orders</th>
                        <th className="py-1.5 pr-2">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#F0F2EE]">
                      {intel.customer_intelligence.customers.slice(0, 20).map((c) => (
                        <tr key={c.customer_id}>
                          <td className="py-1.5 pr-2 font-mono font-bold text-[#10271F]">{c.customer_id}</td>
                          <td className="py-1.5 pr-2">{c.segment}</td>
                          <td className="py-1.5 pr-2">{c.order_count}</td>
                          <td className="py-1.5 pr-2">
                            <button
                              type="button"
                              onClick={() => {
                                setSelectedCustomerId(c.customer_id);
                                setStage('F');
                              }}
                              className="text-[11px] font-bold text-[#15803D] hover:underline"
                            >
                              Use in Stage F
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <div className="text-xs text-amber-800 bg-amber-50 rounded-xl p-3">{intel.customer_intelligence.message}</div>
            )}
          </div>

          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
            <h3 className="text-sm font-extrabold text-[#10271F] flex items-center gap-1.5">
              <Clock className="w-4 h-4" /> Temporal Context Intelligence
            </h3>
            {intel.temporal_intelligence.available ? (
              <div className="space-y-2">
                {Object.entries(intel.temporal_intelligence.periods).map(([period, info]) => (
                  <div key={period} className="p-2.5 rounded-xl bg-[#FAFAF5] border border-[#E5E7E3] text-xs">
                    <div className="flex justify-between font-bold text-[#10271F]">
                      <span>{period}</span>
                      <span>{info.transactions} tx</span>
                    </div>
                    <div className="text-[11px] text-[#525E57] mt-0.5">
                      Top: {info.top_products.map((p) => `${p.product_id} (${p.count})`).join(', ') || 'None'}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-xs text-amber-800 bg-amber-50 rounded-xl p-3">{intel.temporal_intelligence.message}</div>
            )}
          </div>
        </div>
      )}

      {/* STAGE F: TRADITIONAL VS ENHANCED BVS RECOMMENDATION LAB */}
      {stage === 'F' && (
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-extrabold text-[#10271F] flex items-center gap-1.5">
                <Sliders className="w-4 h-4" /> Stage F — Traditional vs Enhanced BVS Ranking
              </h3>
              <button
                type="button"
                disabled={busy}
                onClick={handleGenerateRecommendations}
                className="px-4 py-2 rounded-xl bg-[#10271F] text-[#A3E635] text-xs font-extrabold inline-flex items-center gap-1.5 disabled:opacity-50"
              >
                <Sparkles className="w-3.5 h-3.5" /> {busy ? 'Scoring...' : 'Generate Recommendations'}
              </button>
            </div>

            {eda?.top_products && (
              <div className="flex flex-wrap gap-1.5">
                {eda.top_products.slice(0, 8).map((p) => (
                  <button
                    key={p.product_id}
                    type="button"
                    onClick={() => {
                      const cur = basketInput.split(',').map((s) => s.trim()).filter(Boolean);
                      if (!cur.includes(p.product_id)) setBasketInput([...cur, p.product_id].join(', '));
                    }}
                    className="px-2 py-1 rounded-lg bg-[#FAFAF5] border border-[#D4DDD7] text-[11px] font-semibold hover:bg-[#E6F4EA]"
                  >
                    + {p.product_id} ({p.product_name.slice(0, 20)})
                  </button>
                ))}
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 text-xs">
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Basket Product IDs (comma-separated)</label>
                <input
                  type="text"
                  value={basketInput}
                  onChange={(e) => setBasketInput(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Anonymized Customer Profile</label>
                <select
                  value={selectedCustomerId}
                  onChange={(e) => setSelectedCustomerId(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5 bg-white"
                >
                  <option value="">Anonymous / Cold-Start</option>
                  {(intel?.customer_intelligence?.customers || []).map((c) => (
                    <option key={c.customer_id} value={c.customer_id}>
                      {c.customer_id} ({c.segment}, {c.order_count} orders)
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Time Context</label>
                <select
                  value={timePeriod}
                  onChange={(e) => setTimePeriod(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5 bg-white"
                >
                  <option value="">No Time Context</option>
                  <option value="MORNING">MORNING</option>
                  <option value="AFTERNOON">AFTERNOON</option>
                  <option value="EVENING">EVENING</option>
                  <option value="NIGHT">NIGHT</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">BVS Weight Profile</label>
                <select
                  value={weightProfile}
                  onChange={(e) => setWeightProfile(e.target.value)}
                  className="w-full border border-[#D4DDD7] rounded-lg px-2 py-1.5 bg-white"
                >
                  <option value="balanced">Balanced</option>
                  <option value="relevance_oriented">Relevance-Oriented</option>
                  <option value="business_oriented">Business / Margin-Oriented</option>
                  <option value="discovery_oriented">Discovery / Novelty-Oriented</option>
                </select>
              </div>
            </div>
          </div>

          {recRes && (
            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
              {recRes.message && <p className="text-xs text-amber-800">{recRes.message}</p>}
              {recRes.recommendations?.length > 0 && (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#E5E7E3] text-[#525E57]">
                        <th className="py-2 pr-3">BVS Rank</th>
                        <th className="py-2 pr-3">Trad Rank</th>
                        <th className="py-2 pr-3">Recommended Product</th>
                        <th className="py-2 pr-3">BVS / 100</th>
                        <th className="py-2 pr-3">Conf / Lift</th>
                        <th className="py-2 pr-3">Components (A / R / P / N / T)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#F0F2EE]">
                      {recRes.recommendations.map((rec) => (
                        <tr key={rec.product_id}>
                          <td className="py-2 pr-3 font-extrabold text-[#10271F]">#{rec.bvs_rank}</td>
                          <td className="py-2 pr-3 font-mono">
                            #{rec.traditional_rank}
                            {rec.rank_delta !== 0 && (
                              <span className={`ml-1 text-[10px] font-bold ${rec.rank_delta > 0 ? 'text-[#15803D]' : 'text-amber-700'}`}>
                                ({rec.rank_delta > 0 ? `+${rec.rank_delta}` : rec.rank_delta})
                              </span>
                            )}
                          </td>
                          <td className="py-2 pr-3">
                            <div className="font-bold text-[#10271F]">{rec.product_name}</div>
                            <div className="text-[10px] text-[#525E57]">{rec.explanation}</div>
                          </td>
                          <td className="py-2 pr-3 font-mono font-extrabold text-[#15803D]">{rec.bvs_100}</td>
                          <td className="py-2 pr-3 font-mono">{(rec.confidence * 100).toFixed(1)}% / {rec.lift.toFixed(2)}x</td>
                          <td className="py-2 pr-3 font-mono text-[11px]">
                            A:{rec.components.association_strength ?? 'N/A'} | R:{rec.components.customer_relevance ?? 'N/A'} | P:{rec.components.profitability ?? 'N/A'} | N:{rec.components.novelty ?? 'N/A'} | T:{rec.components.temporal_relevance ?? 'N/A'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* STAGE G: EXPORT & REPRODUCIBILITY */}
      {stage === 'G' && session && (
        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-4">
          <div className="flex items-start justify-between gap-3 flex-wrap">
            <div className="min-w-0 max-w-full">
              <h3 className="text-sm font-extrabold text-[#10271F] flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 shrink-0 text-[#15803D]" /> Stage G — Reproducible Research Exports &amp; Manifest
              </h3>
              <p className="text-xs text-[#525E57] mt-0.5 break-all">
                Dataset SHA-256 Fingerprint: <code className="font-mono text-[#10271F] break-all">{session.dataset_sha256}</code>
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {[
              { type: 'cleaned_csv', label: 'Cleaned Transactions (CSV)', ext: 'csv' },
              { type: 'preprocessing_json', label: 'Preprocessing Summary (JSON)', ext: 'json' },
              { type: 'itemsets_csv', label: 'Frequent Itemsets (CSV)', ext: 'csv' },
              { type: 'rules_csv', label: 'Association Rules (CSV)', ext: 'csv' },
              { type: 'recommendations_json', label: 'BVS Recommendations (JSON)', ext: 'json' },
              { type: 'manifest_json', label: 'Experiment Manifest (JSON)', ext: 'json' },
            ].map((exp) => (
              <button
                key={exp.type}
                type="button"
                onClick={() =>
                  downloadBlob(
                    `/admin/research-lab/sessions/${session.session_id}/export?type=${exp.type}`,
                    `basketiq_lab_${session.session_id}_${exp.type}.${exp.ext}`
                  )
                }
                className="p-3 rounded-xl border border-[#D4DDD7] bg-[#FAFAF5] hover:bg-[#E6F4EA] text-left flex items-center justify-between text-xs font-bold text-[#10271F]"
              >
                <span className="inline-flex items-center gap-2">
                  <FileSpreadsheet className="w-4 h-4 text-[#15803D]" /> {exp.label}
                </span>
                <Download className="w-4 h-4" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
