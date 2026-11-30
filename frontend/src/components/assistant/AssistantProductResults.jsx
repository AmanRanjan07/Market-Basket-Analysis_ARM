import React from 'react';
import { Plus, Scale, CheckCircle2 } from 'lucide-react';
import { formatINR } from '../../utils/currency';

export const AssistantProductResults = ({ products, comparisonRows, onAddProduct }) => {
  const hasComparison = comparisonRows && comparisonRows.length > 0;
  const hasProducts = products && products.length > 0;

  if (!hasComparison && !hasProducts) return null;

  return (
    <div className="space-y-3">
      {hasComparison && (
        <div className="rounded-2xl border border-gray-200 bg-white overflow-hidden shadow-xs">
          <div className="px-3.5 py-2.5 bg-[#10271F] text-white flex items-center gap-2">
            <Scale className="w-3.5 h-3.5 text-[#A3E635]" />
            <span className="text-xs font-extrabold uppercase tracking-wider">
              Side-by-Side Catalogue Comparison
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-[#FAFAF5] text-gray-600 border-b border-gray-200">
                  <th className="py-2 px-3 font-bold">Product</th>
                  <th className="py-2 px-2.5 font-bold">Pack</th>
                  <th className="py-2 px-2.5 font-bold">Price</th>
                  <th className="py-2 px-2.5 font-bold">Stock</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {comparisonRows.map((row, idx) => (
                  <tr key={row.sku || idx} className="hover:bg-gray-50/70">
                    <td className="py-2 px-3 font-semibold text-[#18201B]">{row.name}</td>
                    <td className="py-2 px-2.5 text-gray-600 whitespace-nowrap">{row.unit || '—'}</td>
                    <td className="py-2 px-2.5 font-extrabold text-[#10271F] whitespace-nowrap">
                      {formatINR(row.price)}
                    </td>
                    <td className="py-2 px-2.5 whitespace-nowrap">
                      {row.stockQuantity > 0 ? (
                        <span className="inline-flex items-center gap-1 text-[11px] font-bold text-emerald-700">
                          <CheckCircle2 className="w-3 h-3" /> In stock ({row.stockQuantity})
                        </span>
                      ) : (
                        <span className="text-[11px] font-bold text-red-600">Out of stock</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {hasProducts && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          {products.map((prod) => (
            <div
              key={prod.sku || prod.id}
              className="rounded-xl border border-gray-200 bg-white p-2.5 shadow-xs flex flex-col justify-between gap-2"
            >
              <div className="flex items-start gap-2.5">
                {prod.imageUrl ? (
                  <img
                    src={prod.imageUrl}
                    alt={prod.name}
                    className="w-12 h-12 rounded-lg object-cover bg-gray-50 border border-gray-100 flex-shrink-0"
                  />
                ) : (
                  <div className="w-12 h-12 rounded-lg bg-gray-100 flex-shrink-0" />
                )}
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-bold text-[#18201B] line-clamp-2 leading-tight">
                    {prod.name}
                  </p>
                  <p className="text-[11px] text-gray-500 mt-0.5">
                    {prod.unit} {prod.brand ? `· ${prod.brand}` : ''}
                  </p>
                </div>
              </div>
              <div className="flex items-center justify-between pt-1.5 border-t border-gray-100">
                <div>
                  <span className="text-xs font-extrabold text-[#10271F]">{formatINR(prod.price)}</span>
                  <span className="text-[10px] text-emerald-700 font-semibold ml-1.5">
                    ({prod.stockQuantity} left)
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => onAddProduct(prod.id, 1, prod.name)}
                  disabled={!prod.id || prod.stockQuantity <= 0}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#10271F] text-[#A3E635] text-[11px] font-bold hover:bg-[#1B4D3E] disabled:opacity-40 transition-colors"
                >
                  <Plus className="w-3 h-3" />
                  Add
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
