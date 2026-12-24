interface Props {
  height?: number;
  variant?: "auto" | "light" | "dark";
}

export function BrandWordmark({ height = 26, variant = "auto" }: Props) {
  const textColor = variant === "light" ? "#FFFFFF" : variant === "dark" ? "#111827" : "currentColor";
  return (
    <span className="brand-wordmark" style={{ display: "inline-flex", alignItems: "center", gap: 9, lineHeight: 1 }}>
      <svg
        width={height}
        height={height}
        viewBox="0 0 28 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <rect x="1.25" y="1.25" width="25.5" height="25.5" rx="7" fill="#0F1115" stroke="#F2551D" strokeWidth="1.5" />
        <path d="M7.5 6.8H16L20.5 11.3V20.5H7.5V6.8Z" stroke="#FFFFFF" strokeWidth="1.65" strokeLinejoin="round" />
        <path d="M15.8 6.8V11.6H20.5" stroke="#FFFFFF" strokeWidth="1.4" strokeLinejoin="round" />
        <circle cx="17.2" cy="17.2" r="3.4" fill="#0F1115" stroke="#F2551D" strokeWidth="1.75" />
        <path d="M19.8 19.8L22.6 22.6" stroke="#F2551D" strokeWidth="1.9" strokeLinecap="round" />
      </svg>
      <span
        style={{
          fontFamily: "var(--font-display)",
          fontWeight: 700,
          fontSize: Math.round(height * 0.58),
          letterSpacing: "0.08em",
          color: textColor,
          whiteSpace: "nowrap",
        }}
      >
        PATRAM
      </span>
      <span
        style={{
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "2px 7px",
          borderRadius: 9999,
          background: "#F2551D",
          color: "#FFFFFF",
          fontFamily: "var(--font-sans)",
          fontWeight: 700,
          fontSize: Math.max(9, Math.round(height * 0.36)),
          letterSpacing: "0.07em",
        }}
      >
        QA
      </span>
    </span>
  );
}
