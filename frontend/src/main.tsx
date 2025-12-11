import { createRoot } from "react-dom/client";
import App from "./app/App";
import "./styles/global.css";
import ThemeProvider from "./app/providers/ThemeProvider";
import { ColorThemeProvider } from "./app/providers/ColorThemeProvider";

createRoot(document.getElementById("root")!).render(
  <ThemeProvider>
    <ColorThemeProvider>
      <App />
    </ColorThemeProvider>
  </ThemeProvider>
);
