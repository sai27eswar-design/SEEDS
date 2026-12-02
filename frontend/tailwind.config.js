/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        seeds: {
          forest: '#124734',
          sidebar: '#064E3B',
          emerald: '#16865B',
          accent: '#10B981',
          amber: '#F59E0B',
          canvas: '#F7F9F6',
          slate: '#1F2937',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
