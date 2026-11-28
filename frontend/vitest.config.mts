import { defineConfig } from "vitest/config";

// Testes da lógica pura de src/lib. Componentes seguem cobertos por typecheck e build.
export default defineConfig({
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"],
  },
});
