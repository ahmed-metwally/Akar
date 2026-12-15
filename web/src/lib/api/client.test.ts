import { describe, expect, it } from "vitest";
import {
  GatewayClientMisuse,
  createGatewayClient,
  gatewayBaseUrl,
} from "./client";

describe("gatewayBaseUrl", () => {
  it("يرفض غيابَ العنوان بخطأٍ صريح", () => {
    expect(() => gatewayBaseUrl({})).toThrow(GatewayClientMisuse);
  });

  it("يقرأ العنوان من بيئة الخادم", () => {
    expect(
      gatewayBaseUrl({ GATEWAY_BASE_URL: "http://gateway:8000" }),
    ).toBe("http://gateway:8000");
  });

  it("لا يقرأ بادئةَ NEXT_PUBLIC، فلا يتسرّب العنوان لحزمة المتصفح", () => {
    expect(() =>
      gatewayBaseUrl({
        NEXT_PUBLIC_GATEWAY_BASE_URL: "http://gateway:8000",
      }),
    ).toThrow(GatewayClientMisuse);
  });
});

describe("createGatewayClient", () => {
  // بيئةُ هذا الطقم jsdom، ففيها `window` — وهي نفسُها حالةُ الاستيراد في مكوّنٍ
  // يعمل في المتصفح، وهو ما يمنعه الحارس.
  it("يرفض الإنشاء حيث يوجد window", () => {
    expect(() => createGatewayClient()).toThrow(GatewayClientMisuse);
  });
});
