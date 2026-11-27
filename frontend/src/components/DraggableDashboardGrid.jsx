import React, { useState, useEffect } from 'react';
import { GripVertical, RotateCcw, ArrowUp, ArrowDown } from 'lucide-react';

/**
 * DraggableDashboardGrid allows users to rearrange dashboard widgets using a dedicated drag handle.
 * - Persists order to localStorage under storageKey.
 * - Accessible controls (Move Up / Down) for keyboard/touch screen users.
 * - Provides Reset Layout to restore default arrangement.
 * - Strictly respects layout boundaries and prevents accidental dragging.
 */
const DraggableDashboardGrid = ({
  storageKey,
  widgets = [],
  className = 'space-y-6 sm:space-y-8',
}) => {
  const defaultOrder = widgets.map((w) => w.id);

  const [widgetOrder, setWidgetOrder] = useState(() => {
    try {
      const saved = localStorage.getItem(storageKey);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) {
          // Filter to only include valid current widgets
          const validSaved = parsed.filter((id) => defaultOrder.includes(id));
          // Append any newly added widgets not in saved list
          const missing = defaultOrder.filter((id) => !validSaved.includes(id));
          return [...validSaved, ...missing];
        }
      }
    } catch (e) {
      console.warn('Failed to parse saved widget order:', e);
    }
    return defaultOrder;
  });

  const [draggedIndex, setDraggedIndex] = useState(null);
  const [dragOverIndex, setDragOverIndex] = useState(null);

  // Sync if widgets prop changes length
  useEffect(() => {
    setWidgetOrder((prev) => {
      const valid = prev.filter((id) => defaultOrder.includes(id));
      const missing = defaultOrder.filter((id) => !valid.includes(id));
      return [...valid, ...missing];
    });
  }, [widgets.length]);

  const isCustomized = JSON.stringify(widgetOrder) !== JSON.stringify(defaultOrder);

  const handleReset = () => {
    try {
      localStorage.removeItem(storageKey);
    } catch {}
    setWidgetOrder(defaultOrder);
  };

  const saveOrder = (newOrder) => {
    setWidgetOrder(newOrder);
    try {
      localStorage.setItem(storageKey, JSON.stringify(newOrder));
    } catch (e) {
      console.warn('Failed to save widget order to storage:', e);
    }
  };

  // Drag Handlers
  const handleDragStart = (e, index) => {
    setDraggedIndex(index);
    e.dataTransfer.effectAllowed = 'move';
    // Transparent or ghost image
    try {
      e.dataTransfer.setData('text/plain', String(index));
    } catch {}
  };

  const handleDragOver = (e, index) => {
    e.preventDefault();
    if (draggedIndex === null || draggedIndex === index) return;
    setDragOverIndex(index);
  };

  const handleDragLeave = () => {
    setDragOverIndex(null);
  };

  const handleDrop = (e, targetIndex) => {
    e.preventDefault();
    if (draggedIndex === null || draggedIndex === targetIndex) {
      setDraggedIndex(null);
      setDragOverIndex(null);
      return;
    }

    const newOrder = [...widgetOrder];
    const [moved] = newOrder.splice(draggedIndex, 1);
    newOrder.splice(targetIndex, 0, moved);

    saveOrder(newOrder);
    setDraggedIndex(null);
    setDragOverIndex(null);
  };

  const handleDragEnd = () => {
    setDraggedIndex(null);
    setDragOverIndex(null);
  };

  // Keyboard / Touch Reorder Controls
  const moveWidget = (currentIndex, direction) => {
    const targetIndex = currentIndex + direction;
    if (targetIndex < 0 || targetIndex >= widgetOrder.length) return;

    const newOrder = [...widgetOrder];
    const [moved] = newOrder.splice(currentIndex, 1);
    newOrder.splice(targetIndex, 0, moved);
    saveOrder(newOrder);
  };

  // Map widgets in current order
  const orderedWidgets = widgetOrder
    .map((id) => widgets.find((w) => w.id === id))
    .filter(Boolean);

  return (
    <div className="space-y-4">
      {/* Layout Toolbar with Reset Option */}
      {isCustomized && (
        <div className="flex items-center justify-between px-3 py-2 bg-gold-400/10 dark:bg-gold-500/10 border border-gold-400/30 rounded-xl text-xs text-forest-800 dark:text-gold-300 animate-fade-in">
          <span className="font-semibold flex items-center space-x-1.5">
            <span>Customized widget arrangement</span>
          </span>
          <button
            onClick={handleReset}
            className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-lg bg-white dark:bg-forest-900 border border-gold-400/40 text-forest-900 dark:text-gold-200 text-xs font-bold hover:bg-gold-50 dark:hover:bg-forest-800 active:scale-95 transition-all cursor-pointer shadow-2xs"
            title="Restore default widget layout"
          >
            <RotateCcw className="w-3 h-3 text-gold-500" />
            <span>Reset Default Layout</span>
          </button>
        </div>
      )}

      {/* Grid of reorderable widgets */}
      <div className={className}>
        {orderedWidgets.map((widget, index) => {
          const isDragging = draggedIndex === index;
          const isOver = dragOverIndex === index;

          return (
            <div
              key={widget.id}
              onDragOver={(e) => handleDragOver(e, index)}
              onDragLeave={handleDragLeave}
              onDrop={(e) => handleDrop(e, index)}
              className={`relative group/widget transition-all duration-200 ${widget.colSpan || ''} ${
                isDragging
                  ? 'opacity-40 scale-[0.99] border-2 border-dashed border-gold-500 rounded-2xl'
                  : isOver
                  ? 'ring-2 ring-gold-400 ring-offset-2 dark:ring-offset-forest-950 rounded-2xl'
                  : ''
              }`}
            >
              {/* Dedicated Drag & Reorder Control Bar */}
              <div className="flex items-center justify-between mb-1.5 px-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-600 dark:text-forest-400">
                  {widget.sectionLabel || ''}
                </span>

                <div className="flex items-center space-x-1 opacity-70 group-hover/widget:opacity-100 transition-opacity">
                  {/* Dedicated drag handle */}
                  <div
                    draggable
                    onDragStart={(e) => handleDragStart(e, index)}
                    onDragEnd={handleDragEnd}
                    className="p-1 rounded-lg text-forest-500 hover:text-gold-600 dark:hover:text-gold-400 hover:bg-forest-100 dark:hover:bg-forest-900/60 cursor-grab active:cursor-grabbing transition-colors flex items-center space-x-1"
                    title="Drag to rearrange widget"
                    aria-label={`Drag to rearrange ${widget.title || 'widget'}`}
                  >
                    <GripVertical className="w-3.5 h-3.5" />
                    <span className="text-[10px] font-semibold hidden sm:inline">Drag</span>
                  </div>

                  {/* Accessible Move Up / Down Buttons */}
                  <div className="flex items-center space-x-0.5 border-l border-forest-200 dark:border-forest-800 pl-1">
                    <button
                      type="button"
                      disabled={index === 0}
                      onClick={() => moveWidget(index, -1)}
                      className="p-1 rounded text-forest-400 hover:text-forest-700 dark:hover:text-forest-200 disabled:opacity-30 disabled:cursor-not-allowed hover:bg-forest-100 dark:hover:bg-forest-900 transition-colors"
                      title="Move widget up"
                      aria-label="Move widget up"
                    >
                      <ArrowUp className="w-3 h-3" />
                    </button>
                    <button
                      type="button"
                      disabled={index === orderedWidgets.length - 1}
                      onClick={() => moveWidget(index, 1)}
                      className="p-1 rounded text-forest-400 hover:text-forest-700 dark:hover:text-forest-200 disabled:opacity-30 disabled:cursor-not-allowed hover:bg-forest-100 dark:hover:bg-forest-900 transition-colors"
                      title="Move widget down"
                      aria-label="Move widget down"
                    >
                      <ArrowDown className="w-3 h-3" />
                    </button>
                  </div>
                </div>
              </div>

              {/* Widget Component */}
              <div className="w-full">
                {widget.component}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default DraggableDashboardGrid;
