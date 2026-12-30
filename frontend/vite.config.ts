import { defineConfig } from "vite";

export default defineConfig({
  base: "/tourmetry_static/",
  build: {
    outDir: "../custom_components/tourmetry/frontend/dist",
    emptyOutDir: true,
    sourcemap: false,
    lib: {
      entry: "src/tourmetry-panel.ts",
      formats: ["es"],
      fileName: () => "tourmetry-panel.js",
    },
  },
});
