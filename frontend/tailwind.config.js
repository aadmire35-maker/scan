/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eff8ff',
          100: '#dbeefe',
          200: '#bfe2fd',
          300: '#92cffc',
          400: '#5fb4f9',
          500: '#2e93f2',
          600: '#0b6fd3',
          700: '#0a57ab',
          800: '#0c498c',
          900: '#0f3d73',
        },
        tealcare: {
          50: '#f0fdfa',
          100: '#ccfbf1',
          200: '#99f6e4',
          500: '#14b8a6',
          600: '#0d9488',
          700: '#0f766e',
          800: '#115e59',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        card: '0 4px 20px -2px rgba(15, 61, 115, 0.06), 0 2px 6px -1px rgba(15, 61, 115, 0.04)',
      },
    },
  },
  plugins: [],
};
