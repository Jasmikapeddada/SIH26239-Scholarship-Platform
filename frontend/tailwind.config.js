/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        paper: { 50: '#FAF7F0', 100: '#F3EDE0' },
        surface: '#FFFFFF',
        canvas: '#F6F7F9',
        ink: { 900: '#111B2E', 700: '#33415C', 400: '#7A869A' },
        line: '#DDE2EA',
        primary: { 700: '#1F3A6E', 600: '#2B4C8C', 50: '#EAF0FA' },
        accent: { 600: '#2F6B4F' },
        navy: { 950: '#0E1A2F' },
        amber: { 600: '#B7791F', 50: '#FDF3DC', 200: '#F2D69A' },
        danger: { 600: '#B42318', 50: '#FDECEA', 200: '#F5B5AE' },
        success: { 700: '#1E7B4D', 50: '#E7F6EC', 200: '#A9DCC0' },
        info: { 600: '#2B5FA8', 50: '#E8F1FC', 200: '#B7D1F1' },
      },
      fontFamily: {
        display: ['"Source Serif 4"', 'Georgia', 'Cambria', 'serif'],
        sans: ['"Inter"', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(16, 24, 40, 0.06)',
        raised: '0 8px 24px rgba(16, 24, 40, 0.12)',
      },
      borderRadius: {
        xl: '0.75rem',
        '2xl': '0.875rem',
      },
    },
  },
  plugins: [],
};
