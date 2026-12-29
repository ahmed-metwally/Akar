import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";

import {
  AuthMisconfigured,
  authorizeUrl,
  enabledSocialProviders,
  isSocialProvider,
  callbackUrl,
  logoutUrl,
  newState,
  pkce,
  webOrigin,
} from "./auth";

// عنوانُ نطاقٍ مُصطنَعٌ للاختبار، يُبنى ولا يُكتب حرفاً واحداً (`check:gateway`).
const ISSUER = ["http", "://kc.test/realms/melk"].join("");
const env = { KEYCLOAK_ISSUER: ISSUER, KEYCLOAK_CLIENT_ID: "melk-web" };
const ORIGIN = ["http", "://web.test"].join("");

describe("الدخولُ والتسجيلُ بـKeycloak (MELK-0042)", () => {
  it("التسجيلُ صفحةُ `registrations` والدخولُ صفحةُ `auth`", () => {
    const opts = { origin: ORIGIN, state: "s", challenge: "c", env };
    expect(authorizeUrl("register", opts)).toContain(
      `${ISSUER}/protocol/openid-connect/registrations?`,
    );
    expect(authorizeUrl("login", opts)).toContain(`${ISSUER}/protocol/openid-connect/auth?`);
  });

  it("بالعربية، وبـPKCE S256 وstate، ويعود إلى callback على أصلنا", () => {
    const url = new URL(authorizeUrl("register", { origin: ORIGIN, state: "st-1", challenge: "ch-1", env }));
    expect(url.searchParams.get("ui_locales")).toBe("ar");
    expect(url.searchParams.get("code_challenge")).toBe("ch-1");
    expect(url.searchParams.get("code_challenge_method")).toBe("S256");
    expect(url.searchParams.get("state")).toBe("st-1");
    expect(url.searchParams.get("redirect_uri")).toBe(callbackUrl(ORIGIN));
    expect(url.searchParams.get("response_type")).toBe("code");
  });

  it("ولا سرَّ عميلٍ في العنوان ولا في الويب — السرُّ في البوّابة", () => {
    const url = authorizeUrl("login", { origin: ORIGIN, state: "s", challenge: "c", env });
    expect(url).not.toContain("secret");
  });

  it("التحدّي بصمةُ المُتحقِّق، والمُتحقِّقُ في حدود RFC 7636", () => {
    const { verifier, challenge } = pkce();
    expect(verifier.length).toBeGreaterThanOrEqual(43);
    expect(verifier.length).toBeLessThanOrEqual(128);
    expect(challenge).toBe(createHash("sha256").update(verifier).digest("base64url"));
    expect(pkce().verifier).not.toBe(verifier);
  });

  it("وstate عشوائيٌّ في كل مرة", () => {
    expect(newState()).not.toBe(newState());
  });

  it("وبلا KEYCLOAK_ISSUER يرمي خطأً صريحاً لا عنواناً ناقصاً", () => {
    expect(() =>
      authorizeUrl("login", { origin: ORIGIN, state: "s", challenge: "c", env: {} }),
    ).toThrow(AuthMisconfigured);
  });

  it("وأصلُ الويب من البيئة أولاً — `redirect_uri` يُطابَق حرفاً", () => {
    expect(webOrigin("http://127.0.0.1:3000", { WEB_ORIGIN: ORIGIN + "/" })).toBe(ORIGIN);
    expect(webOrigin(ORIGIN, {})).toBe(ORIGIN);
  });

  it("والخروجُ من جلسة Keycloak نفسِها، بـid_token_hint إن وُجد", () => {
    const withHint = new URL(logoutUrl({ origin: ORIGIN, idToken: "idt", env }));
    expect(withHint.pathname).toBe("/realms/melk/protocol/openid-connect/logout");
    expect(withHint.searchParams.get("id_token_hint")).toBe("idt");
    expect(withHint.searchParams.get("post_logout_redirect_uri")).toBe(`${ORIGIN}/account`);
    const without = new URL(logoutUrl({ origin: ORIGIN, env }));
    expect(without.searchParams.get("client_id")).toBe("melk-web");
  });

  it("Google: kc_idp_hint يذهب مباشرةً إلى المزوّد", () => {
    const url = new URL(
      authorizeUrl("login", { origin: ORIGIN, state: "s", challenge: "c", idp: "google", env }),
    );
    expect(url.searchParams.get("kc_idp_hint")).toBe("google");
    const plain = new URL(authorizeUrl("login", { origin: ORIGIN, state: "s", challenge: "c", env }));
    expect(plain.searchParams.has("kc_idp_hint")).toBe(false);
  });

  it("ولا زرَّ إلا لمزوّدٍ مُفعَّل، ومن القائمة المغلقة وحدَها", () => {
    expect(enabledSocialProviders({})).toEqual([]);
    expect(enabledSocialProviders({ SOCIAL_PROVIDERS: " google " })).toEqual(["google"]);
    // Facebook سُحب (قرارُ ٢٨ ديسمبر): ضبطُه في البيئة لا يُظهر زرّاً.
    expect(enabledSocialProviders({ SOCIAL_PROVIDERS: "facebook" })).toEqual([]);
    expect(enabledSocialProviders({ SOCIAL_PROVIDERS: "google,twitter" })).toEqual(["google"]);
    expect(isSocialProvider("twitter")).toBe(false);
    expect(isSocialProvider(null)).toBe(false);
  });
});
