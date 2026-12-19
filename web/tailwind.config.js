/** Thème SafeAI : bleu nuit (barre latérale), rouge sécurité (logo), jaune chantier, fond béton clair. */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#fdeced", 100: "#fbd4d6", 200: "#f6a9ad", 300: "#f07278", 400: "#ea3c44",
          500: "#e30613", 600: "#c10511", 700: "#9e040e", 800: "#7c030b", 900: "#5a0208",
        },
        night: {
          50: "#eef3fa", 100: "#d9e3f2", 200: "#b3c6e3", 300: "#7f9cc9", 400: "#4d70a8", 500: "#2f528a",
          600: "#1f3d6e", 700: "#163058", 800: "#0f2444", 900: "#0b1f3a", 950: "#071427",
        },
        slate: {
          50: "#f7f8fa", 100: "#eff1f5", 200: "#e2e6ed", 300: "#cbd2dc", 400: "#9aa4b4",
          500: "#6b7385", 600: "#525a6b", 700: "#3d4452", 800: "#272c36", 900: "#1b1f2a", 950: "#11141b",
        },
        site: { 50: "#fffaeb", 100: "#fff1c6", 300: "#ffd666", 400: "#ffc222", 500: "#f5a700", 600: "#c98a00", 700: "#9a6b00" },
        status: { securise: "#2e9d46", attention: "#e0a400", danger: "#d92d20", a_verifier: "#7a5af8" },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "Segoe UI", "Roboto", "sans-serif"],
        display: ["'Plus Jakarta Sans'", "Inter", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(27,31,42,.04), 0 1px 3px rgba(27,31,42,.06)",
        lift: "0 12px 32px -12px rgba(11,31,58,.28)",
      },
      borderRadius: { "2xl": "1.1rem" },
    },
  },
  plugins: [],
};
