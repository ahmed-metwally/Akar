import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { ResultsToolbar } from "./ResultsToolbar";
import { SearchFacets } from "./SearchFacets";
import { TabBar } from "./TabBar";

afterEach(cleanup);

describe("SearchFacets", () => {
  it("يعرض الغرضَ مفتاحاً ظاهراً", () => {
    render(<SearchFacets purpose="rent" markaz={null} markazOptions={[]} />);
    expect(screen.getByText("للإيجار")).toBeDefined();
  });

  it("لا يعرض مرشِّحاً لنوع العقار ولا لنطاق السعر", () => {
    render(
      <SearchFacets purpose="sale" markaz="الزقازيق" markazOptions={["الزقازيق"]} />,
    );
    const text = document.body.textContent ?? "";
    expect(text).not.toContain("النوع");
    expect(text).not.toContain("السعر");
  });

  it("يعرض المركزَ المختار قابلاً للإزالة", () => {
    render(
      <SearchFacets purpose="sale" markaz="الزقازيق" markazOptions={["الزقازيق"]} />,
    );
    expect(screen.getByText(/مركز الزقازيق/)).toBeDefined();
    expect(screen.getByText("أزل مرشِّح المركز")).toBeDefined();
  });

  it("يعطّل اختيارَ المركز حين لا مصدرَ لقائمته", () => {
    render(<SearchFacets purpose="sale" markaz={null} markazOptions={[]} />);
    const button = screen.getByRole("button", { name: /المركز/ });
    expect((button as HTMLButtonElement).disabled).toBe(true);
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
    expect(document.body.textContent).toContain("—");
    expect(document.body.textContent).not.toMatch(/\d/);
  });
});

describe("TabBar", () => {
  it("يسِم الصفحةَ الحالية لقارئ الشاشة", () => {
    render(<TabBar current="/" />);
    expect(screen.getByRole("link", { current: "page" }).textContent).toBe(
      "تصفُّح",
    );
  });
});
