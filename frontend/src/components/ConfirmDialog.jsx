import React, { useEffect } from 'react';
import { AlertTriangle, Info, AlertCircle, X } from 'lucide-react';

const ConfirmDialog = ({
  isOpen,
  title = 'Are you sure?',
  message = 'Please confirm this action.',
  confirmText = 'Confirm',
  cancelText = 'Cancel',
  variant = 'primary', // 'primary' | 'danger' | 'warning'
  isLoading = false,
  onConfirm,
  onCancel,
}) => {
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape' && !isLoading) onCancel();
    };
    if (isOpen) {
      document.body.style.overflow = 'hidden';
      window.addEventListener('keydown', handleEscape);
    }
    return () => {
      document.body.style.overflow = 'unset';
      window.removeEventListener('keydown', handleEscape);
    };
  }, [isOpen, onCancel, isLoading]);

  if (!isOpen) return null;

  let icon = <Info className="w-6 h-6 text-emerald-700 dark:text-gold-400" />;
  let iconBg = 'bg-emerald-50 dark:bg-forest-800 text-emerald-700 dark:text-gold-400';
  let buttonStyle = 'bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white';

  if (variant === 'danger') {
    icon = <AlertCircle className="w-6 h-6 text-rose-600 dark:text-rose-400" />;
    iconBg = 'bg-rose-50 dark:bg-rose-950/40 text-rose-600 dark:text-rose-400';
    buttonStyle = 'bg-rose-600 hover:bg-rose-700 text-white focus:ring-rose-500';
  } else if (variant === 'warning') {
    icon = <AlertTriangle className="w-6 h-6 text-amber-600 dark:text-amber-400" />;
    iconBg = 'bg-amber-50 dark:bg-amber-950/40 text-amber-600 dark:text-amber-400';
    buttonStyle = 'bg-amber-600 hover:bg-amber-700 text-white font-semibold focus:ring-amber-400';
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-3 sm:p-4 md:p-6 text-center">
        <div
          className="fixed inset-0 bg-forest-950/70 dark:bg-forest-980/80 backdrop-blur-xs transition-opacity animate-modal-backdrop cursor-pointer"
          onClick={!isLoading ? onCancel : undefined}
        />

        <div className="relative transform overflow-hidden rounded-2xl bg-white dark:bg-forest-900 text-left shadow-2xl transition-all w-full max-w-md my-auto z-10 border border-forest-200 dark:border-forest-800 p-4 sm:p-6 animate-modal-content">
          <div className="flex items-start gap-3 sm:gap-4">
            <div className={`p-2.5 sm:p-3 rounded-xl shrink-0 ${iconBg}`}>
              {icon}
            </div>
            <div className="flex-1">
              <h3 className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100 leading-6">
                {title}
              </h3>
              <p className="mt-1.5 sm:mt-2 text-xs sm:text-sm text-forest-600 dark:text-forest-300 leading-relaxed">
                {message}
              </p>
            </div>
          </div>

          <div className="mt-5 sm:mt-6 flex flex-col-reverse sm:flex-row justify-end gap-2 sm:gap-3">
            <button
              type="button"
              disabled={isLoading}
              onClick={onCancel}
              className="w-full sm:w-auto px-4 py-2.5 sm:py-2 text-xs sm:text-sm font-semibold text-forest-700 dark:text-forest-200 bg-white dark:bg-forest-800 border border-forest-200 dark:border-forest-700 rounded-xl hover:bg-forest-50 dark:hover:bg-forest-700 active:scale-95 transition-all duration-150 disabled:opacity-50 text-center cursor-pointer"
            >
              {cancelText}
            </button>
            <button
              type="button"
              disabled={isLoading}
              onClick={onConfirm}
              className={`w-full sm:w-auto px-4 py-2.5 sm:py-2 text-xs sm:text-sm font-bold rounded-xl active:scale-95 transition-all duration-150 shadow-xs disabled:opacity-50 text-center cursor-pointer ${buttonStyle}`}
            >
              {isLoading ? 'Processing...' : confirmText}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ConfirmDialog;
