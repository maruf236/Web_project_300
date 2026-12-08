/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: { extend: { colors: { brand: { DEFAULT: '#1F3A5F', dark: '#162B47', accent: '#2A7F8E', light: '#EAF1F7' } } } },
  plugins: [],
}
