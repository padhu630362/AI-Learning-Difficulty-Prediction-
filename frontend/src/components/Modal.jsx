import React, { useEffect } from 'react';
import { X } from 'lucide-react';

const Modal = ({ isOpen, onClose, title, children, maxWidth = 'max-w-xl' }) => {
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape') onClose();
    };
    if (isOpen) {
      document.body.style.overflow = 'hidden';
      window.addEventListener('keydown', handleEscape);
    }
    return () => {
      document.body.style.overflow = 'unset';
      window.removeEventListener('keydown', handleEscape);
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-3 sm:p-4 md:p-6 text-center">
        <div
          className="fixed inset-0 bg-forest-950/70 dark:bg-forest-980/80 backdrop-blur-xs transition-opacity animate-modal-backdrop cursor-pointer"
          onClick={onClose}
        />

        <div className={`relative transform overflow-hidden rounded-2xl bg-white dark:bg-forest-900 text-left shadow-2xl transition-all w-full ${maxWidth} my-auto z-10 border border-forest-200 dark:border-forest-800 flex flex-col max-h-[92vh] animate-modal-content`}>
          <div className="flex items-center justify-between border-b border-forest-200 dark:border-forest-800/80 px-4 sm:px-6 py-3.5 sm:py-4 bg-ivory-50/90 dark:bg-forest-950/40 shrink-0">
            <h3 className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100 truncate pr-2">{title}</h3>
            <button
              onClick={onClose}
              className="rounded-lg p-1.5 text-forest-400 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-800 hover:text-forest-700 dark:hover:text-forest-200 hover:rotate-90 active:scale-90 transition-all duration-200 shrink-0 cursor-pointer"
              aria-label="Close dialog"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
          <div className="px-4 sm:px-6 py-4 sm:py-5 overflow-y-auto text-forest-900 dark:text-forest-200">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Modal;
