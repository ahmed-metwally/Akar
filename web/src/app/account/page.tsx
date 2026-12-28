import type { Metadata } from "next";
import type { ReactNode } from "react";
import { cookies } from "next/headers";

import { btnClass } from "@/components/Btn";
import { PageShell } from "@/components/PageShell";
import { ACCOUNT_TYPE_LABEL, DOCUMENT_KINDS, UPLOAD_TEXT } from "@/lib/account-text";
import { getCurrentAccount } from "@/lib/api/client";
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
 * الخادم، والنماذجُ تُرسَل إلى مُعالِجاتٍ على أصلنا. فلا رمزَ في المتصفح.
 */
export default async function AccountPage({
  searchParams,
}: {
  searchParams: Promise<Params>;
}) {
  const params = await searchParams;
  const token = (await cookies()).get(SESSION_COOKIE)?.value;

  if (!token) return <SignedOut />;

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
  const upload = UPLOAD_TEXT[one(params.upload) ?? ""];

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
          <OwnerCard upload={upload} />
        ) : (
          <DeveloperCard />
        )}
      </div>
    </PageShell>
  );
}

function SignedOut({ expired = false }: { expired?: boolean }) {
  return (
    <PageShell
      current="/account"
      title="الدخول والتسجيل"
      lead="برقمِ موبايلك ورمزٍ يصلك في رسالة. ورقمٌ سجّل من قبل يدخل بالرمز نفسه."
    >
      {expired ? <Notice tone="info">انتهت جلستك. ادخل ثانيةً برقمك.</Notice> : null}
      <div className="mt-[22px] grid gap-[18px] md:grid-cols-2">
        <article className="card p-5">
          <h2 className="m-0 text-[17px] font-bold text-title">تبحث عن عقار؟</h2>
          <p className="mt-2 text-[14px] text-muted">
            التصفُّحُ لا يحتاج حساباً. والحسابُ لمن يريد أن يحفظ بحثَه ويُخبَر بأول
            إعلانٍ يطابقه.
          </p>
          <a className={btnClass("outline", "md")} href="/listings">
            تصفَّح الإعلانات
          </a>
        </article>
        <article className="card p-5">
          <h2 className="m-0 text-[17px] font-bold text-title">تعرض عقاراً تملكه؟</h2>
          <p className="mt-2 text-[14px] text-muted">
            تُنشئ حسابك، ثم تُثبت هويتك مرةً وملكيةَ عقارك. والمراجعةُ مجانية.
          </p>
          <a className={btnClass("accent", "md")} href="/register">
            ادخل أو أنشئ حساباً
          </a>
        </article>
      </div>
    </PageShell>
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

function OwnerCard({ upload }: { upload?: { ok: boolean; text: string } }) {
  return (
    <article className="card p-5">
      <h2 className="m-0 text-[17px] font-bold text-title">عرضُ عقارك</h2>
      <p className="mt-2 text-[14px] text-muted">
        ارفع مستنداتك ليراجعها إنسان: البطاقةُ مرةً للحساب كلِّه، ومستندُ ملكيةٍ
        لكل عقار. ولا رفضَ آليّ.
      </p>
      {upload ? <Notice tone={upload.ok ? "ok" : "error"}>{upload.text}</Notice> : null}
      {/*
        **ولا معرّفَ مالكٍ في النموذج** (تذكرة #244): البوّابةُ تأخذه من الرمز،
        فلا يُرفع مستندٌ باسم غيرك.
      */}
      <form
        method="post"
        action="/api/evidence"
        encType="multipart/form-data"
        className="form"
      >
        <fieldset className="form__set">
          <legend className="form__legend">نوعُ المستند</legend>
          {DOCUMENT_KINDS.map((kind, index) => (
            <label key={kind.value} className="form__radio">
              <input
                type="radio"
                name="kind"
                value={kind.value}
                defaultChecked={index === 0}
                required
              />
              <b>{kind.label}</b>
              <span className="form__hint">{kind.hint}</span>
            </label>
          ))}
        </fieldset>
        <label className="form__label" htmlFor="file">
          الملفّ — صورة JPG أو PNG، أو PDF، حتى ٨ ميجابايت
        </label>
        <input
          id="file"
          name="file"
          type="file"
          accept="image/jpeg,image/png,application/pdf"
          required
          className="form__input"
        />
        <label className="form__radio">
          <input type="checkbox" name="consent" value="yes" required />
          <span className="col-span-2 text-[13px]">
            أوافق على حفظ هذا المستند مشفّراً لمراجعة ملكيتي. لا يراه إلا المراجِع،
            وكلُّ قراءةٍ له تُسجَّل.
          </span>
        </label>
        <button type="submit" className={btnClass("accent", "md")}>
          ارفع المستند
        </button>
      </form>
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
