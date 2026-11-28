import type { Config } from "tailwindcss";

// Cada cor vem de um material da sala e tem um significado só (Spec 04, §8).
const config: Config = {
  content: ["./src/**/*.{ts,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        paper: { DEFAULT: "#F7F9F6", dim: "#ECF0EA" },
        sheet: "#FFFFFF",
        ink: { DEFAULT: "#262B33", soft: "#4A515C", faint: "#69707B" },
        line: { DEFAULT: "#D5DAD3", strong: "#8A9189" },
        board: {
          DEFAULT: "#1F5A49",
          deep: "#174437",
          tint: "#E6F0EC",
          line: "#A9C9BD",
        },
        // Tinta sépia, do mesmo tom da madeira da mesa do professor no mapa da sala.
        pen: { DEFAULT: "#7A3B10", tint: "#FBF1E6", line: "#E3C4A3" },
        // Mapa da sala em pixel art: contorno dos sprites, parede e barra pintada.
        room: {
          outline: "#1B1730",
          wall: "#F6F0DF",
          band: "#B9D4C7",
          floor: "#E3B77E",
        },
        mark: {
          DEFAULT: "#C2362F",
          deep: "#9C2A24",
          tint: "#FBEAE8",
          line: "#EDBDB9",
        },
        hi: {
          DEFAULT: "#FFE270",
          tint: "#FFF6CF",
          line: "#DDBF45",
          deep: "#5E4800",
        },
      },
      fontFamily: {
        sans: [
          '"Atkinson Hyperlegible Next Variable"',
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "sans-serif",
        ],
        display: ['"Besley Variable"', "Georgia", "serif"],
      },
      fontSize: {
        xs: ["0.8125rem", { lineHeight: "1.45" }],
        sm: ["0.9375rem", { lineHeight: "1.5" }],
        base: ["1.0625rem", { lineHeight: "1.55" }],
        lg: ["1.25rem", { lineHeight: "1.4" }],
        xl: ["1.5rem", { lineHeight: "1.3" }],
        "2xl": ["2rem", { lineHeight: "1.2" }],
        "3xl": ["2.75rem", { lineHeight: "1.1" }],
        "4xl": ["3.75rem", { lineHeight: "1.04" }],
      },
      borderRadius: {
        card: "4px",
        control: "6px",
        badge: "999px",
      },
      boxShadow: {
        overlay: "0 24px 48px -24px rgb(38 43 51 / 0.5)",
      },
      maxWidth: {
        measure: "34rem",
      },
    },
  },
  plugins: [],
};

export default config;
