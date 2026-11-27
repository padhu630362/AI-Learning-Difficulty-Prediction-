import React, { useRef, useState, useEffect } from 'react';

/**
 * TiltCard provides subtle 3D card tilt and cursor-follow spotlight.
 * Strict Green Forest + Gold color theme compliance.
 * Bypasses on touch devices and when prefers-reduced-motion is active.
 */
const TiltCard = ({
  children,
  className = '',
  maxRotation = 6, // Subtle degrees to prevent excessive rotation
  perspective = 1000,
  spotlight = true,
  spotlightColor = 'gold', // 'gold' | 'emerald'
  ...rest
}) => {
  const cardRef = useRef(null);
  const [style, setStyle] = useState({});
  const [spotlightStyle, setSpotlightStyle] = useState({ opacity: 0 });
  const [isEnabled, setIsEnabled] = useState(true);

  useEffect(() => {
    // Check if device supports hover and does not prefer reduced motion
    const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const isTouch = window.matchMedia && window.matchMedia('(hover: none)').matches;
    if (reducedMotion || isTouch) {
      setIsEnabled(false);
    }
  }, []);

  const handleMouseMove = (e) => {
    if (!isEnabled || !cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;

    // Calculate subtle 3D rotation angles
    const rotateY = (x - 0.5) * (maxRotation * 2);
    const rotateX = (0.5 - y) * (maxRotation * 2);

    setStyle({
      transform: `perspective(${perspective}px) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg) scale3d(1.015, 1.015, 1.015)`,
      transition: 'transform 0.08s ease-out, box-shadow 0.2s ease-out',
    });

    if (spotlight) {
      const colorRgba = spotlightColor === 'emerald'
        ? 'rgba(16, 185, 129, 0.12)'
        : 'rgba(207, 162, 55, 0.12)';
      setSpotlightStyle({
        opacity: 1,
        background: `radial-gradient(circle 220px at ${x * 100}% ${y * 100}%, ${colorRgba}, transparent 70%)`,
        transition: 'opacity 0.2s ease',
      });
    }
  };

  const handleMouseLeave = () => {
    if (!isEnabled) return;
    setStyle({
      transform: `perspective(${perspective}px) rotateX(0deg) rotateY(0deg) scale3d(1, 1, 1)`,
      transition: 'transform 0.4s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.4s ease',
    });
    if (spotlight) {
      setSpotlightStyle({
        opacity: 0,
        transition: 'opacity 0.4s ease',
      });
    }
  };

  return (
    <div
      ref={cardRef}
      data-tilt-card="true"
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      style={isEnabled ? style : undefined}
      className={`relative overflow-hidden will-change-transform ${className}`}
      {...rest}
    >
      {spotlight && isEnabled && (
        <div
          className="pointer-events-none absolute inset-0 z-10 rounded-[inherit]"
          style={spotlightStyle}
          aria-hidden="true"
        />
      )}
      {children}
    </div>
  );
};

export default TiltCard;
