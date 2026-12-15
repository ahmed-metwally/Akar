import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { ResultsToolbar } from "./ResultsToolbar";
import { SearchFacets } from "./SearchFacets";
import { TabBar } from "./TabBar";

afterEach(cleanup);

describe("SearchFacets", () => {
  it("يعطي كلاً من البيع والإيجار رابطاً خاصاً به", () => {
    render(<SearchFacets purpose="sale" markaz={null} markazOptions={[]} />);
    const sale = screen.getByRole("link", { name: "للبيع" });
    const rent = screen.getByRole("link", { name: "للإيجار" });
    expect(sale.getAttribute("href")).toBe("/?purpose=sale");
    expect(rent.getAttribute("href")).toBe("/?purpose=rent");
  });

  it("يسِم الغرضَ القائم ويترك الآخر طريقاً مفتوحاً", () => {
    render(<SearchFacets purpose="rent" markaz={null} markazOptions={[]} />);
    expect(
      screen.getByRole("link", { name: "للإيجار" }).getAttribute("aria-current"),
    ).toBe("true");
    expect(
      screen.getByRole("link", { name: "للبيع" }).getAttribute("aria-current"),
    ).toBeNull();
  });

  it("يعرض مرشِّحَي الغرض والمركز، ولا يعرض نوعاً ولا سعراً", () => {
    render(
      <SearchFacets purpose="sale" markaz="الزقازيق" markazOptions={["الزقازيق"]} />,
    );
    // تأكيدٌ موجب أولاً: لو اختفت الشرائح سقط الاختبار بدل أن يمرّ على الغياب.
    expect(screen.getByRole("link", { name: "للبيع" })).toBeDefined();
    expect(screen.getByText(/مركز الزقازيق/)).toBeDefined();

    const text = document.body.textContent ?? "";
    expect(text).not.toContain("النوع");
    expect(text).not.toContain("السعر");
  });

  it("يجعل المركزَ المختار قابلاً للإزالة برابطٍ لا بزرٍّ صامت", () => {
    render(
      <SearchFacets purpose="sale" markaz="الزقازيق" markazOptions={["الزقازيق"]} />,
    );
    const remove = screen.getByRole("link", { name: /أزل مرشِّح المركز/ });
    expect(remove.getAttribute("href")).toBe("/");
  });

  it("يعطّل اختيارَ المركز حين لا مصدرَ لقائمته، بنصٍّ للمستخدم لا باسم خدمة", () => {
    render(<SearchFacets purpose="sale" markaz={null} markazOptions={[]} />);
    const button = screen.getByRole("button", { name: "كل المراكز" });
    expect((button as HTMLButtonElement).disabled).toBe(true);
    expect(document.body.textContent).not.toMatch(/catalog|listings|discovery/i);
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

describe("TabBar", () => {
  it("يسِم الصفحةَ الحالية لقارئ الشاشة", () => {
    render(<TabBar current="/" />);
    expect(screen.getByRole("link", { current: "page" }).textContent).toBe(
      "تصفُّح",
    );
  });

  it("لا يربط إلى صفحةٍ غير قائمة", () => {
    render(<TabBar current="/" />);
    const hrefs = screen
      .getAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(hrefs).toEqual(["/", "/saved"]);
    // والبنودُ المؤجَّلة ظاهرةٌ ومعطَّلة، لا غائبة.
    expect(screen.getByText("رسائلي").getAttribute("aria-disabled")).toBe("true");
    expect(screen.getByText("حسابي").getAttribute("aria-disabled")).toBe("true");
  });
});
