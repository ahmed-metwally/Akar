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
  <svg {...base(size)}><path d="M19 12H5" /><path d="M11 6l-6 6 6 6" /></svg>
);

export const CashIcon = ({ size = 19 }: P) => (
  <svg {...base(size)}><rect x="2.5" y="6" width="19" height="12" rx="2" /><circle cx="12" cy="12" r="2.6" /><path d="M6 9.5v5M18 9.5v5" /></svg>
);
