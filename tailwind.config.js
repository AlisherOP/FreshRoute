/** Tailwind build config. Rebuild the CSS after changing templates:
 *    npm run build:css      (or `npm run watch:css` while designing)
 * The output, static/css/tailwind.css, is committed so the server needs no Node.
 */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./*/templates/**/*.html",
    "./static/fx/**/*.js",
    "./accounts/**/*.py",
    "./customers/**/*.py",
    "./orders/**/*.py",
    "./restaurants/**/*.py",
    "./delivery/**/*.py",
    "./dashboard/**/*.py",
  ],

    darkMode: "class",
    theme: {
      extend: {
        colors: {
          "surface-container-lowest": "#0e0e0e",
          "surface-container-low": "#1c1b1b",
          "surface-container": "#201f1f",
          "surface-container-high": "#2a2a2a",
          "surface-container-highest": "#353534",
          "surface-variant": "#353534",
          "surface-bright": "#3a3939",
          "surface-dim": "#131313",
          "surface": "#131313",
          "background": "#131313",
          "on-surface": "#e5e2e1",
          "on-surface-variant": "#e7bdb2",
          "on-background": "#e5e2e1",
          "inverse-surface": "#e5e2e1",
          "primary": "#ffb5a0",
          "on-primary": "#601400",
          "primary-container": "#ff5625",
          "on-primary-container": "#541100",
          "primary-fixed": "#ffdbd1",
          "secondary": "#ffb77d",
          "secondary-fixed": "#ffdcc3",
          "secondary-container": "#fd8b00",
          "on-secondary-container": "#603100",
          "tertiary": "#c8c6c5",
          "tertiary-fixed": "#e4e2e1",
          "outline": "#ad887e",
          "outline-variant": "#5d4038",
          "error": "#ffb4ab",
          "error-container": "#93000a",
          "on-error-container": "#ffdad6"
        },
        borderRadius: {
          "DEFAULT": "0.25rem",
          "lg": "0.5rem",
          "xl": "0.875rem",
          "full": "9999px"
        },
        spacing: {
          "gutter": "1.25rem",
          "space-xs": "0.25rem",
          "space-sm": "0.5rem",
          "space-md": "1rem",
          "space-lg": "1.5rem",
          "space-xl": "2.75rem",
          "margin": "1.25rem",
          "margin-desktop": "3rem",
          "gutter-desktop": "1.75rem"
        },
        fontFamily: {
          "display-xl": ["Bricolage Grotesque", "sans-serif"],
          "display-xl-mobile": ["Bricolage Grotesque", "sans-serif"],
          "headline-lg": ["Bricolage Grotesque", "sans-serif"],
          "headline-lg-mobile": ["Bricolage Grotesque", "sans-serif"],
          "headline-md": ["Bricolage Grotesque", "sans-serif"],
          "headline-sm": ["Bricolage Grotesque", "sans-serif"],
          "body-lg": ["Hanken Grotesk", "sans-serif"],
          "body-md": ["Hanken Grotesk", "sans-serif"],
          "body-sm": ["Hanken Grotesk", "sans-serif"],
          "label-lg": ["Hanken Grotesk", "sans-serif"],
          "label-md": ["Hanken Grotesk", "sans-serif"],
          "label-sm": ["Hanken Grotesk", "sans-serif"]
        },
        fontSize: {
          "display-xl":         ["clamp(2.6rem, 2rem + 3vw, 4.5rem)", { "lineHeight": "1.04", "letterSpacing": "-0.04em", "fontWeight": "800" }],
          "display-xl-mobile":  ["2.6rem", { "lineHeight": "1.06", "letterSpacing": "-0.035em", "fontWeight": "800" }],
          "headline-lg":        ["clamp(2rem, 1.6rem + 1.6vw, 2.75rem)", { "lineHeight": "1.12", "letterSpacing": "-0.03em", "fontWeight": "700" }],
          "headline-lg-mobile": ["2rem", { "lineHeight": "1.15", "letterSpacing": "-0.025em", "fontWeight": "700" }],
          "headline-md":        ["clamp(1.5rem, 1.3rem + 0.8vw, 1.875rem)", { "lineHeight": "1.2", "letterSpacing": "-0.02em", "fontWeight": "700" }],
          "headline-sm":        ["1.3125rem", { "lineHeight": "1.3", "letterSpacing": "-0.01em", "fontWeight": "600" }],
          "body-lg":            ["1.1875rem", { "lineHeight": "1.65", "letterSpacing": "-0.005em", "fontWeight": "400" }],
          "body-md":            ["1rem",      { "lineHeight": "1.6", "letterSpacing": "0em", "fontWeight": "400" }],
          "body-sm":            ["0.9375rem", { "lineHeight": "1.5", "letterSpacing": "0em", "fontWeight": "400" }],
          "label-lg":           ["1rem",      { "lineHeight": "1.35", "letterSpacing": "0.01em", "fontWeight": "600" }],
          "label-md":           ["0.9375rem", { "lineHeight": "1.3", "letterSpacing": "0.02em", "fontWeight": "600" }],
          "label-sm":           ["0.8125rem", { "lineHeight": "1.25", "letterSpacing": "0.05em", "fontWeight": "700" }]
        }
      }
    }
};
