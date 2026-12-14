/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        industrial: {
          bg: "#0b1220",
          panel: "#111c2d",
          elevated: "#172438",
          border: "#26364a",
          muted: "#94a3b8",
          text: "#e8eef5",
          healthy: "#16a37a",
          warning: "#d99a28",
          critical: "#dc4545",
          offline: "#78879a"
        }
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"]
      },
      boxShadow: {
        panel: "0 8px 24px rgb(0 0 0 / 12%)"
      }
    }
  },
  plugins: []
};
