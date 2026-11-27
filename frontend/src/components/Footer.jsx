import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Clock, ShieldCheck, BookOpen, BarChart3, HelpCircle } from 'lucide-react';

const Footer = ({ className = '', compact = false }) => {
  const [currentDateTime, setCurrentDateTime] = useState(new Date());

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentDateTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  
  

 

  return (
    <footer
      className={`w-full border-t text-xs transition-colors duration-200 mt-auto select-none ${
        'bg-ivory-100/80 border-forest-200/80 text-forest-700 dark:bg-forest-980 dark:border-forest-900 dark:text-forest-400'
      } ${className}`}
    >
      <div className={`max-w-7xl mx-auto px-4 sm:px-6 ${compact ? 'py-2 sm:py-2.5' : 'py-3 sm:py-4'}`}>
        <div className="flex flex-col md:flex-row items-center justify-between gap-2.5 sm:gap-4">
          {/* Brand & Academic Identity */}
          <div className="flex flex-col sm:flex-row items-center sm:items-baseline space-y-0.5 sm:space-y-0 sm:space-x-2.5 text-center sm:text-left">
            <span className="font-serif font-bold text-xs sm:text-sm text-forest-950 dark:text-forest-100 tracking-tight">
              EduPredict
            </span>
            <span className="text-[10px] sm:text-[11px] text-forest-600 dark:text-forest-400">
              Learning Difficulty Assessment &bull; &copy; 
            </span>
          </div>

          {/* Navigation Links */}
          <nav aria-label="Footer Navigation" className="flex flex-wrap justify-center items-center gap-x-3.5 gap-y-1 text-[11px] font-medium text-forest-600 dark:text-forest-400">
            <Link to="/" className="hover:text-gold-600 dark:hover:text-gold-300 transition-colors">
              Home
            </Link>
            <span className="text-forest-300 dark:text-forest-800" aria-hidden="true">&bull;</span>
            <Link to="/login" className="hover:text-gold-600 dark:hover:text-gold-300 transition-colors">
              Sign In
            </Link>
            <span className="text-forest-300 dark:text-forest-800" aria-hidden="true">&bull;</span>
            <Link to="/register" className="hover:text-gold-600 dark:hover:text-gold-300 transition-colors">
              Sign Up
            </Link>
            <span className="text-forest-300 dark:text-forest-800" aria-hidden="true">&bull;</span>
            <Link to="/forgot-password" className="hover:text-gold-600 dark:hover:text-gold-300 transition-colors">
              Forgot Password
            </Link>
            <span className="text-forest-300 dark:text-forest-800" aria-hidden="true">&bull;</span>
            <Link to="/student/subjects" className="hover:text-gold-600 dark:hover:text-gold-300 transition-colors">
              Curriculum
            </Link>
            <span className="text-forest-300 dark:text-forest-800" aria-hidden="true">&bull;</span>
            <Link to="/student/analysis" className="hover:text-gold-600 dark:hover:text-gold-300 transition-colors">
              Diagnostics
            </Link>
          </nav>

          {/* Live Local System Clock */}
          
        </div>
      </div>
    </footer>
  );
};

export default Footer;

