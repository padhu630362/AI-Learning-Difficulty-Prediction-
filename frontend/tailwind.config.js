/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        forest: {
          50: '#f0f7f3',
          100: '#dbeee1',
          200: '#b9dec6',
          300: '#8dc5a4',
          400: '#5ea77f',
          500: '#3b8a62',
          600: '#2c6f4e',
          700: '#24583f',
          800: '#1f4633',
          900: '#173628',
          950: '#0a1c14',
          980: '#06150f',
        },
        gold: {
          50: '#fdfbf4',
          100: '#f9f4df',
          200: '#f3e7bd',
          300: '#ebd590',
          400: '#dfbe60',
          500: '#cfa237',
          600: '#b7862b',
          700: '#936424',
          800: '#785123',
          900: '#644320',
        },
        ivory: {
          50: '#fdfcf9',
          100: '#fbf8f0',
          200: '#f6f0df',
          300: '#efe4c7',
          400: '#e4d3a8',
          500: '#d4be86',
        },
        primary: {
          50: '#f0fdf4',
          100: '#dcfce7',
          200: '#bbf7d0',
          300: '#86efac',
          400: '#4ade80',
          500: '#10b981',
          600: '#059669',
          700: '#047857',
          800: '#065f46',
          900: '#064e3b',
        },
      },
      fontFamily: {
        serif: ['Georgia', 'Cambria', '"Times New Roman"', 'Times', 'serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        'card-soft': '0 1px 3px 0 rgba(23, 54, 40, 0.05), 0 1px 2px -1px rgba(23, 54, 40, 0.05)',
        'card-hover': '0 10px 25px -5px rgba(23, 54, 40, 0.08), 0 8px 10px -6px rgba(23, 54, 40, 0.04)',
        'card-morning': '0 4px 20px -2px rgba(23, 54, 40, 0.05), 0 2px 6px -1px rgba(23, 54, 40, 0.03)',
        'card-night': '0 4px 20px -2px rgba(0, 0, 0, 0.4), 0 2px 6px -1px rgba(0, 0, 0, 0.2)',
        'gold-glow': '0 0 25px -5px rgba(207, 162, 55, 0.25)',
        'emerald-glow': '0 0 25px -5px rgba(16, 185, 129, 0.25)',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        fadeInUp: {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        scaleIn: {
          '0%': { opacity: '0', transform: 'scale(0.96)' },
          '100%': { opacity: '1', transform: 'scale(1)' },
        },
        slideInRight: {
          '0%': { opacity: '0', transform: 'translateX(16px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
      },
      animation: {
        'fade-in': 'fadeIn 0.25s ease-out forwards',
        'fade-in-up': 'fadeInUp 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'scale-in': 'scaleIn 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'slide-in-right': 'slideInRight 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards',
      },
    },
  },
  plugins: [],
}
