export function SeedsLogo({ compact = false, light = false }: { compact?: boolean; light?: boolean }) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width="36"
        height="36"
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0"
      >
        <rect width="40" height="40" rx="10" fill={light ? '#16865B' : '#124734'} />
        <path
          d="M20 31V17"
          stroke="#A7F3D0"
          strokeWidth="2.6"
          strokeLinecap="round"
        />
        <path
          d="M20 22C20 15.5 25 11 31 11C31 17 26.5 22 20 22Z"
          fill="#10B981"
        />
        <path
          d="M20 25C20 19.5 15.5 15.5 10 15.5C10 20.8 14.2 25 20 25Z"
          fill="#F59E0B"
        />
        <circle cx="20" cy="31" r="2.2" fill="#ECFDF5" />
      </svg>
      {!compact && (
        <div className="leading-tight">
          <div className={`text-base font-extrabold tracking-tight ${light ? 'text-white' : 'text-[#124734]'}`}>
            SEEDS
          </div>
          <div className={`text-[10px] font-medium ${light ? 'text-emerald-200' : 'text-slate-500'}`}>
            V.R. Siddhartha Incubation
          </div>
        </div>
      )}
    </div>
  );
}
