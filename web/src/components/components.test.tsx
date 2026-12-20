import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { HeroVideo } from "./HeroVideo";
import { ListingCard, type ListingCardView } from "./ListingCard";
import { ListingGrid } from "./ListingGrid";
import { ResultsToolbar } from "./ResultsToolbar";
import { FilterBar } from "./FilterBar";
import { Sidebar } from "./Sidebar";
import { SiteFooter } from "./SiteFooter";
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
  areaSize: 120, areaUnit: "م²",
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
    expect(hrefs).toEqual(["/", "/listings", "/about", "/services", "/blog", "/contact"]);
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
    const pending = container.querySelector(".sidebar__item--pending")!;
    expect(pending.getAttribute("aria-disabled")).toBe("true");
    expect(pending.textContent).toContain("رسائلي");
    expect(screen.getByRole("link", { name: /حسابي/ }).getAttribute("href")).toBe("/account");
  });
});

describe("FilterBar", () => {
  const MARKAZ = ["الزقازيق", "أبوكبير", "منيا القمح", "ههيا"] as const;
  const base = { purpose: "sale" } as const;

  function bar(extra: Record<string, string> = {}) {
    return render(<FilterBar state={{ ...base, ...extra }} markazOptions={MARKAZ} />);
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
                        "min_area", "max_area", "finishing", "markaz", "type", "sort"]) {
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

  it("صندوقٌ حرٌّ واحد يقبل رقمَ الإعلان أو اسمَ المركز", () => {
    bar({ q: "100042" });
    const box = screen.getByLabelText("ابحث برقم الإعلان أو باسم المركز") as HTMLInputElement;
    expect(box.getAttribute("name")).toBe("q");
    expect(box.value).toBe("100042");
  });

  it("يُعلِّم الغرضَ القائم على أنه المختار", () => {
    render(<FilterBar state={{ purpose: "rent" }} markazOptions={MARKAZ} />);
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
      markaz: "ههيا", type: "apartment", sort: "price_asc",
      minPrice: "500000", maxArea: "250", finishing: "finished",
    });
    const value = (name: string) =>
      container.querySelector<HTMLInputElement>(`[name="${name}"]`)!.value;
    expect(value("min_price")).toBe("500000");
    expect(value("max_area")).toBe("250");
    const checked = (name: string) =>
      container.querySelector<HTMLInputElement>(`[name="${name}"]:checked`)!.value;
    expect(checked("markaz")).toBe("ههيا");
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
    const quiet = container.querySelector('[data-chip="area"]')!;
    expect(quiet.className).not.toContain("chip--on");
    expect(quiet.querySelector("summary")!.textContent).toContain("المساحة");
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
  it("يبني روابطَه من مراكزَ حقيقية تقصد صفحةَ النتائج", () => {
    render(<SiteFooter />);
    const link = screen.getAllByRole("link", { name: /عقاراتٌ للبيع في الزقازيق/ })[0]!;
    expect(link.getAttribute("href")).toBe(`/listings?purpose=sale&markaz=${encodeURIComponent("الزقازيق")}`);
  });

  it("لا يَعِد بما لا نملك: لا متاجرَ تطبيقاتٍ ولا تواصلاً اجتماعياً ولا كمبوندات", () => {
    const { container } = render(<SiteFooter />);
    const text = container.textContent ?? "";
    // شارةُ متجرٍ لا تَنقر، وأيقونةُ حسابٍ لا وجودَ له، وعمودُ كمبوندات في
    // سوقٍ ثانويّ — كلُّها زينةٌ تكذب. وتعود حين تصير حقيقية.
    for (const empty of ["App Store", "Google Play", "فيسبوك", "إنستغرام", "كمبوند", "مطوّر", "الأكثر بحثاً"]) {
      expect(text).not.toContain(empty);
    }
  });

  it("يُكرّر قاعدةَ التواصل داخل المنصة في كل صفحة", () => {
    render(<SiteFooter />);
    expect(screen.getByText(/لا يُعرض رقمُ تليفونٍ على أي صفحة/)).toBeDefined();
  });
});

describe("ListingCard", () => {
  it("يعرض السعرَ والمركزَ والخصائص", () => {
    render(<ListingCard listing={listing} />);
    const text = document.body.textContent ?? "";
    expect(text).toContain("1,450,000");
    expect(text).toContain("الزقازيق");
    expect(text).toContain("3 غرف");
    expect(text).toContain("120 م²");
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

describe("HeroVideo", () => {
  it("يبدأ صامتاً ثم يُشغّل الصوتَ بنقرةٍ واحدة", async () => {
    // jsdom لا ينفّذ play، فنمنعه من رمي خطأٍ غير ذي صلة بما نختبره.
    HTMLMediaElement.prototype.play = vi.fn().mockResolvedValue(undefined);
    const { container } = render(<HeroVideo />);
    const video = container.querySelector("video")!;
    const button = screen.getByRole("button");

    expect(video.muted).toBe(true);
    expect(button.getAttribute("aria-pressed")).toBe("false");

    await act(async () => {
      fireEvent.click(button);
    });

    expect(video.muted).toBe(false);
    expect(button.getAttribute("aria-pressed")).toBe("true");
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
