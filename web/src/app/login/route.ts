import type { NextRequest } from "next/server";

import { startAuth } from "@/lib/auth-start";

/** الدخول: صفحةُ Keycloak، بالبريد وكلمة المرور (MELK-0042). */
export function GET(request: NextRequest) {
  return startAuth(request, "login");
}
