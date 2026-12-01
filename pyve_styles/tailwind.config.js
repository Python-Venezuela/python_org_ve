// tailwind.config.js
const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;

module.exports = {
    darkMode: "class",

    content: [
        // This file lives in pyve_styles. The Django templates sit one level up.
        "../pyve_web/templates/**/*.html",
        "../pyve_web/**/templates/**/*.html",
        "./src/**/*.js",
    ],

    theme: {
        extend: {
            colors: {
                background: token("background"),
                surface: token("surface"),
                foreground: token("foreground"),
                muted: token("muted"),
                divider: token("border"),
                control: token("control-border"),
                focus: token("focus"),

                primary: {
                    DEFAULT: token("primary"),
                    foreground: token("on-primary"),
                },

                secondary: token("secondary"),
                info: token("info"),
                success: token("success"),
                danger: token("danger"),
                "on-color": token("on-color"),

                warning: {
                    DEFAULT: token("warning"),
                    foreground: token("on-warning"),
                },

                brand: {
                    navy: token("brand-navy"),
                },

                flag: {
                    yellow: token("flag-yellow"),
                    blue: token("flag-blue"),
                    red: token("flag-red"),
                },
            },
        },
    },

    plugins: [],
};
