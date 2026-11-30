// Offline Projector Demo Fallback Resolver
// Serves pre-cached snapshots from /offline_demo/*.json ONLY when the live backend is unreachable
// or when explicit offline demo mode is enabled. Never fabricates payment or analytical values.

const snapshotCache = new Map();

async function fetchSnapshot(filename) {
  if (snapshotCache.has(filename)) {
    return snapshotCache.get(filename);
  }
  const resp = await fetch(`/offline_demo/${filename}`, { cache: 'no-store' });
  if (!resp.ok) {
    throw new Error(`Offline snapshot ${filename} not available (${resp.status})`);
  }
  const json = await resp.json();
  snapshotCache.set(filename, json);
  return json;
}

async function getAllCachedProducts() {
  const [p0, p1] = await Promise.all([
    fetchSnapshot('catalogue_page0.json'),
    fetchSnapshot('catalogue_page1.json'),
  ]);
  const list0 = p0?.data?.content || [];
  const list1 = p1?.data?.content || [];
  return [...list0, ...list1];
}

function getDatasetId(config) {
  const raw = config?.params?.datasetId || 'basketiq_synthetic';
  const allowed = ['basketiq_synthetic', 'uci_online_retail_ii', 'legacy_instacart'];
  return allowed.includes(raw) ? raw : 'basketiq_synthetic';
}

export function isOfflinePresentationMode() {
  return (
    typeof window !== 'undefined' &&
    Boolean(window.__BASKETIQ_OFFLINE_ADMIN__) &&
    window.location.search.includes('offline=1')
  );
}

export function notifyOfflineMode(active = true, reconnected = false) {
  if (typeof window !== 'undefined') {
    window.__BASKETIQ_OFFLINE_SNAPSHOT__ = active;
    if (!active) {
      window.__BASKETIQ_OFFLINE_ADMIN__ = false;
    }
    window.dispatchEvent(
      new CustomEvent('basketiq:offline-mode', { detail: { active, reconnected } })
    );
  }
}

export async function resolveOfflineGetFallback(config) {
  const method = (config?.method || 'get').toLowerCase();
  if (method !== 'get') return null;

  const fullUrl = config?.url || '';
  const [rawUrl, queryStr] = fullUrl.split('?');
  const path = rawUrl.startsWith('/') ? rawUrl : `/${rawUrl}`;
  const urlParams = queryStr ? Object.fromEntries(new URLSearchParams(queryStr).entries()) : {};
  const params = { ...urlParams, ...(config?.params || {}) };

  // Never fake auth, cart, orders, or payment config
  if (
    path.startsWith('/auth') ||
    path.startsWith('/cart') ||
    path.startsWith('/orders') ||
    path.startsWith('/payments')
  ) {
    return null;
  }

  try {
    if (path === '/categories') {
      const data = await fetchSnapshot('catalogue_categories.json');
      notifyOfflineMode(true);
      return data;
    }

    if (path === '/products') {
      const all = await getAllCachedProducts();
      let filtered = all;

      if (params.categoryId) {
        const cid = Number(params.categoryId);
        filtered = filtered.filter((p) => Number(p.category?.id ?? p.categoryId) === cid);
      }
      if (params.search && String(params.search).trim()) {
        const q = String(params.search).trim().toLowerCase();
        filtered = filtered.filter(
          (p) =>
            (p.name || '').toLowerCase().includes(q) ||
            (p.brand || '').toLowerCase().includes(q) ||
            (p.sku || '').toLowerCase().includes(q) ||
            (p.category?.name || '').toLowerCase().includes(q)
        );
      }

      const sortBy = params.sortBy || 'id';
      const sortDir = (params.sortDir || 'asc').toLowerCase() === 'desc' ? -1 : 1;
      filtered = [...filtered].sort((a, b) => {
        const va = a[sortBy] ?? '';
        const vb = b[sortBy] ?? '';
        if (typeof va === 'number' && typeof vb === 'number') return (va - vb) * sortDir;
        return String(va).localeCompare(String(vb)) * sortDir;
      });

      const page = Math.max(0, Number(params.page || 0));
      const size = Math.max(1, Number(params.size || 20));
      const start = page * size;
      const content = filtered.slice(start, start + size);

      notifyOfflineMode(true);
      return {
        success: true,
        message: 'Offline Demo Snapshot',
        data: {
          content,
          totalElements: filtered.length,
          totalPages: Math.max(1, Math.ceil(filtered.length / size)),
          number: page,
          size,
        },
        _offline: true,
      };
    }

    const prodDetailMatch = path.match(/^\/products\/(\d+)$/);
    if (prodDetailMatch) {
      const pid = Number(prodDetailMatch[1]);
      const all = await getAllCachedProducts();
      const found = all.find((p) => Number(p.id) === pid);
      if (!found) return null;
      notifyOfflineMode(true);
      return { success: true, message: 'Offline Demo Snapshot', data: found, _offline: true };
    }

    if (/^\/products\/\d+\/reviews$/.test(path)) {
      notifyOfflineMode(true);
      return { success: true, message: 'Offline Demo Snapshot', data: [], _offline: true };
    }

    const recoMatch = path.match(/^\/recommendations\/products\/(\d+)$/);
    if (recoMatch) {
      const pid = recoMatch[1];
      if (pid === '1' || pid === '51') {
        const data = await fetchSnapshot(`reco_product_${pid}.json`);
        notifyOfflineMode(true);
        return data;
      }
      notifyOfflineMode(true);
      return { success: true, message: 'Offline Demo Snapshot', data: [], _offline: true };
    }

    // Admin analytics endpoints: ONLY allowed when explicit offline presentation mode is active
    if (path.startsWith('/admin') && !isOfflinePresentationMode()) {
      return null;
    }

    // Admin analytics endpoints (return raw payload directly as backend proxy does)
    if (path === '/admin/analytics/research-evaluation') {
      const data = await fetchSnapshot('analytics_research_evaluation.json');
      notifyOfflineMode(true);
      return data;
    }
    if (path === '/admin/analytics/assistant-evaluation') {
      const data = await fetchSnapshot('analytics_assistant_evaluation.json');
      notifyOfflineMode(true);
      return data;
    }

    const ds = getDatasetId(config);
    const analyticsMap = {
      '/admin/analytics/overview': `analytics_overview_${ds}.json`,
      '/admin/analytics/data-quality': `analytics_data_quality_${ds}.json`,
      '/admin/analytics/rules': `analytics_rules_${ds}.json`,
      '/admin/analytics/itemsets': `analytics_itemsets_${ds}.json`,
      '/admin/analytics/network': `analytics_network_${ds}.json`,
      '/admin/analytics/customers': `analytics_customers_${ds}.json`,
      '/admin/analytics/temporal': `analytics_temporal_${ds}.json`,
    };

    if (analyticsMap[path]) {
      const data = await fetchSnapshot(analyticsMap[path]);
      notifyOfflineMode(true);
      return data;
    }

    if (path === '/admin/analytics') {
      const all = await getAllCachedProducts();
      const cats = await fetchSnapshot('catalogue_categories.json');
      notifyOfflineMode(true);
      return {
        success: true,
        message: 'Offline Demo Snapshot',
        data: {
          totalProducts: all.length,
          totalCategories: (cats?.data || []).length,
          totalOrders: 0,
          totalRevenue: 0,
          offlineSnapshot: true,
        },
        _offline: true,
      };
    }

    if (path === '/admin/orders') {
      notifyOfflineMode(true);
      return { success: true, message: 'Offline Demo Snapshot', data: { content: [] }, _offline: true };
    }
  } catch (err) {
    console.warn('Offline fallback unavailable for', path, err);
    return null;
  }

  return null;
}
