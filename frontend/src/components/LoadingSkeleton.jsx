import React from 'react';

export const CardSkeleton = () => (
  <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 shadow-xs animate-fade-in">
    <div className="flex justify-between items-center">
      <div className="space-y-2">
        <div className="h-3.5 skeleton-shimmer bg-forest-100 dark:bg-forest-800 rounded-md w-24"></div>
        <div className="h-7 skeleton-shimmer bg-forest-200/70 dark:bg-forest-800 rounded-md w-20"></div>
      </div>
      <div className="h-10 w-10 skeleton-shimmer bg-forest-50 dark:bg-forest-900 rounded-xl"></div>
    </div>
    <div className="mt-4 h-3 skeleton-shimmer bg-forest-100 dark:bg-forest-800 rounded-md w-32"></div>
  </div>
);

export const TableSkeleton = ({ rows = 5 }) => (
  <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 overflow-hidden shadow-xs animate-fade-in">
    <div className="h-12 skeleton-shimmer bg-forest-50/70 dark:bg-forest-900/60 border-b border-forest-200 dark:border-forest-800"></div>
    <div className="divide-y divide-forest-100 dark:divide-forest-900">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="px-6 py-4 flex space-x-4">
          <div className="h-3.5 skeleton-shimmer bg-forest-100 dark:bg-forest-800 rounded-md w-1/4"></div>
          <div className="h-3.5 skeleton-shimmer bg-forest-100 dark:bg-forest-800 rounded-md w-1/4"></div>
          <div className="h-3.5 skeleton-shimmer bg-forest-100 dark:bg-forest-800 rounded-md w-1/4"></div>
          <div className="h-3.5 skeleton-shimmer bg-forest-100 dark:bg-forest-800 rounded-md w-1/4"></div>
        </div>
      ))}
    </div>
  </div>
);

export const ChartSkeleton = () => (
  <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs animate-fade-in">
    <div className="h-4 skeleton-shimmer bg-forest-100 dark:bg-forest-800 rounded-md w-48 mb-6"></div>
    <div className="h-64 bg-forest-50/50 dark:bg-forest-900/40 rounded-xl flex items-end p-4 space-x-3">
      <div className="h-3/4 skeleton-shimmer bg-forest-200/70 dark:bg-forest-800 rounded-t-lg w-1/6"></div>
      <div className="h-1/2 skeleton-shimmer bg-forest-200/70 dark:bg-forest-800 rounded-t-lg w-1/6"></div>
      <div className="h-5/6 skeleton-shimmer bg-forest-200/70 dark:bg-forest-800 rounded-t-lg w-1/6"></div>
      <div className="h-2/3 skeleton-shimmer bg-forest-200/70 dark:bg-forest-800 rounded-t-lg w-1/6"></div>
      <div className="h-4/5 skeleton-shimmer bg-forest-200/70 dark:bg-forest-800 rounded-t-lg w-1/6"></div>
      <div className="h-1/3 skeleton-shimmer bg-forest-200/70 dark:bg-forest-800 rounded-t-lg w-1/6"></div>
    </div>
  </div>
);

export default CardSkeleton;
