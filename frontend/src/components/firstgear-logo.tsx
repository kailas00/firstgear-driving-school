import { cn } from "@/lib/utils";

interface FirstGearLogoProps {
  size?: "sm" | "md";
  inverted?: boolean;
  className?: string;
}

/** Automotive-signature FG monogram emblem + rental-agency style wordmark. */
export function FirstGearLogo({
  size = "md",
  inverted = false,
  className,
}: FirstGearLogoProps) {
  const iconBox = size === "sm" ? "h-7 w-9" : "h-8 w-10";
  const textSize = size === "sm" ? "text-[15px]" : "text-[17px]";

  return (
    <span className={cn("inline-flex items-center gap-2.5 select-none", className)}>
      <svg
        viewBox="0 0 64 44"
        aria-hidden="true"
        className={cn(iconBox, "shrink-0")}
      >
        {/* Angled carbon chassis badge */}
        <path
          d="M8 4h48a4 4 0 0 1 3.9 4.9l-5.2 26A6 6 0 0 1 48.8 40H8a4 4 0 0 1-3.9-4.9l5.2-26A6 6 0 0 1 15.2 4Z"
          fill={inverted ? "#D6F24C" : "#111111"}
        />
        {/* Speed accent stripe */}
        <path
          d="M6 34h46l-1.2 4H5.2Z"
          fill={inverted ? "#111111" : "#D6F24C"}
          opacity="0.95"
        />
        {/* Stylized slanted FG monogram */}
        <path
          d="M17.5 11.5h14.5l-1 4.2h-9.4l-1.1 5.2h7.6l-.9 4h-7.6l-1.6 7.6h-5.1l4.6-21Z"
          fill={inverted ? "#111111" : "#F6F4EE"}
        />
        <path
          d="M35.4 11.5h12.8l-1 4.2h-8.5l-2.3 11.3c-.2.9.4 1.4 1.4 1.4h4.7l.9-4.3h-4.1l.8-3.7h8.8l-2.4 12.1H35.2c-4.2 0-6.5-2.3-5.6-6.6l1.7-8.3c.9-4.2 3.4-6.1 4.1-6.1Z"
          fill={inverted ? "#111111" : "#D6F24C"}
        />
      </svg>

      <span className={cn("inline-flex flex-col leading-none", textSize)}>
        <span className="flex items-baseline font-black italic uppercase tracking-[0.06em]">
          <span className={inverted ? "text-[#F6F4EE]" : "text-foreground"}>
            FIRST
          </span>
          <span
            className={cn(
              "ml-0.5",
              inverted ? "text-[#D6F24C]" : "text-brand-olive"
            )}
          >
            GEAR
          </span>
        </span>
        <span
          className={cn(
            "mt-0.5 h-[2px] w-full rounded-full",
            inverted
              ? "bg-gradient-to-r from-[#D6F24C] via-[#D6F24C]/60 to-transparent"
              : "bg-gradient-to-r from-[#111111] via-[#D6F24C] to-transparent"
          )}
        />
      </span>
    </span>
  );
}
