import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { viteSingleFile } from "vite-plugin-singlefile";

export default defineConfig(({ mode }) => {
  const singleFile = mode === "singlefile";
  return {
    base: "./",
    plugins: singleFile ? [react(), viteSingleFile()] : [react()],
    build: {
      outDir: singleFile ? "dist-offline" : "dist",
      emptyOutDir: true,
      target: "es2022",
      assetsInlineLimit: singleFile ? 100_000_000 : 4096,
      cssCodeSplit: !singleFile,
      rollupOptions: singleFile
        ? {
            output: {
              inlineDynamicImports: true,
            },
          }
        : undefined,
    },
  };
});
