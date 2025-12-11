import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
// https://vitejs.dev/config/
export default defineConfig(() => ({
  base: "./", // allow running the built files directly from file://
  server: {
    host: "::",
    port: 8080,
    allowedHosts: [".lhr.life"], // allow localhost.run tunnel domains
  },
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },
  },
}));
