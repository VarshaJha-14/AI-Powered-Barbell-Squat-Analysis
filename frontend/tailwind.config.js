/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        paper: '#FAF8F4',
        ink: '#171717',
        acc: {
          50: '#EEF5F4', 100: '#D6E8E5', 200: '#B0D3CE', 300: '#80B5AE', 400: '#4F928A',
          500: '#2F766E', 600: '#1F5F58', 700: '#184B46', 800: '#123A36', 900: '#0C2825',
        },
      },
      fontFamily: {
        sans: ['"Inter"', 'system-ui', 'sans-serif'],
        display: ['"Bricolage Grotesque"', '"Inter"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(23,23,23,.04), 0 4px 16px rgba(23,23,23,.04)',
      },
    },
  },
  plugins: [],
}
