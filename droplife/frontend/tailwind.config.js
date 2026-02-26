/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}"
  ],
  theme: {
    extend: {
      colors: {
        primary: "#C62828",
        secondary: "#F5F5F5"
      },
      borderRadius: {
        card: "16px",
        btn: "12px"
      },
      boxShadow: {
        soft: "0 10px 20px rgba(0,0,0,0.08)",
        softHover: "0 14px 28px rgba(0,0,0,0.12)"
      }
    }
  },
  plugins: []
}
