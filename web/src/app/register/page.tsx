import type { Metadata } from "next";

import { PageShell } from "@/components/PageShell";
import { CodeStep, PhoneStep } from "@/components/RegisterForm";

export const metadata: Metadata = {
  title: "إنشاءُ حساب — مِلْك",
  // **ولا تُفهرَس**: صفحةُ إجراءٍ لا صفحةُ محتوى، وخطوتُها في الرابط.
  robots: { index: false, follow: true },
};

type Params = Record<string, string | string[] | undefined>;

function one(value: string | string[] | undefined) {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * التسجيل: رقمٌ ⟵ رمزٌ واسمٌ ونوع (تذكرة #252 · #65).
 *
 * **والخطوةُ في الرابط لا في حالةِ متصفّح**: الصفحةُ مُصيَّرةٌ من الخادم
 * وتعمل بلا جافاسكربت، وزرُّ الرجوع يعمل، والتحويلةُ 303 تمنع إعادةَ الإرسال.
 */
export default async function RegisterPage({
  searchParams,
}: {
  searchParams: Promise<Params>;
}) {
  const params = await searchParams;
  const challenge = one(params.challenge);
  const onCodeStep = one(params.step) === "code" && !!challenge;

  return (
    <PageShell
      current="/register"
      title="إنشاءُ حساب"
      lead={
        onCodeStep
          ? "أدخِل الرمزَ الذي وصلك، واسمَك الرباعيَّ كما في البطاقة."
          : "برقمِ موبايلك. ولا تحتاج حساباً لتتصفّح الإعلانات."
      }
    >
      <div className="form__wrap">
        {onCodeStep ? (
          <CodeStep challengeId={challenge} error={one(params.error)} />
        ) : (
          <PhoneStep error={one(params.error)} phone={one(params.phone)} />
        )}
      </div>
    </PageShell>
  );
}
