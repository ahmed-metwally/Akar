import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { HeroStage } from "./HeroStage";
import { ListingCard, type ListingCardView } from "./ListingCard";
import { ListingGrid } from "./ListingGrid";
import { ResultsToolbar } from "./ResultsToolbar";
import { AreaPicker } from "./AreaPicker";
import { AreaRail } from "./AreaRail";
import { SearchTabs, readSection } from "./SearchTabs";
import { DoorGrid } from "./DoorGrid";
import { FilterBar } from "./FilterBar";
import { ACCOUNT_TYPES, CodeStep, FAILURE_TEXT, PhoneStep } from "./RegisterForm";
import { Sidebar } from "./Sidebar";
import { SiteFooterView } from "./SiteFooter";
import { TopBar } from "./TopBar";

afterEach(cleanup);

const listing: ListingCardView = {
  id: "4821",
  reference: "100042",
  title: "شقة في حي الجامعة",
  markaz: "الزقازيق",
  purpose: "sale",
  price: 1450000,
  rooms: 3,
  bathrooms: 2,
  areaSize: 120, areaUnit: "م²",
  coverPhoto: "9f1c0d2e-0000-4000-8000-00000000c0ve",
  whatsapp: true,
};

describe("TopBar", () => {
  it("يسِم الصفحةَ الحالية لقارئ الشاشة", () => {
    render(<TopBar current="/listings" />);
    expect(screen.getByRole("link", { current: "page" }).textContent).toBe(
      "بحث متقدم",
    );
  });

  it("لا يربط إلى صفحةٍ غير قائمة", () => {
    render(<TopBar current="/" />);
    const nav = screen.getByRole("navigation", { name: "التنقّل الرئيسي" });
    const hrefs = Array.from(nav.querySelectorAll("a")).map((a) => a.getAttribute("href"));
    // `/map` صفحةٌ قائمةٌ منذ تذكرة 269 — الخريطةُ وجهةٌ لا وسيطُ عرض.
    expect(hrefs).toEqual([
      "/", "/listings", "/map", "/about", "/services", "/blog", "/contact",
    ]);
  });
});

describe("Sidebar", () => {
  it("لا يحمل مرشِّحاتٍ البتّة — سطحُ التصفية واحدٌ وهو FilterBar", () => {
    const { container } = render(<Sidebar current="/listings" />);
    // كان هنا نموذجُ تصفيةٍ ثانٍ يسأل ما يسأله شريطُ الواجهة نفسُه، فيظهر
    // السطحان على شاشةٍ واحدة. وهذا الفحصُ يمنع عودتَه.
    expect(container.querySelector("form")).toBeNull();
    expect(container.querySelectorAll("select")).toHaveLength(0);
  });

  it("يعلن أن الرسائل ليست متاحةً بعد، ويُبقي حسابي طريقاً مفتوحاً", () => {
    const { container } = render(<Sidebar current="/listings" />);
    const pending = container.querySelector("[data-pending]")!;
    expect(pending.getAttribute("aria-disabled")).toBe("true");
    expect(pending.textContent).toContain("رسائلي");
    expect(screen.getByRole("link", { name: /حسابي/ }).getAttribute("href")).toBe("/account");
  });
});

describe("FilterBar", () => {
  // عُقَدٌ على شكل ما يُرجعه العقد، لا أسماءٌ مجرّدة: المُرسَلُ معرّفٌ ثابت
  // لأن أسماءَ المراكز تتكرّر بين المحافظات (MELK-0038).
  const node = (id: string, level: number, parent: string | null, ar: string) => ({
    id, level, parent_id: parent, name_ar: ar, name_en: id, slug: id.toLowerCase(),
  });
  const GOVS = [node("EG007", 1, null, "الشرقية"), node("EG001", 1, null, "القاهرة")];
  const MARKAZ = [node("EG007014", 2, "EG007", "أبوكبير"), node("EG007011", 2, "EG007", "ههيا")];
  const base = { purpose: "sale" } as const;

  function bar(extra: Record<string, string> = {}) {
    return render(
      <FilterBar state={{ ...base, ...extra }} governorates={GOVS} markazes={MARKAZ} />,
    );
  }

  it("نموذجٌ يُرسَل إلى صفحة النتائج، فيعمل بلا جافاسكربت", () => {
    const { container } = bar();
    const form = container.querySelector("form.filterbar")!;
    expect(form.getAttribute("action")).toBe("/listings");
    expect(form.getAttribute("method")).toBe("get");
    expect(screen.getAllByRole("button", { name: /بحث/ }).length).toBeGreaterThan(0);
  });

  it("حقولُ اللوحات موجودةٌ في الـ DOM ولو كانت مطويّة", () => {
    // **وهذا هو السبب في أنها `details` لا حالةُ React**: لوحةٌ تُركَّب عند
    // الفتح تجعل حقولَها غائبةً عن النموذج حتى يُفتح — فالباحثُ بلا جافاسكربت
    // لا يملك إلا صندوقَ النصّ.
    const { container } = bar();
    for (const name of ["min_price", "max_price", "min_rooms", "min_bathrooms",
                        "min_area", "max_area", "finishing", "gov", "area_id",
                        "type", "sort"]) {
      expect(container.querySelector(`[name="${name}"]`)).not.toBeNull();
    }
    for (const chip of container.querySelectorAll("details.chip")) {
      expect((chip as HTMLDetailsElement).open).toBe(false);
    }
  });

  it("الشريحةُ تفتح وتُغلق", () => {
    const { container } = bar();
    const chip = container.querySelector<HTMLDetailsElement>('[data-chip="price"]')!;
    const face = chip.querySelector("summary")!;
    expect(chip.open).toBe(false);
    fireEvent.click(face);
    // jsdom لا يُحرّك `details` بالنقر كما يفعل المتصفّح، فالتبديلُ صريح.
    chip.open = true;
    expect(chip.open).toBe(true);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(chip.open).toBe(false);
  });

  it("صندوقٌ حرٌّ واحد يقبل رقمَ الإعلان أو اسمَ المكان", () => {
    bar({ q: "100042" });
    const box = screen.getByLabelText("ابحث برقم الإعلان أو باسم المركز") as HTMLInputElement;
    expect(box.getAttribute("name")).toBe("q");
    expect(box.value).toBe("100042");
  });

  it("يُعلِّم الغرضَ القائم على أنه المختار", () => {
    render(<FilterBar state={{ purpose: "rent" }} governorates={GOVS} markazes={MARKAZ} />);
    expect((screen.getByRole("radio", { name: "للإيجار" }) as HTMLInputElement).checked).toBe(true);
    expect((screen.getByRole("radio", { name: "للبيع" }) as HTMLInputElement).checked).toBe(false);
  });

  it("الغرفُ تُرسَل `min_rooms` لا `rooms`، لأن «‎+3‎» أقلُّ عددٍ لا عددٌ بعينه", () => {
    const { container } = bar({ minRooms: "3" });
    expect(container.querySelector('[name="rooms"]')).toBeNull();
    const chosen = container.querySelector<HTMLInputElement>('[name="min_rooms"]:checked')!;
    expect(chosen.value).toBe("3");
    // «+3» مرتان: للغرف وللحمّامات. والصفّان متوازيان بقصد، فالتأكيدُ عليهما
    // معاً لا على واحدٍ يُنتقى بالصدفة.
    expect(screen.getAllByText("+3")).toHaveLength(2);
  });

  it("يُرجِع ما اختاره الباحثُ من قبل إلى حقوله", () => {
    const { container } = bar({
      governorate: "EG007", areaId: "EG007011", type: "apartment", sort: "price_asc",
      minPrice: "500000", maxArea: "250", finishing: "finished",
    });
    const value = (name: string) =>
      container.querySelector<HTMLInputElement>(`[name="${name}"]`)!.value;
    expect(value("min_price")).toBe("500000");
    expect(value("max_area")).toBe("250");
    const checked = (name: string) =>
      container.querySelector<HTMLInputElement>(`[name="${name}"]:checked`)!.value;
    // المحافظةُ والمركزُ منسدلتان لا أزرارَ راديو: 365 مركزاً لا تُعرض أزراراً.
    const selected = (name: string) =>
      container.querySelector<HTMLSelectElement>(`select[name="${name}"]`)!.value;
    expect(selected("gov")).toBe("EG007");
    expect(selected("area_id")).toBe("EG007011");
    expect(checked("type")).toBe("apartment");
    expect(checked("sort")).toBe("price_asc");
    expect(checked("finishing")).toBe("finished");
  });

  it("الشريحةُ تقول اختيارَها بدل اسمها، وتُعلَّم نشطة", () => {
    const { container } = bar({ minPrice: "500000", maxPrice: "2000000" });
    const chip = container.querySelector('[data-chip="price"]')!;
    expect(chip.className).toContain("chip--on");
    // بكلمتين لا بشَرطة: الشَّرطةُ بين رقمين لاتينيين في سياقٍ عربي تُعيد
    // ترتيبَهما بالعين، فيرى الباحثُ حدَّه الأقصى في موضع الأدنى.
    const face = chip.querySelector("summary")!.textContent ?? "";
    expect(face).toContain("من");
    expect(face).toContain("إلى");
    const quiet = container.querySelector('[data-chip="place"]')!;
    expect(quiet.className).not.toContain("chip--on");
    expect(quiet.querySelector("summary")!.textContent).toContain("المكان");
  });

  it("يرتّب بالأحدث والسعر والمساحة — وصارت المساحةُ ممكنةً بإسقاطها على الإعلان", () => {
    const { container } = bar();
    const values = Array.from(
      container.querySelectorAll<HTMLInputElement>('[name="sort"]'),
    ).map((i) => i.value);
    expect(values).toEqual(["newest", "price_asc", "price_desc", "area_desc", "area_asc"]);
  });

  it("لا يَعِد بما لا بياناتِ له: لا إطلالةَ ولا دفعَ ولا وسائلَ راحة", () => {
    const { container } = bar();
    const text = container.textContent ?? "";
    // صفاتُ شريحة المطوّرين، وموضعُها فهرسٌ ثانٍ (MELK-0012). وشريحةٌ تفتح
    // على فراغٍ أسوأ من غيابها.
    for (const absent of ["إطلالة", "الدفع", "وسائل الراحة", "كمبوند"]) {
      expect(text).not.toContain(absent);
    }
  });

  it("ولا رقمَ نتائجَ مخترعاً بجوار خيار", () => {
    const { container } = bar();
    for (const label of container.querySelectorAll(".picks__opt, .counts__opt")) {
      expect(label.textContent).not.toMatch(/\(\s*\d+\s*\)/);
    }
  });
});

describe("SiteFooter", () => {
  // عُقَدٌ كما تصل من `‎/areas/with-listings‎`. والأعمدةُ تُبنى منها لا من قائمةٍ
  // مكتوبةٍ بيد: تلك كانت تنحاز إلى محافظةٍ بعينها وتَعِد بمخزونٍ قد لا يوجد.
  const PLACES = [
    { id: "EG007014", name_ar: "أبوكبير" },
    { id: "EG007", name_ar: "الشرقية" },
  ];

  it("يبني روابطَه من عُقَدٍ حقيقيةٍ تقصد صفحةَ النتائج بالمعرّف", () => {
    render(<SiteFooterView browse={PLACES} />);
    const link = screen.getAllByRole("link", { name: /عقاراتٌ للبيع في أبوكبير/ })[0]!;
    expect(link.getAttribute("href")).toBe("/listings?purpose=sale&area_id=EG007014");
  });

  it("ولا محافظةَ مكتوبةً بيدٍ في سطر العلامة", () => {
    const { container } = render(<SiteFooterView browse={PLACES} />);
    const brand = container.querySelector("[data-brand]")!.textContent ?? "";
    // المنصةُ تغطّي مصر كلَّها؛ وذكرُ محافظةٍ في العلامة يُضيّقها بلا سبب.
    expect(brand).toContain("مصر");
    expect(brand).not.toContain("محافظة الشرقية");
  });

  it("لا يَعِد بما لا نملك: لا متاجرَ تطبيقاتٍ ولا تواصلاً اجتماعياً ولا كمبوندات", () => {
    const { container } = render(<SiteFooterView browse={PLACES} />);
    const text = container.textContent ?? "";
    // شارةُ متجرٍ لا تَنقر، وأيقونةُ حسابٍ لا وجودَ له، وعمودُ كمبوندات —
    // كلُّها زينةٌ تكذب. وتعود حين تصير حقيقية.
    for (const empty of ["App Store", "Google Play", "فيسبوك", "إنستغرام", "كمبوند", "الأكثر بحثاً"]) {
      expect(text).not.toContain(empty);
    }
  });

  it("يُكرّر قاعدةَ التواصل داخل المنصة في كل صفحة", () => {
    render(<SiteFooterView browse={PLACES} />);
    expect(screen.getByText(/لا يُعرض رقمُ تليفونٍ على أي صفحة/)).toBeDefined();
  });
});

describe("ListingCard", () => {
  it("يعرض السعرَ والمركزَ والخصائص", () => {
    render(<ListingCard listing={listing} />);
    const text = document.body.textContent ?? "";
    expect(text).toContain("1,450,000");
    // **والجدولُ المصغَّرُ صار شرائطَ** (قرارُ مالك المنتج، ٢٩ ديسمبر). وكان
    // معلَّلاً بأن عنواناً ثابتاً فوق كلِّ قيمةٍ يجعل الشبكةَ تُقرأ رأسياً.
    // **والشريطةُ تحمل وحدتَها معها** («3 غرف» · «120 م²»)، فالقيمةُ لا تُقرأ
    // بلا اسمها ولو تنقّل موضعُها — وهو أكثرُ ما كان الجدولُ يحفظه.
    expect(text).toContain("120 م²");
    expect(text).toContain("الزقازيق");
    expect(text).toContain("للبيع");
  });

  it("يميّز الإيجارَ بالدورية في السعر", () => {
    render(<ListingCard listing={{ ...listing, purpose: "rent", price: 45000 }} />);
    const text = document.body.textContent ?? "";
    expect(text).toContain("للإيجار");
    expect(text).toContain("جنيه / شهر");
  });

  it("يكتب «غير متوفر» للخاصية الغائبة ولا يُخفيها", () => {
    render(<ListingCard listing={{ ...listing, rooms: null, areaSize: null }} />);
    expect((document.body.textContent ?? "").match(/غير متوفر/g)?.length).toBe(2);
  });

  it("لا يعرض رقمَ تليفون ولا نسبةَ توافق", () => {
    render(<ListingCard listing={listing} />);
    const text = document.body.textContent ?? "";
    expect(text).not.toMatch(/01\d{9}/);
    expect(text).not.toMatch(/%/);
    expect(text).not.toContain("توافق");
  });

  it("يقود عنوانُه إلى صفحة الإعلان", () => {
    render(<ListingCard listing={listing} />);
    expect(
      screen.getByRole("link", { name: listing.title }).getAttribute("href"),
    ).toBe("/listings/4821");
  });
});

describe("ListingGrid", () => {
  it("يقود الفراغُ إلى حفظ بحثٍ لا إلى طريقٍ مسدود", () => {
    render(<ListingGrid listings={[]} />);
    expect(
      screen.getByRole("link", { name: "احفظ هذا البحث" }).getAttribute("href"),
    ).toBe("/saved");
  });

  it("يعرض بطاقةً لكل إعلان", () => {
    render(
      <ListingGrid
        listings={[listing, { ...listing, id: "4822", title: "شقة أخرى" }]}
      />,
    );
    expect(screen.getAllByRole("article").length).toBe(2);
    expect(screen.queryByText("احفظ هذا البحث")).toBeNull();
  });
});

describe("ResultsToolbar", () => {
  it("يُعلن سببَ الترتيب على الشاشة", () => {
    render(<ResultsToolbar count={24} orderLabel="الأحدث نشراً" />);
    expect(screen.getByText("الأحدث نشراً")).toBeDefined();
    expect(document.body.textContent).toContain("24 إعلاناً");
  });

  it("لا يختلق عدداً حين لا عددَ معروفاً", () => {
    render(<ResultsToolbar count={null} orderLabel="الأحدث نشراً" />);
    const text = document.body.textContent ?? "";
    expect(text).toContain("الأحدث نشراً");
    expect(text).toContain("—");
    expect(text).not.toMatch(/\d/);
  });
});

describe("HeroStage", () => {
  // **وكان هنا اختبارُ مفتاح الصوت.** نُزع الفيديو بقرار مالك المنتج
  // (٢٤ ديسمبر ٢٠٢٦)، فصار ما يُحرَس أن المسرحَ بقي مشهداً صامتاً: بانرٌ
  // بـ`alt` فارغ، وحجابٌ للقراءة، وطبقةٌ حيّةٌ تحمل ما يُعطى — ولا وسمَ
  // وسائطَ يعود من حيث لا يُنتبَه.
  it("مشهدٌ بلا وسائط، وطبقتُه الحيّةُ تعرض ما يُعطى", () => {
    const { container } = render(<HeroStage><p>نصٌّ حيّ</p></HeroStage>);

    expect(container.querySelector("video")).toBeNull();
    expect(container.querySelector("audio")).toBeNull();

    const banner = container.querySelector("img.hero__banner")!;
    expect(banner.getAttribute("alt")).toBe("");
    expect(container.querySelector(".hero__scrim")).not.toBeNull();
    expect(document.body.textContent).toContain("نصٌّ حيّ");
  });
});

describe("ResultsToolbar", () => {
  it("يعرض العددَ الكلّي لا طولَ الصفحة", () => {
    // كان يأخذ `items.length`، فصفحةٌ من خمسين تقول «20 إعلاناً» — ويُقرأ
    // أن هذا كلُّ السوق. والمكوِّنُ يعرض ما يُعطى، فالاختبارُ يحرس أن
    // المُعطى رقمٌ كبير لا طولُ صفحة.
    render(<ResultsToolbar count={50} orderLabel="الأحدث نشراً" />);
    expect(screen.getByText(/50 إعلاناً/)).toBeDefined();
  });

  it("ويعرض شَرطةً حين لا عددَ معلوماً، لا صفراً", () => {
    // الصفرُ يقول «لا إعلانات»، والشَّرطةُ تقول «لا أعرف». والفرقُ ليس شكلياً:
    // الأولى خبرٌ عن السوق، والثانية خبرٌ عن المنصة.
    const { container } = render(
      <ResultsToolbar count={null} orderLabel="الأحدث نشراً" />,
    );
    expect(container.textContent).toContain("—");
    expect(container.textContent).not.toContain("لا إعلانات");
  });
});


describe("AreaPicker", () => {
  const GOVS = [
    { id: "EG007", level: 1, parent_id: null, name_ar: "الشرقية", name_en: "Sharqia", slug: "sharqia" },
    { id: "EG001", level: 1, parent_id: null, name_ar: "القاهرة", name_en: "Cairo", slug: "cairo" },
  ];
  const MARKAZ = [
    { id: "EG007014", level: 2, parent_id: "EG007", name_ar: "أبوكبير", name_en: "Abu Kbeer", slug: "abu-kbeer" },
  ];

  it("المركزُ مُعطَّلٌ حتى تُختار المحافظة — ولا يُخفى", () => {
    // **مُعطَّلٌ لا مخفيّ**: الحقلُ المخفيُّ يُفاجئ من يبحث عنه، والمُعطَّلُ
    // يقول لماذا لا يعمل.
    render(<AreaPicker idPrefix="t" governorates={GOVS} markazes={[]} />);
    const markaz = screen.getByLabelText("المركز") as HTMLSelectElement;
    expect(markaz.disabled).toBe(true);
    expect(markaz.textContent).toContain("اختر المحافظة أولاً");
  });

  it("ويفتح بأبناء المحافظة المختارة", () => {
    render(
      <AreaPicker idPrefix="t" governorates={GOVS} markazes={MARKAZ} governorate="EG007" />,
    );
    const markaz = screen.getByLabelText("المركز") as HTMLSelectElement;
    expect(markaz.disabled).toBe(false);
    expect((screen.getByLabelText("المحافظة") as HTMLSelectElement).value).toBe("EG007");
    expect(markaz.textContent).toContain("أبوكبير");
  });

  it("يُرسل معرّفاً لا اسماً، لأن أسماءَ المراكز تتكرّر بين المحافظات", () => {
    const { container } = render(
      <AreaPicker idPrefix="t" governorates={GOVS} markazes={MARKAZ}
                  governorate="EG007" areaId="EG007014" />,
    );
    expect(container.querySelector<HTMLSelectElement>('[name="gov"]')!.value).toBe("EG007");
    expect(container.querySelector<HTMLSelectElement>('[name="area_id"]')!.value).toBe("EG007014");
    // ولا حقلَ `markaz` نصّيّ: بقاؤه كان يُرسل اسماً يوافق أكثرَ من موضع.
    expect(container.querySelector('[name="markaz"]')).toBeNull();
  });

  it("ويُعرض 27 محافظة لا 365 مركزاً في منسدلةٍ واحدة", () => {
    render(<AreaPicker idPrefix="t" governorates={GOVS} markazes={[]} />);
    const gov = screen.getByLabelText("المحافظة") as HTMLSelectElement;
    expect(gov.options).toHaveLength(GOVS.length + 1);
    expect(gov.options[0]!.textContent).toBe("كلُّ المحافظات");
  });
});

describe("DoorGrid", () => {
  it("أربعةُ أبوابٍ بمقاصدها", () => {
    const { container } = render(<DoorGrid />);
    const hrefs = Array.from(container.querySelectorAll("a[data-door]")).map((a) =>
      a.getAttribute("href"),
    );
    expect(hrefs).toEqual(["/listings", "/owners", "/developers"]);
  });

  it("ويُوسَم ما لم يُبنَ «قريباً» بدل أن يُكتشف بالنقر", () => {
    const { container } = render(<DoorGrid />);
    const soon = Array.from(container.querySelectorAll("a[data-door]"))
      .filter((a) => a.querySelector("[data-soon]"))
      .map((a) => a.getAttribute("href"));
    // المطوّرون (MELK-0012) لم تُبنَ بياناتُهم بعد.
    expect(soon).toEqual(["/developers"]);
  });

  it("ولا بابَ لخدماتٍ أُخرجت من المنصة", () => {
    // قرارُ مالك المنتج (21 ديسمبر 2026): المقاولاتُ والخدماتُ تخرج إلى منصةٍ
    // مستقلة. و«قريباً» على بابٍ لن يأتي هنا وعدٌ لا يُوفى، فحُذف البابُ
    // وصفحتُه معاً — وهذا الفحصُ يمنع عودتَهما سهواً.
    const { container } = render(<DoorGrid />);
    const text = container.textContent ?? "";
    for (const gone of ["مقاول", "المقاولات", "حِرَفي"]) {
      expect(text).not.toContain(gone);
    }
    expect(container.querySelector('a[href="/contracting"]')).toBeNull();
  });
});

describe("RegisterForm", () => {
  it("خطوةُ الرقم تُرسَل إلى مُعالِجنا، فتعمل بلا جافاسكربت", () => {
    const { container } = render(<PhoneStep />);
    const form = container.querySelector("form")!;
    expect(form.getAttribute("method")).toBe("post");
    expect(form.getAttribute("action")).toBe("/api/registration/start");
    expect(container.querySelectorAll('input[name="phone"]')).toHaveLength(1);
  });

  it("ولا تسأل عن نوع الحساب قبل أن يصل الرمز", () => {
    const { container } = render(<PhoneStep />);
    expect(container.querySelectorAll('[name="account_type"]')).toHaveLength(0);
  });

  it("الاسمُ أربعةُ حقولٍ لا حقلٌ واحد — `display_name` مولَّدٌ في القاعدة", () => {
    const { container } = render(<CodeStep challengeId="c-1" />);
    for (const name of ["given_name", "father_name", "grandfather_name", "family_name"]) {
      expect(container.querySelectorAll(`input[name="${name}"]`)).toHaveLength(1);
    }
    expect(container.querySelectorAll('input[name="full_name"]')).toHaveLength(0);
  });

  it("ونوعُ الحساب قيمتان لا ثلاث — والباحثُ ليس نوعاً ثالثاً", () => {
    const { container } = render(<CodeStep challengeId="c-1" />);
    const values = Array.from(
      container.querySelectorAll<HTMLInputElement>('input[name="account_type"]'),
    ).map((input) => input.value);
    expect(values).toEqual(["owner", "developer"]);
    expect(ACCOUNT_TYPES).toHaveLength(2);
  });

  it("يحمل التحدّي معه، فلا حالةَ في المتصفح", () => {
    const { container } = render(<CodeStep challengeId="c-42" />);
    const hidden = container.querySelector<HTMLInputElement>(
      'input[name="challenge_id"]',
    )!;
    expect(hidden.value).toBe("c-42");
  });

  it("وإعادةُ الإرسال تنادي الخطوةَ الأولى — وهي تُبطِل التحدّيَ السابق", () => {
    const { container } = render(<CodeStep challengeId="c-1" />);
    const actions = Array.from(container.querySelectorAll("form")).map((f) =>
      f.getAttribute("action"),
    );
    expect(actions).toContain("/api/registration/verify");
    expect(actions).toContain("/api/registration/start");
  });

  it("يعرض سببَ الرفض لمن يُعيد المحاولة", () => {
    const { getByRole } = render(<PhoneStep error="rate_device" />);
    expect(getByRole("alert").textContent).toBe(FAILURE_TEXT.rate_device);
  });

  it("وحدُّ الرقم غيرُ حدِّ الجهاز — فلا تُجمعان في رسالةٍ واحدة", () => {
    expect(FAILURE_TEXT.rate_phone).not.toBe(FAILURE_TEXT.rate_device);
  });

  it("وتعطُّلُ المزوّد يقول إنه ليس خطأَ المستخدم", () => {
    expect(FAILURE_TEXT.provider_down).toContain("وليس في رقمك خطأ");
  });

  it("ورسالةُ الرمز واحدةٌ لا تكشف أيَّ الثلاثة وقع", () => {
    const text = FAILURE_TEXT.invalid_code!;
    for (const leak of ["منته", "مستهلك", "مُستهلَك", "استُعمل"]) {
      expect(text).not.toContain(leak);
    }
  });

  it("ورمزٌ مجهولٌ لا يُسقط الشاشةَ بل يُعرض عامّاً", () => {
    const { getByRole } = render(<PhoneStep error="شيءٌ لا نعرفه" />);
    expect(getByRole("alert").textContent).toBe(FAILURE_TEXT.unavailable);
  });
});

describe("ListingCard — الصورةُ والشرائطُ والسعر", () => {
  it("يبني عنوانَ الصورة من معرّف الغلاف، ولا يكتب عنوانَ البوّابة", () => {
    const { container } = render(<ListingCard listing={listing} />);
    const img = container.querySelector("img.lcard__photo")!;
    expect(img.getAttribute("src")).toBe(
      `/api/listings/${listing.id}/photo/${listing.coverPhoto}`,
    );
    // عنوانُ البوّابة لا يصل المتصفحَ (بلا بادئة NEXT_PUBLIC_ عمداً).
    expect(container.innerHTML).not.toContain("127.0.0.1:8000");
  });

  it("وبلا غلافٍ يرسم إطاراً معلَناً لا صورةً مكسورة", () => {
    const { container } = render(
      <ListingCard listing={{ ...listing, coverPhoto: null }} />,
    );
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector(".lcard__nophoto")!.textContent).toBe("بلا صورة");
  });

  it("ثلاثُ شرائطَ بلا بيانات المطوّر، وأربعٌ حين يصل التسليم", () => {
    const { container } = render(<ListingCard listing={listing} />);
    expect(container.querySelectorAll(".lcard__chip")).toHaveLength(3);
    const withDelivery = render(
      <ListingCard listing={{ ...listing, deliveryLabel: "التسليم في 2030" }} />,
    );
    expect(withDelivery.container.querySelectorAll(".lcard__chip")).toHaveLength(4);
  });

  it("وما لا بياناتِ له لا يُرسَم إطاراً فارغاً — الكمبوندُ وشعارُ المطوّر", () => {
    const { container } = render(<ListingCard listing={listing} />);
    expect(container.querySelector(".lcard__compound")).toBeNull();
    expect(container.querySelector(".lcard__dev")).toBeNull();
    expect(container.querySelector(".lcard__plan")).toBeNull();
  });

  it("ويظهر الكمبوندُ والقسطُ حين يصلان، والسعرُ يصير «الابتدائي»", () => {
    const { container } = render(
      <ListingCard
        listing={{
          ...listing,
          compound: "ذا ليكس سوديك ايست",
          plan: { perPeriod: 119943, period: "ربع سنوي", years: 10 },
        }}
      />,
    );
    expect(container.querySelector(".lcard__compound")!.textContent)
      .toBe("ذا ليكس سوديك ايست");
    expect(container.querySelector(".lcard__price-label")!.textContent)
      .toBe("السعر الابتدائي");
    expect(container.querySelector(".lcard__plan")!.textContent)
      .toContain("119,943");
  });

  it("وزرُّ واتساب لا يحمل الرقمَ قطّ — ولا `wa.me` في المُسلَّم", () => {
    const { container } = render(<ListingCard listing={listing} />);
    expect(container.querySelector(".lcard__wa")).not.toBeNull();
    expect(container.innerHTML).not.toContain("wa.me");
    expect(container.innerHTML).not.toMatch(/\+?20\d{8,}/);
  });

  it("وبلا إذنٍ من المالك لا زرَّ واتساب، ولا وعدَ بمراسلةٍ غيرِ مبنيّة", () => {
    const { container } = render(
      <ListingCard listing={{ ...listing, whatsapp: false }} />,
    );
    expect(container.querySelector(".lcard__wa")).toBeNull();
    expect(container.querySelector(".lcard__cta")!.textContent).toBe("التفاصيل");
  });

  it("والخاصيةُ الغائبةُ تُكتب ولا تُحذف — الاكتمالُ يُعرض (MELK-0016)", () => {
    const { container } = render(
      <ListingCard listing={{ ...listing, bathrooms: null, rooms: null }} />,
    );
    expect(container.querySelectorAll(".lcard__chip")).toHaveLength(3);
  });

  it("والسعرُ في كتلةٍ موسومة، والإيجارُ يقول «الإيجار» لا «السعر»", () => {
    const { container } = render(
      <ListingCard listing={{ ...listing, purpose: "rent", price: 7500 }} />,
    );
    expect(container.querySelector(".lcard__price-label")!.textContent).toBe("الإيجار");
    expect(container.querySelector(".lcard__price-unit")!.textContent).toBe("جنيه / شهر");
  });

  it("وثلاثُ أدواتٍ فوق الصورة: حفظٌ ومشابهٌ ومشاركة", () => {
    const { container } = render(<ListingCard listing={listing} />);
    const labels = Array.from(container.querySelectorAll(".lcard__tool"))
      .map((b) => b.getAttribute("aria-label"));
    expect(labels).toEqual([
      "حفظ في هذا المتصفح",
      "عقارات مشابهة في نفس المركز",
      "مشاركة الإعلان",
    ]);
  });
});

describe("AreaRail — شبكةُ المناطق", () => {
  const areas = [
    { id: "EG007", name_ar: "الشرقية", listing_count: 12 },
    { id: "EG001", name_ar: "القاهرة", listing_count: 40 },
    { id: "EG099", name_ar: "مطروح", listing_count: 0 },
  ] as never;

  it("تُسقط العقدةَ بلا إعلان — بابٌ إلى صفحةٍ خاوية أسوأُ من بابٍ غيرِ معروض", () => {
    const { container } = render(<AreaRail areas={areas} />);
    const names = Array.from(container.querySelectorAll(".arearail__name"))
      .map((n) => n.textContent);
    expect(names).not.toContain("مطروح");
  });

  it("وتُرتِّب بالأكثر عرضاً، وتربط بالمعرّف لا بالاسم (MELK-0038)", () => {
    const { container } = render(<AreaRail areas={areas} />);
    const names = Array.from(container.querySelectorAll(".arearail__name"))
      .map((n) => n.textContent);
    expect(names).toEqual(["القاهرة", "الشرقية"]);
    expect(container.querySelector("a")!.getAttribute("href"))
      .toBe("/listings?area_id=EG001");
  });

  it("وبلا منطقةٍ واحدةٍ عليها إعلان لا تُرسَم أصلاً", () => {
    const { container } = render(
      <AreaRail areas={[{ id: "EG099", name_ar: "مطروح", listing_count: 0 }] as never} />,
    );
    expect(container.querySelector(".arearail")).toBeNull();
  });
});

describe("ListingGrid — فراغُ قسم المطوّرين ليس فراغَ بحث", () => {
  it("لا يَعِد بتنبيهٍ على مخزونٍ لم يبدأ", () => {
    const { container } = render(<ListingGrid listings={[]} section="developments" />);
    expect(container.textContent).toContain("قسمُ الكمبوندات لم يُفتح بعد");
    expect(container.textContent).not.toContain("احفظ هذا البحث");
  });

  it("وفراغُ الوحدات يقود إلى حفظ البحث كما كان (MELK-0011)", () => {
    const { container } = render(<ListingGrid listings={[]} />);
    expect(container.textContent).toContain("احفظ هذا البحث");
  });
});

describe("SearchTabs — فصلُ قسم المطوّرين (MELK-0012)", () => {
  it("تبويبان لا أكثر، والوحداتُ هي الافتراض", () => {
    const { container } = render(<SearchTabs section="" />);
    const tabs = Array.from(container.querySelectorAll(".stabs__tab"));
    expect(tabs.map((t) => t.querySelector(".stabs__label")!.textContent))
      .toEqual(["وحدات", "كمبوندات"]);
    expect(tabs[0]!.getAttribute("aria-current")).toBe("page");
  });

  it("ويُحمَل ما اختاره الباحثُ بين التبويبين — وإلا استحالت المقارنة", () => {
    const { container } = render(
      <SearchTabs section="" params={{ min_price: "900000", type: "apartment" }} />,
    );
    const toCompounds = container.querySelectorAll(".stabs__tab")[1]!;
    const href = toCompounds.getAttribute("href")!;
    expect(href).toContain("min_price=900000");
    expect(href).toContain("type=apartment");
    expect(href).toContain("section=developments");
  });

  it("والصفحةُ تسقط عند التبديل — نتائجُ الصفحة الثالثة لا تعني شيئاً في قسمٍ آخر", () => {
    const { container } = render(<SearchTabs section="" params={{ page: "3" }} />);
    expect(container.querySelectorAll(".stabs__tab")[1]!.getAttribute("href"))
      .not.toContain("page=");
  });

  it("والعودةُ إلى الوحدات تمحو القسمَ من الرابط لا تكتبه فارغاً", () => {
    const { container } = render(<SearchTabs section="developments" />);
    expect(container.querySelector(".stabs__tab")!.getAttribute("href"))
      .toBe("/listings");
  });

  it("وما ليس `developments` فهو الملّاك — ولا قسمَ ثالثاً يُخترع من الرابط", () => {
    expect(readSection("developments")).toBe("developments");
    expect(readSection("owners")).toBe("");
    expect(readSection(undefined)).toBe("");
  });
});
