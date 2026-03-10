import { createRoot } from "react-dom/client";
import App from "./app/App";
import "./styles/global.css";
import { ColorThemeProvider } from "./app/providers/ColorThemeProvider";
import ThemeProvider from "@/theme/ThemeProvider";

createRoot(document.getElementById("root")!).render(
  <ThemeProvider>
    <ColorThemeProvider>
      <App />
    </ColorThemeProvider>
  </ThemeProvider>
);
