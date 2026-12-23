/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        clinical: {
          blue: "#0088CA",
          blueDark: "#006BA1",
          amber: "#FF9C25",
          amberDark: "#D97706",
          text: "#333333",
          muted: "#5C6B73",
          bg: "#F5F8FA",
          border: "#E2E8F0",
          match: "#16A34A",
          nomatch: "#DC2626",
          slate: "#64748B",
        },
      },
    },
  },
  plugins: [],
};
