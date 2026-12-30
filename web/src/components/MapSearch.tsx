"use client";

import { useMemo, useState } from "react";
import { SearchIcon } from "./icons";

export type MapPlace = { id: string; name: string; parent?: string; href: string };

/**
 * «أين تبحث؟» فوق الخريطة (تذكرة 281): محافظةٌ أو مركزٌ بالاسم، ونقرةٌ تفتحه.
 *
 * **والقائمةُ كلُّها تصل مع الصفحة** — ٢٧ محافظةً ونحو ٤٠٠ مركز، أسماءٌ ومعرّفات:
 * كيلوبايتاتٌ قليلة، والتصفيةُ في المتصفّح بلا نداءٍ عند كلِّ حرف.
 */
export function MapSearch({ places }: { places: readonly MapPlace[] }) {
  const [text, setText] = useState("");
  const query = normalize(text);
  const hits = useMemo(
    () => (query ? places.filter((p) => normalize(p.name).includes(query)).slice(0, 8) : []),
    [places, query],
  );

  return (
    <form
      className="mapsearch"
      role="search"
      onSubmit={(event) => {
        event.preventDefault();
        if (hits[0]) window.location.assign(hits[0].href);
      }}
    >
      <SearchIcon size={17} />
      <input
        className="mapsearch__input"
        type="search"
        value={text}
        onChange={(event) => setText(event.target.value)}
        placeholder="ابحث عن محافظةٍ أو مركز"
        aria-label="ابحث عن محافظةٍ أو مركز"
        autoComplete="off"
      />
      {hits.length ? (
        <ul className="mapsearch__list">
          {hits.map((p) => (
            <li key={p.id}>
              <a href={p.href}>
                <b>{p.name}</b>
                {p.parent ? <small>{p.parent}</small> : null}
              </a>
            </li>
          ))}
        </ul>
      ) : query ? (
        <p className="mapsearch__none">لا مكانَ بهذا الاسم</p>
      ) : null}
    </form>
  );
}

/** «الإسكندرية» و«الاسكندرية» اسمٌ واحد: الهمزاتُ والتاءُ المربوطة والياءُ تُوحَّد. */
function normalize(s: string) {
  return s
    .trim()
    .replace(/[أإآ]/g, "ا")
    .replace(/ة/g, "ه")
    .replace(/ى/g, "ي")
    .replace(/^ال/, "")
    .replace(/\s+/g, " ");
}
