/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: { forest: '#173f35', mint: '#dcebe5', coral: '#d96c55', ink: '#1d2623' },
      fontFamily: { sans: ['Manrope', 'ui-sans-serif', 'system-ui'] },
    },
  },
  plugins: [],
}
