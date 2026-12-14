import { defineConfig } from "vite";
import tailwind from "@tailwindcss/vite";
import { resolve } from "node:path";
export default defineConfig({
  base: "/supplylens/",
  plugins: [tailwind()],
  server: { fs: { allow: [resolve("..")] } },
});
