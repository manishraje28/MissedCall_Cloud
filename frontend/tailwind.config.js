/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
        lcd: ["VT323", "JetBrains Mono", "monospace"],
      },
      colors: {
        aws: {
          orange: "#FF9900",
        },
      },
    },
  },
  plugins: [],
};
