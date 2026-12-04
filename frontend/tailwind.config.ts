import type { Config } from "tailwindcss";

// Cada cor vem de um material da sala e tem um significado só (Spec 04, §8).
const config: Config = {
  content: ["./src/**/*.{ts,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        // A mesa: o fundo sobre o qual as folhas brancas ficam.
        paper: { DEFAULT: "#F3F5F1", dim: "#E8ECE5" },
        sheet: "#FFFFFF",
        // Tinta do texto: o verde quase preto de uma lousa apagada.
        ink: { DEFAULT: "#0F1A16", soft: "#46524D", faint: "#69746F" },
        line: { DEFAULT: "#DCE1DA", strong: "#98A29C" },
        board: {
          DEFAULT: "#0E4D3C",
          deep: "#093A2D",
          // A lousa à noite: faixas escuras da página inicial e a barra lateral.
          night: "#0A2A21",
          tint: "#E2EFE9",
          line: "#A5CCBC",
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
          DEFAULT: "#C8372D",
          deep: "#9C2A24",
          tint: "#FBEAE8",
          line: "#EDBDB9",
        },
        hi: {
          DEFAULT: "#FFDF5E",
          tint: "#FFF6CF",
          line: "#DDBF45",
          deep: "#5E4800",
        },
      },
      fontFamily: {
        // Uma família só. A variável troca para a Atkinson em "Letra maior".
        sans: ["var(--font-text)"],
        display: ["var(--font-text)"],
      },
      // Quanto maior a letra, mais fechado o espaço entre elas.
      fontSize: {
        xs: ["0.8125rem", { lineHeight: "1.45", letterSpacing: "0" }],
        sm: ["0.9375rem", { lineHeight: "1.5", letterSpacing: "-0.003em" }],
        base: ["1.0625rem", { lineHeight: "1.55", letterSpacing: "-0.006em" }],
        lg: ["1.25rem", { lineHeight: "1.45", letterSpacing: "-0.012em" }],
        xl: ["1.5rem", { lineHeight: "1.25", letterSpacing: "-0.018em" }],
        "2xl": ["2rem", { lineHeight: "1.14", letterSpacing: "-0.026em" }],
        "3xl": ["2.75rem", { lineHeight: "1.06", letterSpacing: "-0.032em" }],
        "4xl": ["3.75rem", { lineHeight: "1.0", letterSpacing: "-0.038em" }],
        "5xl": ["4.75rem", { lineHeight: "0.98", letterSpacing: "-0.042em" }],
      },
      borderRadius: {
        card: "14px",
        control: "10px",
        frame: "20px",
        badge: "999px",
      },
      boxShadow: {
        // Uma folha pousada na mesa.
        sheet: "0 1px 0 rgb(15 26 22 / 0.03), 0 1px 2px rgb(15 26 22 / 0.04)",
        // A janela do produto, erguida sobre a página.
        frame:
          "0 0 0 1px rgb(15 26 22 / 0.06), 0 2px 4px rgb(15 26 22 / 0.04), 0 24px 48px -20px rgb(15 26 22 / 0.22)",
        overlay: "0 0 0 1px rgb(15 26 22 / 0.06), 0 32px 64px -24px rgb(15 26 22 / 0.45)",
      },
      maxWidth: {
        measure: "34rem",
        wrap: "78rem",
      },
      transitionTimingFunction: {
        out: "cubic-bezier(0.23, 1, 0.32, 1)",
        "in-out": "cubic-bezier(0.77, 0, 0.175, 1)",
      },
    },
  },
  plugins: [],
};

export default config;
