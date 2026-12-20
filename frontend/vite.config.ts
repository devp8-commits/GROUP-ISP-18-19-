import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// base "./" lets the build run from GitHub Pages or any sub-folder (the app uses hash routes).
export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss()],
});
