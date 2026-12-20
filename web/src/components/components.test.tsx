import { existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { HeroVideo } from "./HeroVideo";
import { ListingCard, type ListingCardView } from "./ListingCard";
import { ListingGrid } from "./ListingGrid";
import { ResultsToolbar } from "./ResultsToolbar";
import { Sidebar } from "./Sidebar";
import { Doors } from "./Doors";
import { TopBar } from "./TopBar";

afterEach(cleanup);

const APP_DIR = resolve(dirname(fileURLToPath(import.meta.url)), "..", "app");

const listing: ListingCardView = {
  id: "4821",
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

  /**
   * **والمقارنةُ بالقرص لا بنسخةٍ في الاختبار.** كان الاختبار يقارن الروابطَ
   * بقائمةٍ مكتوبةٍ فيه، فيمرّ أخضر على رابطٍ مكسور ما دامت القائمتان تتفقان —
   * اسمُه يَعِد بما لا يفحصه. فصار كلُّ رابطٍ يُطابَق بملفِّ صفحةٍ قائم.
   */
  it("لا يربط إلى صفحةٍ غير قائمة", () => {
    render(<TopBar current="/" />);
    const nav = screen.getByRole("navigation", { name: "التنقّل الرئيسي" });
    const hrefs = Array.from(nav.querySelectorAll("a")).map(
      (a) => a.getAttribute("href") ?? "",
    );

    expect(hrefs.length).toBeGreaterThan(0);
    for (const href of hrefs) {
      expect(href, "رابطٌ داخليٌّ نسبيّ").toMatch(/^\//);
      const segment = href === "/" ? "" : href.replace(/^\/|\/$/g, "");
      const page = resolve(APP_DIR, segment, "page.tsx");
      expect(existsSync(page), `لا صفحةَ على القرص للرابط ${href}: ${page}`).toBe(true);
    }
  });
});

describe("Sidebar", () => {
  const MARKAZ = ["الزقازيق", "أبوكبير", "منيا القمح", "ههيا"] as const;

  it("يجعل المرشِّحات نموذجاً يُرسَل إلى صفحة النتائج", () => {
    const { container } = render(
      <Sidebar current="/listings" purpose="sale" markazOptions={MARKAZ} />,
    );
    const form = container.querySelector("form.sidebar__filters")!;
    // لولا هذا لكانت القائمةُ زينةً لا تنقل اختيارَ الباحث إلى أي مكان.
    expect(form.getAttribute("action")).toBe("/listings");
    expect(form.getAttribute("method")).toBe("get");
    expect(screen.getByRole("button", { name: "تطبيق" })).toBeDefined();
  });

  it("يُعلِّم الغرضَ القائم على أنه المختار", () => {
    render(<Sidebar current="/listings" purpose="rent" markazOptions={MARKAZ} />);
    expect((screen.getByRole("radio", { name: "للإيجار" }) as HTMLInputElement).checked).toBe(true);
    expect((screen.getByRole("radio", { name: "للبيع" }) as HTMLInputElement).checked).toBe(false);
  });

  it("يعرض كلَّ المراكز، ويصفّيها بالكتابة بلا تشديدٍ على الهمزة", async () => {
    render(<Sidebar current="/listings" purpose="sale" markazOptions={MARKAZ} />);
    expect(screen.getAllByRole("radio", { name: /الزقازيق|أبوكبير|منيا القمح|ههيا/ })).toHaveLength(4);

    const search = screen.getByLabelText("تصفيةُ قائمة المراكز");
    await act(async () => {
      fireEvent.change(search, { target: { value: "ابوكبير" } });  // بألفٍ لا بهمزة
    });

    expect(screen.getByRole("radio", { name: "أبوكبير" })).toBeDefined();
    expect(screen.queryByRole("radio", { name: "الزقازيق" })).toBeNull();
  });

  it("يقول حين لا مركزَ يوافق الكتابة، بنصٍّ للمستخدم لا باسم خدمة", async () => {
    render(<Sidebar current="/listings" purpose="sale" markazOptions={MARKAZ} />);
    await act(async () => {
      fireEvent.change(screen.getByLabelText("تصفيةُ قائمة المراكز"), {
        target: { value: "قنا" },
      });
    });
    expect(screen.getByText("لا مركزَ بهذا الاسم")).toBeDefined();
  });

  it("يعلن أن الرسائل ليست متاحةً بعد، ويُبقي حسابي طريقاً مفتوحاً", () => {
    const { container } = render(
      <Sidebar current="/listings" purpose="sale" markazOptions={MARKAZ} />,
    );
    const pending = container.querySelector(".sidebar__item--pending")!;
    expect(pending.getAttribute("aria-disabled")).toBe("true");
    expect(pending.textContent).toContain("رسائلي");
    expect(screen.getByRole("link", { name: /حسابي/ }).getAttribute("href")).toBe("/account");
  });

  it("يَعُدّ ما اختاره الباحث على زرِّ التطبيق", async () => {
    render(<Sidebar current="/listings" purpose="sale" markazOptions={MARKAZ} />);
    await act(async () => {
      fireEvent.click(screen.getByRole("radio", { name: "ههيا" }));
    });
    expect(screen.getByRole("button", { name: "تطبيق (1)" })).toBeDefined();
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
  // jsdom لا ينفّذ play، فنمنعه من رمي خطأٍ غير ذي صلة بما نختبره.
  //
  // **ويُعاد الأصلُ بعد كل حالة**: بديلٌ يبقى على النموذج الأولي يسري على كلِّ ما
  // يجري بعده في نفس العامل، فيصير الحكمُ تابعاً لترتيب التشغيل — يمرّ اليوم
  // لأن هذه آخرُ مجموعة، ويسقط حين تُضاف واحدةٌ بعدها.
  const realPlay = HTMLMediaElement.prototype.play;
  afterEach(() => {
    HTMLMediaElement.prototype.play = realPlay;
  });

  it("يبدأ صامتاً ثم يُشغّل الصوتَ بنقرةٍ واحدة", async () => {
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

describe("الأبوابُ الأربعة", () => {
  it("تعرض أربعةَ أبوابٍ، ولكلٍّ صفحةٌ على القرص", () => {
    const { container } = render(<Doors />);
    const links = Array.from(container.querySelectorAll("a"));
    expect(links).toHaveLength(4);
    for (const a of links) {
      const href = a.getAttribute("href") ?? "";
      expect(href, "رابطٌ داخليٌّ نسبيّ").toMatch(/^\//);
      const segment = href === "/" ? "" : href.replace(/^\/|\/$/g, "");
      expect(
        existsSync(resolve(APP_DIR, segment, "page.tsx")),
        `لا صفحةَ على القرص للباب ${href}`,
      ).toBe(true);
    }
  });

  it("وتحمل العناوينَ الأربعة التي طلبها مالكُ المنتج", () => {
    const { container } = render(<Doors />);
    const text = container.textContent ?? "";
    for (const label of [
      "مالك عقار",
      "مطوّر عقارات",
      "باحث عن عقار",
      "خدمات المقاولات",
    ]) {
      expect(text).toContain(label);
    }
  });

  // **والبابُ الرابع ليس كالثلاثة** (MELK-0035 §3): القسمُ بلا بوّابةٍ أصلاً، ومصداقيةُ
  // المنصة مبنيةٌ على أن النشرَ لا يمرّ إلا ببوّابةِ دليل. فالتمييزُ على البابِ نفسِه —
  // وغيابُه يجعل الأربعةَ تبدو سواءً في ضمان المنصة، وهي ليست.
  it("وبابُ المقاولات يقول إن ملفّاته مُقَرَّةٌ من أصحابها", () => {
    const { container } = render(<Doors />);
    const pros = Array.from(container.querySelectorAll("a")).find(
      (a) => a.getAttribute("href") === "/pros",
    );
    expect(pros, "بابُ المقاولات موجود").toBeTruthy();
    expect(pros?.textContent ?? "").toMatch(/مُقَرَّةٌ من أصحابها/);
  });

  // ولا شارةَ ولا كلمةَ «موثَّق» على أيِّ بابٍ: MELK-0035 يمنعها نصّاً على المهنيين،
  // وإطلاقُها على بابٍ آخر يجعل غيابَها عن المهنيين قراءةً بالمقارنة لا تصريحاً.
  it("ولا شارةَ توثيقٍ على أيِّ باب", () => {
    const { container } = render(<Doors />);
    expect(container.textContent ?? "").not.toMatch(/موثَّق|موثق|معتمد/);
  });
});
