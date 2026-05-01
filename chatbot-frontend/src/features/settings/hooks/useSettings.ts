import { useMemo } from "react";
import { useTheme } from "@/theme/useTheme";
import { useColorTheme, type ColorTheme } from "@/app/providers/ColorThemeProvider";
import { settingsApi } from "../api/settingsApi";

export const useSettings = () => {
  const { theme, setTheme, resolvedTheme } = useTheme();
  const { colorTheme, setColorTheme } = useColorTheme();

  const palettes: Array<{ id: ColorTheme; title: string; description: string; previewClass: string }> = useMemo(
    () => [
      {
        id: "green",
        title: "Emerald Aura",
        description: "Original healing palette with jade and emerald glow.",
        previewClass: "from-[hsl(var(--status-success)/0.7)] to-[hsl(var(--status-success)/0.45)]",
      },
      {
        id: "blue",
        title: "Celestial Blue",
        description: "Calming blue spectrum inspired by night sky energy.",
        previewClass: "from-[hsl(var(--brand-primary)/0.7)] to-[hsl(var(--brand-primary-active)/0.45)]",
      },
    ],
    []
  );

  const savePreferences = async () =>
    settingsApi.savePreferences({
      theme: resolvedTheme,
      colorTheme,
    });

  return {
    palettes,
    theme,
    setTheme,
    colorTheme,
    setColorTheme,
    savePreferences,
  };
};
