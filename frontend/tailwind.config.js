/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', "system-ui", "-apple-system", "BlinkMacSystemFont", "sans-serif"],
        display: ['"Plus Jakarta Sans"', '"Inter"', "system-ui", "sans-serif"],
      },
      colors: {
        obsidian: {
          950: "#06080e",
          900: "#0a0e18",
          850: "#0f1523",
          800: "#151d30",
        },
        midnight: {
          950: "#071022",
          900: "#0c1936",
          800: "#132650",
          700: "#1c3770",
        },
        gold: {
          200: "#faecc0",
          300: "#f3da91",
          400: "#e3bc5a",
          500: "#d4af37",
          600: "#b38c24",
        },
        rosegold: {
          200: "#f9ded6",
          300: "#f0c2b5",
          400: "#dfa08f",
          500: "#c47f6e",
          600: "#a15f50",
        },
      },
      boxShadow: {
        glow: "0 10px 36px -14px rgba(212, 175, 55, 0.22)",
        rose: "0 10px 30px -14px rgba(223, 160, 143, 0.18)",
      },
    },
  },
  plugins: [],
};
