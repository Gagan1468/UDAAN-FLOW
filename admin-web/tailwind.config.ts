import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        y2k: {
          blue: "#0066FF",
          blueDeep: "#0044CC",
          pink: "#FF2E93",
          lime: "#7CFF00",
          limeSafe: "#15803D",
          chromeLight: "#F8FAFC",
          chromeMid: "#CBD5E1",
          chromeDark: "#64748B",
          ink: "#0F172A",
        },
      },
      boxShadow: {
        "y2k-card": "0 10px 25px -5px rgba(0, 68, 204, 0.16), inset 0 2px 0 rgba(255, 255, 255, 0.9)",
        "y2k-pill": "0 6px 14px rgba(0, 102, 255, 0.35), inset 0 2px 1px rgba(255, 255, 255, 0.65)",
        "y2k-pink": "0 6px 14px rgba(255, 46, 147, 0.35), inset 0 2px 1px rgba(255, 255, 255, 0.65)",
      },
    },
  },
  plugins: [],
};

export default config;
