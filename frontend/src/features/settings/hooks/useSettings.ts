import { useEffect, useMemo, useState } from "react";
import { useTheme } from "next-themes";
import { useColorTheme, type ColorTheme } from "@/app/providers/ColorThemeProvider";
import { settingsApi } from "../api/settingsApi";

export const useSettings = () => {
  const { theme = "light", setTheme } = useTheme();
  const { colorTheme, setColorTheme } = useColorTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  const isDark = mounted && theme === "dark";

  const palettes: Array<{ id: ColorTheme; title: string; description: string; previewClass: string }> = useMemo(
    () => [
      {
        id: "green",
        title: "Emerald Aura",
        description: "Original healing palette with jade and emerald glow.",
        previewClass: "from-emerald-500/70 to-emerald-700/50",
      },
      {
        id: "blue",
        title: "Celestial Blue",
        description: "Calming blue spectrum inspired by night sky energy.",
        previewClass: "from-sky-500/70 to-indigo-700/50",
      },
    ],
    []
  );

  const toggleTheme = (checked: boolean) => setTheme(checked ? "dark" : "light");

  const savePreferences = async () =>
    settingsApi.savePreferences({
      theme: isDark ? "dark" : "light",
      colorTheme,
    });

  return {
    palettes,
    isDark,
    colorTheme,
    setColorTheme,
    toggleTheme,
    mounted,
    savePreferences,
  };
};
