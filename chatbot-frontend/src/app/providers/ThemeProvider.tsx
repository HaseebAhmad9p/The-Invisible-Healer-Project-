import { ThemeProvider as NextThemesProvider, useTheme } from "next-themes";
import { type ReactNode, useEffect } from "react";

type ThemeProviderProps = {
  children: ReactNode;
};

const ThemeAttributeSync = () => {
  const { resolvedTheme, theme } = useTheme();

  useEffect(() => {
    const nextTheme = resolvedTheme ?? theme ?? "dark";
    document.documentElement.setAttribute("data-theme", nextTheme);
  }, [resolvedTheme, theme]);

  return null;
};

const ThemeProvider = ({ children }: ThemeProviderProps) => {
  return (
    <NextThemesProvider
      attribute="class"
      defaultTheme="dark"
      enableSystem={false}
      disableTransitionOnChange
    >
      <ThemeAttributeSync />
      {children}
    </NextThemesProvider>
  );
};

export default ThemeProvider;
