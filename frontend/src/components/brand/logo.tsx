import React from "react";

export function TaxLensLogo({
  size = 34,
  showWordmark = true,
  inverted = false,
  className = "",
}: {
  size?: number;
  showWordmark?: boolean;
  inverted?: boolean;
  className?: string;
}) {
  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect
          width="64"
          height="64"
          rx="16"
          fill={inverted ? "#FFE07D" : "#262626"}
        />
        <path
          d="M17 13h22a3 3 0 0 1 3 3v31l-3.8-2.3-3.8 2.3-3.8-2.3-3.8 2.3-3.8-2.3-3.8 2.3L14 45V16a3 3 0 0 1 3-3Z"
          fill="#FFFFFF"
        />
        <rect x="21" y="20" width="13" height="2.6" rx="1.3" fill="#262626" />
        <rect x="21" y="26" width="9" height="2.4" rx="1.2" fill="#9CA3AF" />
        <circle cx="39" cy="38" r="10.5" fill="#262626" stroke="#F26444" strokeWidth="2.8" />
        <path
          d="M39 32.2 43.8 34.2v3.7c0 3-2 5.4-4.8 6.3-2.8-.9-4.8-3.3-4.8-6.3v-3.7L39 32.2Z"
          fill="#FFE07D"
        />
        <path
          d="m36.8 38.2 1.5 1.6 3.1-3.3"
          stroke="#262626"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <line
          x1="46.8"
          y1="45.8"
          x2="52"
          y2="51"
          stroke="#F26444"
          strokeWidth="3.8"
          strokeLinecap="round"
        />
      </svg>
      {showWordmark && (
        <span
          className={`font-display text-[19px] font-extrabold tracking-[-0.03em] ${
            inverted ? "text-white" : "text-[#F26444]"
          }`}
        >
          TaxLens
          <span className={inverted ? "text-[#FFE07D]" : "text-[var(--foreground)]"}>
            {" "}AI
          </span>
        </span>
      )}
    </span>
  );
}
