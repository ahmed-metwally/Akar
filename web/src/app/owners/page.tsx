import type { Metadata } from "next";
import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";
import { localHref } from "@/lib/i18n/locale";
import { getT } from "@/lib/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return {
    title: t("مالك عقار"),
    description: t("اعرض وحدتك بنفسك على مِلْك. المراجعة مجانية، والتحصيل بعد القبول."),
  };
}

export default async function OwnersPage() {
  const { t, locale } = await getT();
  const num = (ar: string, en: string) => (locale === "en" ? en : ar);
  return (
    <PageShell
      current="/owners"
      title={t("مالك عقار")}
      lead={t("تعرض وحدتك بنفسك، بلا وسيط يقف بينك وبين الباحث. والمنصة تطلب منك إثباتا لأنها تمنع غيرك من عرض عقارك.")}
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <div className="card__step-num">{num("١", "1")}</div>
          <h2 className="card__title">{t("تثبت هويتك مرة واحدة")}</h2>
          <p className="card__body">
            {t("بطاقة وتحقق حي. تؤخذ مرة لحسابك كله، لا مع كل عقار. والمستندات محفوظة مشفرة بمعزل عن بيانات التطبيق، لا يراها إلا المراجع المسمى، وكل قراءة لها تسجل.")}
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">{num("٢", "2")}</div>
          <h2 className="card__title">{t("تثبت ملكية كل عقار")}</h2>
          <p className="card__body">
            {t("مستند أساسي — سند مسجل، أو حكم صحة ونفاذ، أو إعلام وراثة، أو عقد عرفي، أو توكيل خاص بالعقار.")}{" "}
            <strong>{t("ولا يطلب عداد.")}</strong>
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">{num("٣", "3")}</div>
          <h2 className="card__title">{t("يراجعها إنسان")}</h2>
          <p className="card__body">
            {t("يطابق الاسم آليا حيث يصح، ويحال ما عداه إلى مراجع يكتب القاعدة التي حكم بها.")}{" "}
            <strong>{t("ولا رفض آلي في هذا المسار بالمرة.")}</strong>
          </p>
        </article>
      </div>

      <div className="grid grid--3" style={{ marginTop: 18 }}>
        <article className="card card--step">
          <h2 className="card__title">{t("السند باسم غيرك؟")}</h2>
          <p className="card__body">
            {t("الميراث والشراء بعقد عرفي قديم يتركان الورقة باسم غير صاحبها اليوم — وهو في مصر القاعدة لا الاستثناء. فيحال ما لا تطابقه الآلة إلى مراجع يراه،")}{" "}
            <strong>{t("ولا يرفض لأنها لم تطابقه.")}</strong>
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("المراجعة مجانية")}</h2>
          <p className="card__body">
            {t("لا يطلب منك شيء قبل المراجعة. والتحصيل")}{" "}
            <strong>{t("بعد القبول")}</strong>
            {t("، فلا توجد حالة «مدفوع ومرفوض» في هذه المنصة أصلا — ولا مسار استرداد لأنها لا تنشأ.")}{" "}
            <strong>{t("ورسم واحد للبيع والإيجار سواء")}</strong>
            {t(": هو ثمن المراجعة لا نسبة من الصفقة، والمسار واحد في الحالين.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("رقمك لك")}</h2>
          <p className="card__body">
            {t("لا يعرض رقمك في الفهرس ولا على بطاقة. وإن أذنت بواتساب على إعلان، يصل الرقم")}{" "}
            <strong>{t("لباحث مسجل وحده")}</strong>{" "}
            {t("حين يضغط — لا لكل من يتصفح. والإذن لكل إعلان على حدة، وتسحبه متى شئت.")}
          </p>
        </article>
      </div>

      {/* **وما لا تشهد به المنصةُ يُقال** (MELK-0052): ثماني وثائقَ استشاريةٍ
          اقترحت مندوباً يعاين، وشارةَ «تم الفحص». وصمتُ الصفحة عن ذلك يجعل
          الباحثَ يفترض ما لم يُقَل، والمالكَ يَعِد بما لا تضمنه. */}
      <article className="card card--step" style={{ marginTop: 18 }}>
        <h2 className="card__title">{t("وما لا تشهد به المنصة")}</h2>
        <p className="card__body">
          {t("شهادتنا على")} <strong>{t("الورق")}</strong>
          {t(": هوية تثبت مرة، ودليل ملكية يراجعه مراجع مسمى عن بعد.")}{" "}
          <strong>{t("ولا أحد يزور العقار")}</strong>{" "}
          {t("— فلا سلامة مبنى، ولا مطابقة حدود أرض، ولا صدق صورة، ولا شارة «تم الفحص» على إعلان دون آخر.")}
        </p>
      </article>

      <div className="ctaband" style={{ marginTop: 26 }}>
        <div>
          <h2 className="ctaband__title">{t("جاهز تعرض؟")}</h2>
          <p className="ctaband__body">
            {t("ابدأ بحسابك، ثم أضف عقارك وقدم إثباته.")}
          </p>
        </div>
        <a className={btnClass("accent", "lg")} href={localHref(locale, "/register")}>
          {t("ابدأ الآن")}
        </a>
      </div>
    </PageShell>
  );
}
