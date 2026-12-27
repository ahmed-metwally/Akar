"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { useEffect, useRef } from "react";

import { track } from "@/lib/analytics";

/**
 * يُرسل `page_view` عند كل صفحة (MELK-0051).
 *
 * **ولا يَعرض شيئاً**: لا عنصرَ في الشجرة، فلا أثرَ على العرض من الخادم ولا على
 * ما يراه الزائر — و`check:ssr` يبقى كما هو.
 *
 * **والمرجعُ على المسار يمنع التكرار**: React في وضع التطوير الصارم يُشغّل
 * الأثرَ مرتين، فيُحسب فتحُ صفحةٍ واحدةٍ فتحتين — ورقمٌ مُضاعَفٌ في تقرير حملةٍ
 * أسوأ من لا رقم.
 */
export default function VisitTracker() {
  const pathname = usePathname();
  const search = useSearchParams().toString();
  const last = useRef<string | null>(null);

  useEffect(() => {
    const here = search ? `${pathname}?${search}` : pathname;
    if (last.current === here) return;
    last.current = here;
    void track({ kind: "page_view", entry_path: here });
  }, [pathname, search]);

  return null;
}
