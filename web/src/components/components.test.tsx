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
  areaSqm: 120,
  verifiedOwner: true,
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
  it("يعطي كلاً من البيع والإيجار رابطاً خاصاً به", () => {
    render(<Sidebar current="/listings" purpose="sale" markazOptions={[]} />);
    expect(
      screen.getByRole("link", { name: "للبيع" }).getAttribute("href"),
    ).toBe("/listings?purpose=sale");
    expect(
      screen.getByRole("link", { name: "للإيجار" }).getAttribute("href"),
    ).toBe("/listings?purpose=rent");
  });

  it("يسِم الغرضَ القائم ويترك الآخر طريقاً مفتوحاً", () => {
    render(<Sidebar current="/listings" purpose="rent" markazOptions={[]} />);
    expect(
      screen.getByRole("link", { name: "للإيجار" }).getAttribute("aria-current"),
    ).toBe("true");
    expect(
      screen.getByRole("link", { name: "للبيع" }).getAttribute("aria-current"),
    ).toBeNull();
  });

  it("يعرض مرشِّحَي الغرض والمركز، ولا يعرض نوعاً ولا سعراً", () => {
    render(<Sidebar current="/listings" purpose="sale" markazOptions={[]} />);
    // تأكيدٌ موجب أولاً: لو اختفت المرشِّحات سقط الاختبار بدل أن يمرّ على الغياب.
    expect(screen.getByRole("link", { name: "للبيع" })).toBeDefined();
    expect(screen.getByRole("combobox", { name: "اختر المركز" })).toBeDefined();

    const text = document.body.textContent ?? "";
    expect(text).not.toContain("نوع العقار");
    expect(text).not.toContain("نطاق السعر");
  });

  it("يعطّل اختيارَ المركز حين لا مصدرَ لقائمته، بنصٍّ للمستخدم لا باسم خدمة", () => {
    render(<Sidebar current="/listings" purpose="sale" markazOptions={[]} />);
    const select = screen.getByRole("combobox", { name: "اختر المركز" });
    expect((select as HTMLSelectElement).disabled).toBe(true);
    expect(select.textContent).toContain("كل المراكز");
    expect(document.body.textContent).not.toMatch(/catalog|discovery/i);
  });

  it("يفتح المرشِّح حين تأتي قائمةُ المراكز", () => {
    render(
      <Sidebar
        current="/listings"
        purpose="sale"
        markazOptions={["الزقازيق", "أبوكبير"]}
      />,
    );
    const select = screen.getByRole("combobox", { name: "اختر المركز" });
    expect((select as HTMLSelectElement).disabled).toBe(false);
    expect(within(select).getByText("أبوكبير")).toBeDefined();
  });

  it("لا يربط إلى صفحةٍ غير قائمة", () => {
    render(<Sidebar current="/listings" purpose="sale" markazOptions={[]} />);
    expect(screen.getByText("رسائلي").getAttribute("aria-disabled")).toBe("true");
    expect(screen.getByRole("link", { name: "حسابي" }).getAttribute("href")).toBe("/account");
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
    render(<ListingCard listing={{ ...listing, rooms: null, areaSqm: null }} />);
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
