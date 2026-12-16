import { PageShell } from "@/components/PageShell";

export const metadata = { title: "عن مِلْك" };

export default function AboutPage() {
  return (
    <PageShell
      current="/about"
      title="عن مِلْك"
      lead="سوقُ عقاراتٍ في محافظة الشرقية، هدفه أن يعرض المالكُ عقاره للباحث مباشرةً بأقلّ وسيطٍ ممكن."
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">لماذا بُنيت</h2>
          <p className="card__body">
            السمسار يعرض عقاراً لا يملكه مقابل عائدٍ على الوساطة. وبُعدُه عن هذه
            المنصة ليس ميزةً فيها، بل سببُ وجودها.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">ما الذي يُثبَت</h2>
          <p className="card__body">
            هوية المُعلِن مرةً واحدة، وملكيةُ كلِّ عقارٍ على حدة: مستندٌ أساسيٌّ
            وملكيةُ عدّاد، يراجعهما إنسانٌ ويكتب القاعدة التي حكم بها.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">ما لا نفعله</h2>
          <p className="card__body">
            لا نعرض أرقام تليفونات، ولا ننشر إعلاناتٍ مصطنعة، ولا نرتّب النتائج
            بمقابلٍ مدفوع ولا باكتمال البيانات.
          </p>
        </article>
      </div>
    </PageShell>
  );
}
