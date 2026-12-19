import { useEffect, useState } from "react";

export type Theme = "light" | "dark";

function initialTheme(): Theme {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("vocab-theme", theme);
  }, [theme]);

  function toggle() {
    setTheme((value) => (value === "dark" ? "light" : "dark"));
  }

  return { theme, toggle };
}
