import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { HeroVideo } from "./HeroVideo";
import { ListingCard, type ListingCardView } from "./ListingCard";
import { ListingGrid } from "./ListingGrid";
import { ResultsToolbar } from "./ResultsToolbar";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

afterEach(cleanup);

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

  it("لا يربط إلى صفحةٍ غير قائمة", () => {
    render(<TopBar current="/" />);
    const nav = screen.getByRole("navigation", { name: "التنقّل الرئيسي" });
    const hrefs = Array.from(nav.querySelectorAll("a")).map((a) => a.getAttribute("href"));
    expect(hrefs).toEqual(["/", "/listings", "/about", "/services", "/blog", "/contact"]);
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
