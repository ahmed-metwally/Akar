import type { Metadata } from "next";
import type { ReactNode } from "react";
import { cookies } from "next/headers";

import { btnClass } from "@/components/Btn";
import { PageShell } from "@/components/PageShell";
import { ACCOUNT_TYPE_LABEL, AUTH_OUTCOME_TEXT } from "@/lib/account-text";
import { getCurrentAccount } from "@/lib/api/client";
import { enabledSocialProviders, type SocialProvider } from "@/lib/auth";
import { SESSION_COOKIE } from "@/lib/session";

export const metadata: Metadata = {
  title: "حسابي — مِلْك",
  // صفحةُ صاحبِها لا صفحةُ محتوى.
  robots: { index: false, follow: true },
};

type Params = Record<string, string | string[] | undefined>;

function one(value: string | string[] | undefined) {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * حسابي: من أنا، وما أفعله بحسابي — البحثُ لكل حساب، والعرضُ لمن يعرض.
 *
 * **مُصيَّرةٌ من الخادم بلا جافاسكربت**: الرمزُ في كعكةٍ `httpOnly` يقرؤها
 * الخادم. والدخولُ والتسجيلُ صفحاتُ Keycloak (MELK-0042).
 *
 * **ولا رفعَ مستندٍ هنا**: التسجيلُ مرحلةٌ لا علاقةَ لها بالإعلان ولا بالمستندات
 * (MELK-0042، القيدُ الأول). مستندُ الملكية يُرفع مع الإعلان — لكل عقارٍ للفرد
 * (MELK-0004) ولكل مشروعٍ للمطوّر (MELK-0012).
 */
export default async function AccountPage({
  searchParams,
}: {
  searchParams: Promise<Params>;
}) {
  const params = await searchParams;
  const token = (await cookies()).get(SESSION_COOKIE)?.value;

  if (!token) return <SignedOut outcome={AUTH_OUTCOME_TEXT[one(params.auth) ?? ""]} />;

  const result = await getCurrentAccount(token);
  if (!result.ok) {
    if (result.failure === "signed_out") return <SignedOut expired />;
    return (
      <PageShell current="/account" title="حسابي">
        <Notice tone="error">
          {result.failure === "blocked"
            ? "هذا الحسابُ موقوف. والدخولُ ثانيةً لا يغيّر ذلك."
            : "تعذّر تحميلُ حسابك الآن. حاول بعد قليل."}
        </Notice>
      </PageShell>
    );
  }

  const { account } = result;

  return (
    <PageShell current="/account" title="حسابي">
      <section className="card mt-[22px] flex flex-wrap items-center justify-between gap-4 p-5">
        <div>
          <p className="m-0 text-[12.5px] text-muted">الاسمُ الرباعيّ</p>
          <h2 className="m-0 mt-1 text-[20px] font-bold text-title">{account.displayName}</h2>
          <p className="m-0 mt-2">
            <span className="badge-muted">{`حساب ${ACCOUNT_TYPE_LABEL[account.accountType]}`}</span>
          </p>
        </div>
        <form method="post" action="/api/session/logout">
          <button type="submit" className={btnClass("outline", "sm")}>
            خروج
          </button>
        </form>
      </section>

      <div className="mt-[18px] grid gap-[18px] md:grid-cols-2">
        <SeekerCard />
        {account.accountType === "owner" ? (
          <OwnerCard />
        ) : (
          <DeveloperCard />
        )}
      </div>
    </PageShell>
  );
}

function SignedOut({
  expired = false,
  outcome,
}: {
  expired?: boolean;
  outcome?: { ok: boolean; text: string };
}) {
  return (
    <PageShell
      current="/account"
      title="الدخول والتسجيل"
      lead="بريدُك وكلمةُ مرور. والتسجيلُ مرةً: اسمُك الرباعيّ وموبايلك وبريدك، ثم رابطٌ يصل بريدَك."
    >
      {expired ? <Notice tone="info">انتهت جلستك. ادخل ثانيةً.</Notice> : null}
      {outcome ? <Notice tone={outcome.ok ? "info" : "error"}>{outcome.text}</Notice> : null}
      <SocialButtons providers={enabledSocialProviders()} />
      <div className="mt-[22px] grid gap-[18px] md:grid-cols-2">
        <article className="card p-5">
          <h2 className="m-0 text-[17px] font-bold text-title">لك حسابٌ من قبل؟</h2>
          <p className="mt-2 text-[14px] text-muted">
            ادخل ببريدك وكلمة مرورك. ونسيتَها؟ يصلك رابطٌ على بريدك.
          </p>
          <a className={btnClass("accent", "md")} href="/login">
            ادخل
          </a>
        </article>
        <article className="card p-5">
          <h2 className="m-0 text-[17px] font-bold text-title">حسابٌ جديد</h2>
          <p className="mt-2 text-[14px] text-muted">
            لمن يبحث فيحفظ بحثَه، ولمن يعرض عقاراً يملكه، وللمطوّر العقاري. والتصفُّحُ
            لا يحتاج حساباً أصلاً.
          </p>
          <div className="flex flex-wrap gap-2">
            <a className={btnClass("outline", "md")} href="/register">
              أنشئ حساباً
            </a>
            <a className={btnClass("outline", "md")} href="/listings">
              تصفَّح الإعلانات
            </a>
          </div>
        </article>
      </div>
    </PageShell>
  );
}

const SOCIAL_LABEL: Record<SocialProvider, string> = {
  google: "متابعة بحساب Google",
};

/**
 * الدخولُ والتسجيلُ بحسابٍ خارجيّ — زرٌّ واحدٌ للحالتين: أولُ دخولٍ يُنشئ الحساب، ويطلب
 * Keycloak يومها ما نقص من الاسم الرباعيّ والموبايل ونوع الحساب.
 */
function SocialButtons({ providers }: { providers: SocialProvider[] }) {
  if (providers.length === 0) return null;
  return (
    <section className="card mt-[22px] p-5">
      <h2 className="m-0 text-[17px] font-bold text-title">أسرعُ طريق</h2>
      <p className="mt-2 text-[14px] text-muted">
        ادخل أو أنشئ حسابك بحساب Google. وفي أول مرةٍ نسألك عمّا ينقص فقط: اسمُك الرباعيّ
        وموبايلك ونوعُ حسابك.
      </p>
      <div className="flex flex-wrap gap-2">
        {providers.map((p) => (
          <a key={p} className={btnClass("outline", "md")} href={`/login?idp=${p}`}>
            {SOCIAL_LABEL[p]}
          </a>
        ))}
      </div>
    </section>
  );
}

function SeekerCard() {
  return (
    <article className="card p-5">
      <h2 className="m-0 text-[17px] font-bold text-title">البحث</h2>
      <p className="mt-2 text-[14px] text-muted">
        احفظ بحثك ويصلك التنبيهُ عند نشر أول إعلانٍ يطابقه، لا بعده بيومين.
      </p>
      <p className="m-0 mb-3">
        <span className="badge-muted">حفظُ البحث قيدَ الإعداد</span>
      </p>
      <div className="flex flex-wrap gap-2">
        <a className={btnClass("outline", "sm")} href="/listings">
          تصفَّح الإعلانات
        </a>
        <a className={btnClass("outline", "sm")} href="/saved">
          بحثي المحفوظ
        </a>
      </div>
    </article>
  );
}

function OwnerCard() {
  return (
    <article className="card p-5">
      <h2 className="m-0 text-[17px] font-bold text-title">عرضُ عقارك</h2>
      <p className="mt-2 text-[14px] text-muted">
        تُضيف إعلانَك، ومعه مستندُ ملكيةِ العقار ليراجعه إنسان قبل النشر. ولا رفضَ آليّ،
        والمراجعةُ مجانية.
      </p>
      <span className="badge-muted">إضافةُ الإعلان قيدَ الإعداد</span>
    </article>
  );
}

function DeveloperCard() {
  return (
    <article className="card p-5">
      <h2 className="m-0 text-[17px] font-bold text-title">مشروعاتك</h2>
      <p className="mt-2 text-[14px] text-muted">
        يُثبت المطوّرُ كيانَه مرةً، ثم مستنداً لكل مشروع. وتُعرض وحداتُه في قسم
        المشاريع منفصلةً عن إعلانات الأفراد.
      </p>
      <span className="badge-muted">مسارُ المطوّرين قيدَ الإعداد</span>
    </article>
  );
}

function Notice({
  tone,
  children,
}: {
  tone: "ok" | "error" | "info";
  children: ReactNode;
}) {
  if (tone === "error") {
    return (
      <p role="alert" className="form__error mt-3">
        {children}
      </p>
    );
  }
  return (
    <p role="status" className={`mt-3 ${tone === "ok" ? "badge-ok" : "badge-muted"} text-[13px]`}>
      {children}
    </p>
  );
}
