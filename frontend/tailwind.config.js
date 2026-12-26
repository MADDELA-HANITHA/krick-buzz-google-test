/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#050814',
          900: '#090e20',
          800: '#101830',
          700: '#182447',
        },
        pitch: {
          400: '#22ff88',
          500: '#00e676',
          600: '#00c853',
        },
      },
    },
  },
  plugins: [],
}
