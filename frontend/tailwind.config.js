/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#050816',
          900: '#0a0f25',
          800: '#111936',
          700: '#19244a',
        },
        electric: {
          400: '#38bdf8',
          500: '#3b82f6',
          600: '#2563eb',
        },
        violet: {
          400: '#a78bfa',
          500: '#8b5cf6',
          600: '#7c3aed',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['Space Grotesk', 'Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        glow: '0 0 30px rgba(59, 130, 246, 0.22)',
        'glow-violet': '0 0 32px rgba(139, 92, 246, 0.28)',
      },
    },
  },
  plugins: [],
}
