/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontSize: {
        'companion-base': ['1.125rem', { lineHeight: '1.75rem' }],
      },
    },
  },
  plugins: [],
};
