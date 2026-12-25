/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        stride: {
          bg: '#140d0a',
          surface: '#1c120e',
          card: '#261a14',
          border: '#453126',
          navy: '#33221a',
          gold: '#bfa58a',
          'gold-light': '#dfd0be',
          'gold-dark': '#9e8267',
          safe: '#10b981',
          warning: '#f59e0b',
          danger: '#ef4444',
          unknown: '#78716c',
        },
      },
    },
  },
  plugins: [],
};
