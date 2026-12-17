/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#0b132b",
          900: "#1c2541",
          800: "#3a506b",
        },
        saffron: {
          500: "#ea580c",
          600: "#c2410c",
        },
      },
    },
  },
  plugins: [],
};
