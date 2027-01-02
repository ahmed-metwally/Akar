/** أيقوناتٌ خطّية مضمَّنة: لا طلبَ شبكةٍ لها، وتأخذ لونَ النصّ المحيط. */
type P = { size?: number };
const base = (size: number) => ({
  width: size, height: size, viewBox: "0 0 24 24", fill: "none",
  stroke: "currentColor", strokeWidth: 1.7,
  strokeLinecap: "round" as const, strokeLinejoin: "round" as const,
  "aria-hidden": true as const,
});

export const HomeIcon = ({ size = 22 }: P) => (
  <svg {...base(size)}><path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" /></svg>
);
export const PinIcon = ({ size = 18 }: P) => (
  <svg {...base(size)}><path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11z" /><circle cx="12" cy="10" r="2.6" /></svg>
);
export const TagIcon = ({ size = 18 }: P) => (
  <svg {...base(size)}><path d="M3 12V5a2 2 0 0 1 2-2h7l9 9-9 9z" /><circle cx="7.5" cy="7.5" r="1.4" /></svg>
);
export const SearchIcon = ({ size = 18 }: P) => (
  <svg {...base(size)}><circle cx="11" cy="11" r="7" /><path d="M20 20l-3.6-3.6" /></svg>
);
export const HeartIcon = ({ size = 18 }: P) => (
  <svg {...base(size)}><path d="M12 20s-7-4.4-7-9.2A4 4 0 0 1 12 8a4 4 0 0 1 7-1.2c0 4.8-7 13.2-7 13.2z" /></svg>
);
export const UserIcon = ({ size = 17 }: P) => (
  <svg {...base(size)}><circle cx="12" cy="8" r="3.6" /><path d="M5 20c1.4-3.8 11.6-3.8 14 0" /></svg>
);
export const BedIcon = ({ size = 16 }: P) => (
  <svg {...base(size)}><path d="M3 18v-7h18v7" /><path d="M3 18h18" /><path d="M6 11V8h5v3" /></svg>
);
export const AreaIcon = ({ size = 16 }: P) => (
  <svg {...base(size)}><path d="M4 9V4h5" /><path d="M20 15v5h-5" /><path d="M4 4l6 6" /><path d="M20 20l-6-6" /></svg>
);
export const ShieldIcon = ({ size = 30 }: P) => (
  <svg {...base(size)}><path d="M12 3l8 3v6c0 5-3.4 8-8 9-4.6-1-8-4-8-9V6z" /><path d="M9 12l2 2 4-4" /></svg>
);
export const ScaleIcon = ({ size = 30 }: P) => (
  <svg {...base(size)}><path d="M12 4v16" /><path d="M6 20h12" /><path d="M4 8h16" /><path d="M7 8l-3 5h6z" /><path d="M17 8l-3 5h6z" /></svg>
);
export const SupportIcon = ({ size = 30 }: P) => (
  <svg {...base(size)}><path d="M4 13a8 8 0 1 1 16 0" /><rect x="2.5" y="13" width="4" height="6" rx="1.6" /><rect x="17.5" y="13" width="4" height="6" rx="1.6" /><path d="M19.5 19v1a2.5 2.5 0 0 1-2.5 2.5h-2" /></svg>
);
export const BoltIcon = ({ size = 30 }: P) => (
  <svg {...base(size)}><path d="M13 3L5 14h6l-1 7 8-11h-6z" /></svg>
);
export const ArrowIcon = ({ size = 16 }: P) => (
  <svg {...base(size)} className="ltr:-scale-x-100"><path d="M19 12H5" /><path d="M11 6l-6 6 6 6" /></svg>
);

export const CashIcon = ({ size = 19 }: P) => (
  <svg {...base(size)}><rect x="2.5" y="6" width="19" height="12" rx="2" /><circle cx="12" cy="12" r="2.6" /><path d="M6 9.5v5M18 9.5v5" /></svg>
);
export const GridIcon = ({ size = 17 }: P) => (
  <svg {...base(size)}><rect x="3" y="3" width="7.5" height="7.5" rx="1.6" /><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.6" /><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.6" /><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.6" /></svg>
);
export const BookmarkIcon = ({ size = 17 }: P) => (
  <svg {...base(size)}><path d="M6.5 3.5h11a1 1 0 0 1 1 1V21l-6.5-4.3L5.5 21V4.5a1 1 0 0 1 1-1z" /></svg>
);
export const ChatIcon = ({ size = 17 }: P) => (
  <svg {...base(size)}><path d="M20.5 12.3c0 4-3.8 7.2-8.5 7.2-1 0-2-.15-2.9-.42L4 20.5l1.5-3.8C4.2 15.5 3.5 14 3.5 12.3c0-4 3.8-7.2 8.5-7.2s8.5 3.2 8.5 7.2z" /></svg>
);
/** سهمٌ يشير إلى طيّ القائمة أو توسيعها — والواجهةُ من اليمين لليسار. */
export const ChevronIcon = ({ size = 16, flipped = false }: P & { flipped?: boolean }) => (
  <svg {...base(size)} className="ltr:-scale-x-100" style={{ transform: flipped ? "rotate(180deg)" : undefined, transition: "transform .22s ease" }}><path d="M14.5 5.5 8 12l6.5 6.5" /></svg>
);

export const MailIcon = ({ size = 14 }: P) => (
  <svg {...base(size)}><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3.5 6.5l8.5 6 8.5-6" /></svg>
);
export const PhoneIcon = ({ size = 14 }: P) => (
  <svg {...base(size)}><path d="M6.5 3h3l1.5 4-2 1.4a12 12 0 0 0 5.6 5.6L16 12l4 1.5v3a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 3.5 5.2 2 2 0 0 1 5.5 3z" /></svg>
);

/* ── أيقوناتُ نموذج الواجهة (٢٤ ديسمبر ٢٠٢٦) ── */
export const InfoIcon = ({ size = 18 }: P) => (
  <svg {...base(size)}><circle cx="12" cy="12" r="9" /><path d="M12 11v5" /><path d="M12 7.6v.6" /></svg>
);
export const DocIcon = ({ size = 18 }: P) => (
  <svg {...base(size)}><path d="M6 3h7l5 5v13H6z" /><path d="M13 3v5h5" /><path d="M9 13h6" /><path d="M9 17h4" /></svg>
);
export const ClockIcon = ({ size = 16 }: P) => (
  <svg {...base(size)}><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3.2 2" /></svg>
);
export const SealIcon = ({ size = 18 }: P) => (
  <svg {...base(size)}><path d="M12 3l2.3 1.6 2.8-.2.9 2.7 2.3 1.6-1 2.6 1 2.6-2.3 1.6-.9 2.7-2.8-.2L12 21l-2.3-1.6-2.8.2-.9-2.7L3.7 15.3l1-2.6-1-2.6 2.3-1.6.9-2.7 2.8.2z" /><path d="M9.2 12.2l1.9 1.9 3.7-3.9" /></svg>
);

/** مشاركة — ثلاثُ عقدٍ موصولة. */
export function ShareIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true"
         stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="18" cy="5" r="3" /><circle cx="6" cy="12" r="3" /><circle cx="18" cy="19" r="3" />
      <path d="M8.6 10.5 15.4 6.6M8.6 13.5l6.8 3.9" />
    </svg>
  );
}

/** حمّام — مِغسلةٌ وصنبور. */
export function BathIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true"
         stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4z" />
      <path d="M7 12V6a2 2 0 0 1 4 0" /><path d="M6 19.5 5 21M18 19.5 19 21" />
    </svg>
  );
}

/** واتساب — السمّاعةُ داخل فقاعة. علامةٌ تجاريةٌ لغيرنا، فتُرسم بحدٍّ أدنى
 *  يدلّ على القناة ولا يُعيد إنتاج شعارها. */
export function WhatsAppIcon({ size = 18 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true"
         stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 11.5a8.5 8.5 0 0 1-12.6 7.4L3.5 20.5l1.6-4.8A8.5 8.5 0 1 1 21 11.5z" />
      <path d="M8.8 9.2c-.2 1.9 1.3 4 3.1 5 .8.4 1.6.6 2.2.5.4-.1.7-.5.9-1 .1-.3 0-.5-.2-.7l-1.2-.7c-.3-.1-.5 0-.7.2l-.3.4c-.9-.3-1.7-1.1-2.1-2l.4-.3c.2-.2.3-.4.2-.7l-.6-1.2c-.1-.3-.4-.4-.7-.3-.5.2-.9.5-1 .8z" />
    </svg>
  );
}
