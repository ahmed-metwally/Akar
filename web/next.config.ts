import type { NextConfig } from "next";

// الـ Gateway هو السطح الوحيد (MELK-0029): لا عنوان خدمةٍ هنا بحال، وعنوانه
// يُقرأ في الخادم وحده من البيئة، فلا يصل المتصفح.
const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
};

export default nextConfig;
