/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef6ff',
          100: '#d9eaff',
          200: '#bcd9ff',
          300: '#8ec0ff',
          400: '#599cff',
          500: '#3478f6',
          600: '#205aeb',
          700: '#1947d8',
          800: '#1b3caf',
          900: '#1c388a',
        },
      },
    },
  },
  plugins: [],
};
