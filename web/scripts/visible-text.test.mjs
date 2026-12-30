import { describe, expect, it } from "vitest";
import { visibleText } from "./visible-text.mjs";

describe("visibleText", () => {
  it("يسقط اسم الصنف ويبقي النص — وهو سبب وجوده", () => {
    const text = visibleText(
      '<span class="badge badge--verification" data-testid="verification-badge">موثق</span>',
    );
    expect(text).toBe("موثق");
    expect(text).not.toContain("verification");
  });

  it("يبقي قيم السمات التي يراها المستخدم", () => {
    const html = [
      '<img src="/i.png" alt="لقطة من catalog" />',
      '<button title="من discovery">زر</button>',
      '<a aria-label="رابط moderation">رابط</a>',
      '<input placeholder="ابحث في analytics" />',
    ].join("");
    const text = visibleText(html);
    expect(text).toContain("catalog");
    expect(text).toContain("discovery");
    expect(text).toContain("moderation");
    expect(text).toContain("analytics");
  });

  it("يبقي وصف الصفحة لأنه يفهرس", () => {
    expect(
      visibleText('<meta name="description" content="وصف فيه catalog" />'),
    ).toContain("catalog");
  });

  it("يسقط السكربت والأنماط والتعليقات", () => {
    const text = visibleText(
      '<script>self.__next_f.push(["catalog"])</script>' +
        "<style>.catalog{color:red}</style>" +
        "<!-- catalog -->" +
        "<p>نص</p>",
    );
    expect(text).toBe("نص");
  });

  it("يطوي المسافات فيلتصق النص العربي بما بعده كما هو", () => {
    expect(visibleText("<p>خدمة</p><p>catalog</p>")).toBe("خدمة catalog");
  });
});
