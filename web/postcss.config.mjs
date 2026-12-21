// Tailwind v4 لا يحتاج ملفَّ إعدادٍ خاصّاً به: التهيئةُ في CSS نفسِه
// (`@theme` في `src/app/globals.css`). وهذا الملفُّ كلُّ ما يلزم.
const config = {
  plugins: {
    "@tailwindcss/postcss": {},
  },
};

export default config;
