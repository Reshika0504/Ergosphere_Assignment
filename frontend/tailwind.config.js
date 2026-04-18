/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#111111",
        paper: "#f7f1e8",
        sand: "#d9c9ab",
        ember: "#b45a3c",
        moss: "#55705d",
      },
      fontFamily: {
        display: ['Georgia', 'serif'],
        body: ['"Trebuchet MS"', 'sans-serif'],
      },
      boxShadow: {
        card: "0 24px 60px rgba(17, 17, 17, 0.18)",
      },
    },
  },
  plugins: [],
}

