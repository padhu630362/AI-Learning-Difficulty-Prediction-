import React, { useState } from 'react';
import { ChevronDown } from 'lucide-react';

/**
 * ExpandableCard provides smooth expansion for dashboard cards to reveal detailed metrics,
 * topic lists, or recommendations without navigating away.
 */
const ExpandableCard = ({
  header,
  expandedContent,
  defaultExpanded = false,
  className = '',
  expandLabel = 'Show More',
  collapseLabel = 'Show Less',
  children,
  ...rest
}) => {
  const [isExpanded, setIsExpanded] = useState(defaultExpanded);

  return (
    <div
      className={`bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 shadow-xs transition-all duration-200 ${className}`}
      {...rest}
    >
      {/* Primary Header / Always visible content */}
      <div>{header || children}</div>

      {/* Expand/Collapse Toggle Button */}
      {expandedContent && (
        <div className="pt-3 mt-3 border-t border-forest-100 dark:border-forest-800/60 flex items-center justify-between">
          <button
            type="button"
            onClick={() => setIsExpanded(!isExpanded)}
            className="inline-flex items-center space-x-1 text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:text-emerald-800 dark:hover:text-gold-300 transition-colors focus:outline-none cursor-pointer"
            aria-expanded={isExpanded}
          >
            <span>{isExpanded ? collapseLabel : expandLabel}</span>
            <ChevronDown
              className={`w-3.5 h-3.5 transition-transform duration-200 ${
                isExpanded ? 'rotate-180' : 'rotate-0'
              }`}
            />
          </button>
        </div>
      )}

      {/* Expandable Tray */}
      {expandedContent && (
        <div
          className={`grid transition-all duration-300 ease-in-out ${
            isExpanded ? 'grid-rows-[1fr] opacity-100 mt-3 pt-3 border-t border-forest-100 dark:border-forest-800/60' : 'grid-rows-[0fr] opacity-0 overflow-hidden'
          }`}
        >
          <div className="overflow-hidden">
            {expandedContent}
          </div>
        </div>
      )}
    </div>
  );
};

export default ExpandableCard;
