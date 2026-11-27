import React, { useRef, useState, useEffect } from 'react';

/**
 * MagneticButton provides subtle cursor magnetic attraction for primary action buttons.
 * Pure GPU-accelerated CSS transform with smooth spring-back on cursor departure.
 * Disabled on touch devices and for users with prefers-reduced-motion.
 */
const MagneticButton = ({
  children,
  className = '',
  pullDistance = 4, // Max pixel translation
  as = 'button',
  onClick,
  disabled = false,
  type = 'button',
  ...rest
}) => {
  const btnRef = useRef(null);
  const [transform, setTransform] = useState('translate3d(0px, 0px, 0px)');
  const [transition, setTransition] = useState('transform 0.2s ease');
  const [isEnabled, setIsEnabled] = useState(true);

  useEffect(() => {
    const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const isTouch = window.matchMedia && window.matchMedia('(hover: none)').matches;
    if (reducedMotion || isTouch) {
      setIsEnabled(false);
    }
  }, []);

  const handleMouseMove = (e) => {
    if (!isEnabled || disabled || !btnRef.current) return;
    const rect = btnRef.current.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const dx = e.clientX - cx;
    const dy = e.clientY - cy;

    const pullX = (dx / (rect.width / 2)) * pullDistance;
    const pullY = (dy / (rect.height / 2)) * pullDistance;

    setTransform(`translate3d(${pullX.toFixed(1)}px, ${pullY.toFixed(1)}px, 0)`);
    setTransition('transform 0.08s ease-out');
  };

  const handleMouseLeave = () => {
    if (!isEnabled) return;
    setTransform('translate3d(0px, 0px, 0px)');
    setTransition('transform 0.35s cubic-bezier(0.16, 1, 0.3, 1)');
  };

  const Component = as;

  return (
    <Component
      ref={btnRef}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onClick={onClick}
      disabled={disabled}
      type={as === 'button' ? type : undefined}
      style={isEnabled ? { transform, transition } : undefined}
      className={`will-change-transform inline-flex items-center justify-center ${className}`}
      {...rest}
    >
      {children}
    </Component>
  );
};

export default MagneticButton;
