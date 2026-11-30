/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#F1F7F4',
          100: '#DCEBE4',
          200: '#B8D7C8',
          300: '#88BBA2',
          400: '#539778',
          500: '#2D765B',
          600: '#1F5E4B',
          700: '#1B4D3E',
          800: '#15382C',
          900: '#10271F',
        },
        ivory: '#FAFAF5',
        charcoal: '#18201B',
        limeaccent: '#A3E635',
        cream: '#F4F2EA',
        slateborder: '#E5E7E3',
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(16, 39, 31, 0.04), 0 4px 12px rgba(16, 39, 31, 0.03)',
        cardHover: '0 8px 24px rgba(16, 39, 31, 0.08)',
        drawer: '-12px 0 36px rgba(16, 39, 31, 0.14)',
      },
    },
  },
  plugins: [],
};
