/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#f3efe6",
        ink: "#1c2420",
        muted: "#5c675f",
        teal: {
          DEFAULT: "#0f5e59",
          dark: "#083c39",
          soft: "#d7ebe4",
        },
        clay: {
          DEFAULT: "#b5523a",
          soft: "#f6ddd4",
        },
        card: "#fffdf8",
        line: "#e3d8c6",
        moss: "#2c6b4a",
      },
      fontFamily: {
        display: ["Literata", "Noto Sans Devanagari", "Noto Sans Arabic", "serif"],
        sans: ["Source Sans 3", "Noto Sans Devanagari", "Noto Sans Arabic", "sans-serif"],
      },
      boxShadow: {
        card: "0 18px 50px rgba(28, 36, 32, 0.07)",
      },
    },
  },
  plugins: [],
};
