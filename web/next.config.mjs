// MELK-0029: ما يُراد أن يُفهرَس يُعرض من الخادم. فلا `output: 'export'` ولا
// تحويلُ الصفحات إلى عميلٍ خالص — الفهرسةُ هي سببُ اختيار الويب أصلاً.
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // لا سرَّ يصل المتصفح: أيُّ إعدادٍ يُعرَّف هنا بـ`env` يُحقَن في حزمة العميل.
  // عنوانُ الـ Gateway يُقرأ في وحدة الخادم وحدها (`src/api/gateway.ts`).
  env: {},
};

export default nextConfig;
