import React, { useState, useEffect } from 'react';
import TiltCard from './TiltCard';

const useCountUp = (targetValue, duration = 600) => {
  const [displayValue, setDisplayValue] = useState(targetValue);

  useEffect(() => {
    if (typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setDisplayValue(targetValue);
      return;
    }

    if (targetValue === null || targetValue === undefined) {
      setDisplayValue(targetValue);
      return;
    }

    const strVal = String(targetValue).trim();
    const match = strVal.match(/^([^\d.-]*)([-+]?\d*\.?\d+)(.*)$/);
    if (!match) {
      setDisplayValue(targetValue);
      return;
    }

    const prefix = match[1];
    const targetNum = parseFloat(match[2]);
    const suffix = match[3];

    if (isNaN(targetNum)) {
      setDisplayValue(targetValue);
      return;
    }

    const isFloat = match[2].includes('.');
    const decimalPlaces = isFloat ? (match[2].split('.')[1] || '').length : 0;

    let startTime = null;
    let animFrame = null;

    const animate = (timestamp) => {
      if (!startTime) startTime = timestamp;
      const progress = Math.min((timestamp - startTime) / duration, 1);
      const easedProgress = 1 - Math.pow(1 - progress, 3);
      const currentNum = targetNum * easedProgress;

      const formatted = isFloat ? currentNum.toFixed(decimalPlaces) : Math.round(currentNum);
      setDisplayValue(`${prefix}${formatted}${suffix}`);

      if (progress < 1) {
        animFrame = requestAnimationFrame(animate);
      } else {
        setDisplayValue(targetValue);
      }
    };

    animFrame = requestAnimationFrame(animate);

    return () => {
      if (animFrame) cancelAnimationFrame(animFrame);
    };
  }, [targetValue, duration]);

  return displayValue;
};

const StatCard = ({ title, value, subtitle, icon: Icon, color = 'emerald', trend }) => {
  const animatedValue = useCountUp(value);

  const colorMap = {
    emerald: 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800',
    gold: 'bg-gold-50 dark:bg-gold-950/60 text-gold-700 dark:text-gold-300 border-gold-300/80 dark:border-gold-800',
    forest: 'bg-forest-50 dark:bg-forest-900 text-forest-800 dark:text-forest-200 border-forest-200 dark:border-forest-700',
    amber: 'bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800',
    rose: 'bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border-rose-200 dark:border-rose-800',
    blue: 'bg-forest-50 dark:bg-forest-900 text-forest-700 dark:text-forest-300 border-forest-200 dark:border-forest-700',
  };

  return (
    <TiltCard
      maxRotation={5}
      spotlight={true}
      spotlightColor="gold"
      className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 shadow-xs hover:shadow-card-hover transition-all duration-200 animate-fade-in-up"
    >
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-[11px] font-bold uppercase tracking-wider text-forest-600 dark:text-forest-400 truncate">{title}</p>
          <p className="text-xl sm:text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1 break-words leading-tight" title={typeof value === 'string' ? value : undefined}>{animatedValue}</p>
        </div>
        {Icon && (
          <div className={`p-3 rounded-xl border flex-shrink-0 transition-transform duration-200 group-hover:scale-105 ${colorMap[color] || colorMap.emerald}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      {(subtitle || trend) && (
        <div className="mt-3 flex items-center text-xs text-forest-600 dark:text-forest-400">
          {trend && (
            <span className={`font-semibold mr-1.5 ${trend > 0 ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'}`}>
              {trend > 0 ? `+${trend}%` : `${trend}%`}
            </span>
          )}
          <span>{subtitle}</span>
        </div>
      )}
    </TiltCard>
  );
};

export default StatCard;
