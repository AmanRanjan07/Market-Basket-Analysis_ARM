import React, { useState, useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  ShieldCheck,
  LayoutDashboard,
  Database,
  GitMerge,
  Users,
  Clock,
  Sliders,
  Award,
  Bot,
  Package,
  ShoppingBag,
  Plus,
  RefreshCw,
  FlaskConical,
  Upload,
  Filter,
  BarChart3,
  Cpu,
  TrendingUp,
  Activity,
  Sparkles,
  ArrowRight,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { formatINR } from '../utils/currency';
import { OverviewTab } from '../components/analytics/OverviewTab';
import { ResearchLabTab } from '../components/analytics/ResearchLabTab';
import { DataIntelligenceTab } from '../components/analytics/DataIntelligenceTab';
import { AssociationMiningTab } from '../components/analytics/AssociationMiningTab';
import { CustomerIntelligenceTab } from '../components/analytics/CustomerIntelligenceTab';
import { TemporalIntelligenceTab } from '../components/analytics/TemporalIntelligenceTab';
import { BvsLaboratoryTab } from '../components/analytics/BvsLaboratoryTab';
import { ResearchEvaluationTab } from '../components/analytics/ResearchEvaluationTab';
import { AssistantAnalyticsTab } from '../components/analytics/AssistantAnalyticsTab';

const NAV_ITEMS = [
  { id: 'overview', label: '1. Analytics Overview', group: 'Research', icon: LayoutDashboard },
  { id: 'dataset_upload', label: '2. Dataset Upload & Inspection', group: 'Research', icon: Upload },
  { id: 'preprocessing', label: '3. Data Preprocessing', group: 'Research', icon: Filter },
  { id: 'eda', label: '4. Exploratory Data Analysis', group: 'Research', icon: BarChart3 },
  { id: 'fp_growth', label: '5. FP-Growth Analysis', group: 'Research', icon: Cpu },
  { id: 'eclat', label: '6. ECLAT Analysis', group: 'Research', icon: Cpu },
  { id: 'mining', label: '7. Association Rule Explorer', group: 'Research', icon: GitMerge },
  { id: 'customers', label: '8. Customer Segmentation (RFM & K-Means)', group: 'Research', icon: Users },
  { id: 'temporal', label: '9. Temporal Purchasing Analysis', group: 'Research', icon: Clock },
  { id: 'profitability', label: '10. Profitability Analysis', group: 'Research', icon: TrendingUp },
  { id: 'stability', label: '11. Association Stability Analysis', group: 'Research', icon: Activity },
  { id: 'novelty', label: '12. Recommendation Novelty Analysis', group: 'Research', icon: Sparkles },
  { id: 'bvs_lab', label: '13. Business Value Score & Explainability', group: 'Research', icon: Sliders },
  { id: 'research', label: '14. Traditional vs. Enhanced MBA Evaluation', group: 'Research', icon: Award },
  { id: 'supermarket_demo', label: '15. Supermarket Demonstration', group: 'Research', icon: ShoppingBag },
  { id: 'assistant', label: 'Assistant Telemetry', group: 'Operations', icon: Bot },
  { id: 'products', label: 'Catalogue & Stock', group: 'Operations', icon: Package },
  { id: 'orders', label: 'Orders Fulfillment', group: 'Operations', icon: ShoppingBag },
];

const TAB_ALIASES = {
  research_lab: 'dataset_upload',
  data_quality: 'preprocessing',
  rule_explorer: 'mining',
};

const resolveTabId = (raw) => {
  if (!raw) return 'overview';
  const mapped = TAB_ALIASES[raw] || raw;
  return NAV_ITEMS.some((i) => i.id === mapped) ? mapped : 'overview';
};

export const AdminDashboardPage = () => {
  const [searchParams] = useSearchParams();
  const [stats, setStats] = useState(null);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState(() => resolveTabId(searchParams.get('tab')));
  const [datasetId, setDatasetId] = useState('basketiq_synthetic');
  const [exportNotice, setExportNotice] = useState('');
  const [modelStatus, setModelStatus] = useState(null);
  const [modelBusy, setModelBusy] = useState(false);
  const isOfflineReadOnly =
    typeof window !== 'undefined' && Boolean(window.__BASKETIQ_OFFLINE_ADMIN__);

  // New Product Modal
  const [showAddModal, setShowAddModal] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newCategoryId, setNewCategoryId] = useState(1);
  const [newBrand, setNewBrand] = useState('BasketIQ Fresh');
  const [newPrice, setNewPrice] = useState('50.00');
  const [newUnit, setNewUnit] = useState('1 kg');
  const [newStock, setNewStock] = useState('100');
  const [newImageUrl, setNewImageUrl] = useState('/images/products/placeholder.svg');

  const loadAdminData = async () => {
    setLoading(true);
    try {
      const [statsRes, prodRes, catRes, ordersRes] = await Promise.all([
        apiClient.get('/admin/analytics'),
        apiClient.get('/products?size=50'),
        apiClient.get('/categories'),
        apiClient.get('/admin/orders?size=20'),
      ]);

      if (statsRes.data.success) setStats(statsRes.data.data);
      if (prodRes.data.success) setProducts(prodRes.data.data.content);
      if (catRes.data.success) setCategories(catRes.data.data);
      if (ordersRes.data.success) setOrders(ordersRes.data.data.content);
      if (!isOfflineReadOnly) {
        apiClient.get('/admin/models/status').then((r) => {
          if (r.data?.success && r.data?.data?.available) setModelStatus(r.data.data.data);
        }).catch(() => {});
      }
    } catch (err) {
      console.error('Failed to load operational admin data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const requestedTab = searchParams.get('tab');
    if (requestedTab) {
      setActiveTab(resolveTabId(requestedTab));
    }
  }, [searchParams]);

  useEffect(() => {
    loadAdminData();
  }, []);

  const handleExport = async (type) => {
    try {
      setExportNotice(`Preparing ${type} export...`);
      const res = await apiClient.get('/admin/analytics/export', {
        params: { type, datasetId },
        responseType: 'blob',
      });
      const ext = type === 'research_summary_json' ? 'json' : 'csv';
      const filename = `basketiq_${datasetId}_${type.replace('_csv', '').replace('_json', '')}.${ext}`;
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      setExportNotice(`Downloaded ${filename}`);
      setTimeout(() => setExportNotice(''), 3500);
    } catch (err) {
      setExportNotice('Export failed — verify AI service connectivity.');
      setTimeout(() => setExportNotice(''), 4000);
    }
  };

  const handleUpdateStock = async (productId, newStockQty) => {
    if (isOfflineReadOnly) return;
    try {
      const res = await apiClient.patch(`/admin/products/${productId}/stock?stock=${newStockQty}`);
      if (res.data.success) {
        setProducts(products.map((p) => (p.id === productId ? { ...p, stockQuantity: newStockQty } : p)));
      }
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to update stock');
    }
  };

  const handleAddProduct = async (e) => {
    e.preventDefault();
    if (isOfflineReadOnly) return;
    try {
      const res = await apiClient.post('/admin/products', {
        name: newName.trim(),
        description: newDesc.trim(),
        categoryId: newCategoryId,
        brand: newBrand.trim(),
        price: parseFloat(newPrice),
        unit: newUnit.trim(),
        stockQuantity: parseInt(newStock, 10),
        imageUrl: newImageUrl.trim(),
      });

      if (res.data.success && res.data.data) {
        setProducts([res.data.data, ...products]);
        setShowAddModal(false);
        setNewName('');
        alert('Product added successfully to catalogue!');
      }
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to create product');
    }
  };

  const handleUpdateOrderStatus = async (orderId, nextStatus) => {
    if (isOfflineReadOnly) return;
    try {
      const res = await apiClient.patch(`/admin/orders/${orderId}/status?status=${nextStatus}`);
      if (res.data.success) {
        setOrders(orders.map((o) => (o.id === orderId ? { ...o, orderStatus: nextStatus } : o)));
      }
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to transition order status');
    }
  };

  if (loading) {
    return (
      <div className="py-20 flex justify-center">
        <div className="w-10 h-10 border-4 border-[#10271F] border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <>
    <div className="pb-16 space-y-6">
      {/* Top Executive Intelligence Header */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 shadow-2xs flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div className="flex items-start sm:items-center gap-3.5">
          <div className="w-11 h-11 rounded-2xl bg-[#10271F] text-[#A3E635] flex items-center justify-center shrink-0">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl sm:text-2xl font-extrabold text-[#10271F] tracking-tight">
                BasketIQ Retail Intelligence Dashboard
              </h1>
              <span className="px-2 py-0.5 rounded-full bg-[#F4F2EA] border border-[#D8DDD5] text-[10px] font-extrabold text-[#10271F] uppercase">
                DSCI-07 · Phase 9 Research Console
              </span>
            </div>
            <p className="text-xs text-[#525E57] mt-0.5">
              Association mining, customer segmentation, temporal rhythms, interactive BVS simulation, and store operations.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          {isOfflineReadOnly && (
            <span className="px-2.5 py-1 rounded-lg bg-amber-100 border border-amber-300 text-amber-950 text-[11px] font-extrabold">
              Offline Presentation Mode (Read-Only)
            </span>
          )}
          {exportNotice && (
            <span className="px-2.5 py-1 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-[11px] font-bold">
              {exportNotice}
            </span>
          )}
          <select
            aria-label="Global research dataset selector"
            value={datasetId}
            onChange={(e) => setDatasetId(e.target.value)}
            className="px-3 py-2 rounded-xl border border-[#D8DDD5] bg-[#FAFAF5] font-bold text-[#10271F]"
          >
            <option value="basketiq_synthetic">Dataset C: BasketIQ Synthetic (9,525 · INR ₹)</option>
            <option value="uci_online_retail_ii">Dataset B: UCI Online Retail II (39,516 · GBP £)</option>
            <option value="legacy_instacart">Dataset A: Legacy Cross-Check (300 · Sequence)</option>
          </select>

          {activeTab === 'products' && !isOfflineReadOnly && (
            <button
              type="button"
              onClick={() => setShowAddModal(true)}
              className="px-3.5 py-2 rounded-xl bg-[#1B4D3E] hover:bg-[#10271F] text-white font-bold inline-flex items-center gap-1"
            >
              <Plus className="w-4 h-4" /> Add Product
            </button>
          )}
        </div>
      </div>

      {/* Main Responsive Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Sidebar Navigation (horizontal pills <lg, fixed card rail lg+) */}
        <aside className="lg:col-span-3 bg-white rounded-2xl border border-[#E5E7E3] p-3 lg:sticky lg:top-20 space-y-3">
          <div>
            <span className="text-[10px] font-extrabold uppercase tracking-wider text-[#525E57] px-2.5 block mb-1.5">
              Research &amp; Analytics
            </span>
            <div className="flex lg:flex-col gap-1 overflow-x-auto pb-1 lg:pb-0">
              {NAV_ITEMS.filter((i) => i.group === 'Research').map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveTab(item.id)}
                    className={`shrink-0 lg:w-full flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold transition-colors text-left ${
                      active ? 'bg-[#10271F] text-[#A3E635]' : 'text-[#18201B] hover:bg-[#F4F2EA]'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="border-t border-[#E5E7E3] pt-3">
            <span className="text-[10px] font-extrabold uppercase tracking-wider text-[#525E57] px-2.5 block mb-1.5">
              Store Operations
            </span>
            <div className="flex lg:flex-col gap-1 overflow-x-auto pb-1 lg:pb-0">
              {NAV_ITEMS.filter((i) => i.group === 'Operations').map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveTab(item.id)}
                    className={`shrink-0 lg:w-full flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold transition-colors text-left ${
                      active ? 'bg-[#10271F] text-[#A3E635]' : 'text-[#18201B] hover:bg-[#F4F2EA]'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Live Operational Mini-Summary */}
          <div className="hidden lg:block border-t border-[#E5E7E3] pt-3 px-2 space-y-1 text-[11px] text-[#525E57]">
            <div className="flex justify-between">
              <span>Live SKUs</span>
              <strong className="text-[#10271F]">{stats?.totalProducts ?? products.length}</strong>
            </div>
            <div className="flex justify-between">
              <span>Store Orders</span>
              <strong className="text-[#10271F]">{stats?.totalOrders ?? orders.length}</strong>
            </div>
            <div className="flex justify-between">
              <span>Store Revenue</span>
              <strong className="text-[#15803D]">{formatINR(stats?.totalRevenue ?? 0)}</strong>
            </div>
          </div>
        </aside>

        {/* Active Workspace Pane */}
        <section className="lg:col-span-9 min-w-0">
          {activeTab === 'overview' && (
            <OverviewTab datasetId={datasetId} onNavigate={(t) => setActiveTab(resolveTabId(t))} onExport={handleExport} />
          )}
          {activeTab === 'dataset_upload' && <ResearchLabTab initialStage="A" />}
          {activeTab === 'preprocessing' && (
            <div className="space-y-6">
              <ResearchLabTab initialStage="B" />
              <DataIntelligenceTab datasetId={datasetId} />
            </div>
          )}
          {activeTab === 'eda' && (
            <div className="space-y-6">
              <ResearchLabTab initialStage="C" />
              <DataIntelligenceTab datasetId={datasetId} />
            </div>
          )}
          {activeTab === 'fp_growth' && (
            <AssociationMiningTab datasetId={datasetId} onExport={handleExport} initialSubTab="benchmarks" initialAlgorithm="fp_growth" />
          )}
          {activeTab === 'eclat' && (
            <AssociationMiningTab datasetId={datasetId} onExport={handleExport} initialSubTab="benchmarks" initialAlgorithm="eclat" />
          )}
          {activeTab === 'mining' && (
            <AssociationMiningTab datasetId={datasetId} onExport={handleExport} initialSubTab="rules" initialAlgorithm="fp_growth" />
          )}
          {activeTab === 'customers' && <CustomerIntelligenceTab datasetId={datasetId} onExport={handleExport} />}
          {activeTab === 'temporal' && <TemporalIntelligenceTab datasetId={datasetId} onExport={handleExport} />}
          {activeTab === 'profitability' && (
            <div className="space-y-6">
              <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5">
                <h2 className="text-base font-extrabold text-[#10271F]">Profitability Analysis (BVS Factor P · 15%)</h2>
                <p className="text-xs text-[#525E57] mt-1">
                  Evaluates unit gross profit (₹) and gross margin ratio across Dataset C synthetic cost proxies. UCI Online Retail II omits wholesale costs and automatically renormalizes BVS weights.
                </p>
              </div>
              <BvsLaboratoryTab datasetId={datasetId} onExport={handleExport} />
            </div>
          )}
          {activeTab === 'stability' && (
            <div className="space-y-6">
              <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5">
                <h2 className="text-base font-extrabold text-[#10271F]">Association Stability Analysis (BVS Factor S · 10%)</h2>
                <p className="text-xs text-[#525E57] mt-1">
                  Measures cross-window coverage, confidence consistency, and positive lift persistence across 4 chronological windows.
                </p>
              </div>
              <TemporalIntelligenceTab datasetId={datasetId} onExport={handleExport} />
            </div>
          )}
          {activeTab === 'novelty' && (
            <div className="space-y-6">
              <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5">
                <h2 className="text-base font-extrabold text-[#10271F]">Recommendation Novelty Analysis (BVS Factor N · 10%)</h2>
                <p className="text-xs text-[#525E57] mt-1">
                  Uses Laplace-smoothed self-information (-log2 p(item)) to balance staple relevance against non-obvious catalogue discovery.
                </p>
              </div>
              <BvsLaboratoryTab datasetId={datasetId} onExport={handleExport} />
            </div>
          )}
          {activeTab === 'bvs_lab' && <BvsLaboratoryTab datasetId={datasetId} onExport={handleExport} />}
          {activeTab === 'research' && <ResearchEvaluationTab onExport={handleExport} />}
          {activeTab === 'supermarket_demo' && (
            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-6 sm:p-8 space-y-5">
              <div className="space-y-1.5">
                <span className="text-[11px] font-extrabold uppercase tracking-wider text-[#1B4D3E]">
                  15. Applied Practical Environment
                </span>
                <h2 className="text-xl font-extrabold text-[#10271F]">
                  BasketIQ Supermarket Demonstration (/shop)
                </h2>
                <p className="text-sm text-[#525E57] max-w-2xl leading-relaxed">
                  Launch the live grocery storefront to demonstrate how mined rules, MySQL persisted order history, and BVS rankings drive real-time, explainable basket completions.
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                <Link
                  to="/shop"
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#A3E635] text-[#10271F] hover:bg-[#A3E635]/90 text-sm font-extrabold"
                >
                  <ShoppingBag className="w-4 h-4" /> Launch Supermarket (/shop) <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  to="/catalogue"
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#10271F] text-white hover:bg-[#1B4D3E] text-sm font-bold"
                >
                  Open Catalogue &amp; Basket BVS
                </Link>
              </div>
            </div>
          )}
          {activeTab === 'assistant' && <AssistantAnalyticsTab />}

          {/* Preserved Storefront Operational Tab: Products */}
          {activeTab === 'products' && !isOfflineReadOnly && (
            <div className="space-y-4">
              {/* Phase 12: Operational Model Lifecycle Panel */}
              <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-extrabold text-[#10271F]">Operational Model Lifecycle (Isolated from Frozen Research)</h2>
                    <p className="text-[11px] text-[#525E57]">
                      Ingests live completed orders into <code className="font-mono">data/artifacts/operational/</code> with atomic activation &amp; rollback.
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={modelBusy}
                      onClick={async () => {
                        setModelBusy(true);
                        try {
                          const r = await apiClient.post('/admin/models/refresh');
                          if (r.data?.data?.data) setModelStatus(r.data.data.data);
                        } finally {
                          setModelBusy(false);
                        }
                      }}
                      className="btn-primary px-3 py-1.5 rounded-xl text-xs disabled:opacity-50"
                    >
                      {modelBusy ? 'Refreshing...' : 'Refresh Operational Models'}
                    </button>
                    <button
                      type="button"
                      disabled={modelBusy || !modelStatus?.previousVersion}
                      onClick={async () => {
                        setModelBusy(true);
                        try {
                          const r = await apiClient.post('/admin/models/rollback');
                          if (r.data?.data?.data) setModelStatus(r.data.data.data);
                        } finally {
                          setModelBusy(false);
                        }
                      }}
                      className="px-3 py-1.5 rounded-xl border border-[#D4DDD7] text-xs font-semibold text-[#10271F] hover:bg-[#FAFAF5] disabled:opacity-40"
                    >
                      Rollback
                    </button>
                  </div>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-[#FAFAF5] rounded-xl p-3 border border-[#E5E7E3]">
                  <div>
                    <div className="text-[10px] text-[#525E57] uppercase">Active Version</div>
                    <div className="font-bold text-[#10271F] truncate">{modelStatus?.activeVersion || 'Research Fallback'}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-[#525E57] uppercase">Status</div>
                    <div className="font-bold text-[#10271F]">{modelStatus?.lastRefreshStatus || 'NEVER_RUN'}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-[#525E57] uppercase">Eligible Orders / Rules</div>
                    <div className="font-bold text-[#10271F]">
                      {modelStatus?.activeMetadata ? `${modelStatus.activeMetadata.eligibleTransactionCount} / ${modelStatus.activeMetadata.fpRuleCount}` : '0 / 0'}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-[#525E57] uppercase">Source Provenance</div>
                    <div className="font-bold text-[#10271F] truncate">{modelStatus?.activeMetadata?.sourceProvenance || modelStatus?.fallbackBaseline || 'basketiq_synthetic'}</div>
                  </div>
                </div>
                {modelStatus?.lastFailureReason && (
                  <p className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-1.5">
                    {modelStatus.lastFailureReason}
                  </p>
                )}
              </div>

              <div className="flex items-center justify-between bg-white rounded-2xl border border-[#E5E7E3] p-4">
                <div>
                  <h2 className="text-sm font-extrabold text-[#10271F]">Live Storefront Catalogue &amp; Inventory ({products.length} loaded)</h2>
                  <p className="text-[11px] text-[#525E57]">Real SQL product stock controls — separate from offline historical mining splits.</p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={loadAdminData}
                    className="px-3 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] text-xs font-bold inline-flex items-center gap-1"
                  >
                    <RefreshCw className="w-3.5 h-3.5" /> Refresh
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowAddModal(true)}
                    className="px-3 py-1.5 rounded-lg bg-[#10271F] text-[#A3E635] text-xs font-bold inline-flex items-center gap-1"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add Product
                  </button>
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-[#E5E7E3] overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-[#F4F2EA] border-b border-[#E5E7E3] text-[#525E57] font-extrabold uppercase text-[10px]">
                        <th className="p-3.5">Product</th>
                        <th className="p-3.5">Category</th>
                        <th className="p-3.5">Unit</th>
                        <th className="p-3.5">Price</th>
                        <th className="p-3.5">Inventory</th>
                        <th className="p-3.5">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5E7E3]">
                      {products.map((p) => (
                        <tr key={p.id} className="hover:bg-[#FAFAF5] transition-colors">
                          <td className="p-3.5 flex items-center gap-3">
                            <img src={p.imageUrl} alt={p.name} className="w-9 h-9 object-cover rounded-lg bg-[#F4F2EA]" />
                            <div>
                              <p className="font-bold text-[#10271F] truncate max-w-xs">{p.name}</p>
                              <span className="text-[10px] text-[#525E57]">{p.brand}</span>
                            </div>
                          </td>
                          <td className="p-3.5 font-semibold text-[#18201B]">{p.category?.name}</td>
                          <td className="p-3.5 font-semibold text-[#525E57]">{p.unit}</td>
                          <td className="p-3.5 font-bold text-[#10271F] tabular-nums">{formatINR(p.price)}</td>
                          <td className="p-3.5">
                            <div className="flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => handleUpdateStock(p.id, Math.max(0, p.stockQuantity - 10))}
                                className="px-2 py-0.5 rounded bg-[#F4F2EA] hover:bg-[#E5E7E3] text-[#18201B] font-bold"
                              >
                                -10
                              </button>
                              <span className="font-bold min-w-[28px] text-center tabular-nums">{p.stockQuantity}</span>
                              <button
                                type="button"
                                onClick={() => handleUpdateStock(p.id, p.stockQuantity + 10)}
                                className="px-2 py-0.5 rounded bg-[#10271F] text-[#A3E635] font-bold"
                              >
                                +10
                              </button>
                            </div>
                          </td>
                          <td className="p-3.5">
                            {p.stockQuantity > 0 ? (
                              <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 font-bold text-[10px]">
                                Available
                              </span>
                            ) : (
                              <span className="px-2.5 py-0.5 rounded-full bg-red-50 text-red-700 font-bold text-[10px]">
                                Out of Stock
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* Preserved Storefront Operational Tab: Orders */}
          {activeTab === 'orders' && (
            <div className="bg-white rounded-2xl border border-[#E5E7E3] overflow-hidden">
              <div className="px-4 py-3 bg-[#FAFAF5] border-b border-[#E5E7E3] text-xs font-extrabold text-[#10271F]">
                Live Order Fulfillment Management
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-[#F4F2EA] border-b border-[#E5E7E3] text-[#525E57] font-extrabold uppercase text-[10px]">
                      <th className="p-3.5">Order #</th>
                      <th className="p-3.5">Date</th>
                      <th className="p-3.5">Total Amount</th>
                      <th className="p-3.5">Current Status</th>
                      <th className="p-3.5">Change Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7E3]">
                    {orders.map((o) => (
                      <tr key={o.id} className="hover:bg-[#FAFAF5]">
                        <td className="p-3.5 font-bold text-[#10271F]">{o.orderNumber}</td>
                        <td className="p-3.5 text-[#525E57]">{new Date(o.createdAt).toLocaleDateString()}</td>
                        <td className="p-3.5 font-bold text-[#10271F] tabular-nums">{formatINR(o.totalAmount)}</td>
                        <td className="p-3.5">
                          <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-[#F4F2EA] text-[#10271F]">
                            {o.orderStatus}
                          </span>
                        </td>
                        <td className="p-3.5">
                          <select
                            value={o.orderStatus}
                            onChange={(e) => handleUpdateOrderStatus(o.id, e.target.value)}
                            className="px-2.5 py-1 rounded-lg border border-[#D8DDD5] text-xs font-bold bg-white"
                          >
                            <option value="PENDING_PAYMENT">PENDING_PAYMENT</option>
                            <option value="CONFIRMED">CONFIRMED</option>
                            <option value="PROCESSING">PROCESSING</option>
                            <option value="SHIPPED">SHIPPED</option>
                            <option value="DELIVERED">DELIVERED</option>
                            <option value="CANCELLED">CANCELLED</option>
                          </select>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Add Product Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-[#10271F]/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 space-y-4 shadow-2xl border border-[#E5E7E3]">
            <h3 className="text-base font-extrabold text-[#10271F]">Add New Catalogue Product</h3>

            <form onSubmit={handleAddProduct} className="space-y-3 text-xs">
              <div>
                <label className="font-bold text-[#18201B] block mb-1">Product Title</label>
                <input
                  type="text"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="e.g. Organic Kashmiri Almonds"
                  className="w-full p-2.5 rounded-xl border border-[#D8DDD5]"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-bold text-[#18201B] block mb-1">Category</label>
                  <select
                    value={newCategoryId}
                    onChange={(e) => setNewCategoryId(Number(e.target.value))}
                    className="w-full p-2.5 rounded-xl border border-[#D8DDD5]"
                  >
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="font-bold text-[#18201B] block mb-1">Brand</label>
                  <input
                    type="text"
                    value={newBrand}
                    onChange={(e) => setNewBrand(e.target.value)}
                    className="w-full p-2.5 rounded-xl border border-[#D8DDD5]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="font-bold text-[#18201B] block mb-1">Price (₹)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={newPrice}
                    onChange={(e) => setNewPrice(e.target.value)}
                    className="w-full p-2.5 rounded-xl border border-[#D8DDD5]"
                    required
                  />
                </div>
                <div>
                  <label className="font-bold text-[#18201B] block mb-1">Unit / Pack</label>
                  <input
                    type="text"
                    value={newUnit}
                    onChange={(e) => setNewUnit(e.target.value)}
                    className="w-full p-2.5 rounded-xl border border-[#D8DDD5]"
                    required
                  />
                </div>
                <div>
                  <label className="font-bold text-[#18201B] block mb-1">Stock</label>
                  <input
                    type="number"
                    value={newStock}
                    onChange={(e) => setNewStock(e.target.value)}
                    className="w-full p-2.5 rounded-xl border border-[#D8DDD5]"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="font-bold text-[#18201B] block mb-1">Image URL</label>
                <input
                  type="url"
                  value={newImageUrl}
                  onChange={(e) => setNewImageUrl(e.target.value)}
                  className="w-full p-2.5 rounded-xl border border-[#D8DDD5]"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 py-2.5 rounded-xl border border-[#D8DDD5] text-[#18201B] font-bold hover:bg-[#F4F2EA]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 py-2.5 rounded-xl bg-[#10271F] text-[#A3E635] font-extrabold hover:bg-[#1B4D3E]"
                >
                  Save Product
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
    </>
  );
};
