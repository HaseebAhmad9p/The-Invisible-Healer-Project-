import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
// https://vitejs.dev/config/
export default defineConfig(() => ({
  base: "/", // use absolute paths for BrowserRouter
  envPrefix: ["VITE_", "NEXT_PUBLIC_"],
  server: {
    host: "127.0.0.1",
    port: 8080,
    allowedHosts: [".lhr.life"], // allow localhost.run tunnel domains
    proxy: {
      "/admin": { target: "http://127.0.0.1:8000", changeOrigin: true },
      "/local-files": { target: "http://127.0.0.1:8000", changeOrigin: true },
      "/api/v1": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },
  },
}));
