import React from "react";
import { cn } from "@/lib/format";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "emerald" | "coral" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", ...props }, ref) => {
    const variants: Record<string, string> = {
      primary:
        "bg-[#1F1F1F] text-white hover:bg-[#333333] dark:bg-[#FFE07D] dark:text-[#1F1F1F] dark:hover:bg-[#f5d366]",
      emerald:
        "bg-[#F26444] text-white hover:bg-[#E15233]",
      coral:
        "bg-[#F26444] text-white hover:bg-[#E15233]",
      outline:
        "border-[1.5px] border-[var(--border)] bg-[var(--surface)] text-[var(--foreground)] hover:bg-[var(--surface-muted)]",
      ghost:
        "text-[var(--foreground-muted)] hover:bg-[var(--surface-muted)] hover:text-[var(--foreground)]",
      danger:
        "bg-red-600 text-white hover:bg-red-700",
    };
    const sizes: Record<string, string> = {
      sm: "h-8 px-3.5 text-xs rounded-xl gap-1.5",
      md: "h-10 px-4 text-sm rounded-xl gap-2",
      lg: "h-11 px-5 text-sm rounded-xl gap-2",
    };
    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center font-semibold transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] focus-visible:ring-offset-1",
          variants[variant],
          sizes[size],
          className
        )}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";

export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-2xl border-[1.5px] border-[var(--border)] bg-[var(--surface)]",
        className
      )}
      {...props}
    />
  );
}

export function Badge({
  children,
  variant = "neutral",
  className,
}: {
  children: React.ReactNode;
  variant?: "neutral" | "emerald" | "amber" | "red" | "navy" | "lavender" | "sky";
  className?: string;
}) {
  const styles: Record<string, string> = {
    neutral: "bg-[var(--surface-muted)] text-[var(--foreground)] border-[var(--border-subtle)]",
    emerald: "bg-[#DCFCE7] text-[#166534] border-[#1F1F1F]/20 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800",
    amber: "bg-[#FFE07D] text-[#1F1F1F] border-[#1F1F1F]/80",
    red: "bg-[#FEE2E2] text-[#991B1B] border-[#991B1B]/30 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800",
    navy: "bg-[#1F1F1F] text-white border-[#1F1F1F] dark:bg-[#2F2F35] dark:text-zinc-100",
    lavender: "bg-[#D8BFFF] text-[#1F1F1F] border-[#1F1F1F]/80",
    sky: "bg-[#BCE5FF] text-[#1F1F1F] border-[#1F1F1F]/80",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-lg border px-2.5 py-0.5 text-[11px] font-semibold whitespace-nowrap",
        styles[variant],
        className
      )}
    >
      {children}
    </span>
  );
}

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "h-10 w-full rounded-xl border-[1.5px] border-[var(--border)] bg-[var(--surface)] px-3.5 text-sm text-[var(--foreground)] placeholder:text-[var(--foreground-muted)]/75 focus:outline-none focus:ring-2 focus:ring-[var(--ring)] focus:border-transparent disabled:opacity-50",
        className
      )}
      {...props}
    />
  )
);
Input.displayName = "Input";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "w-full rounded-xl border-[1.5px] border-[var(--border)] bg-[var(--surface)] p-3.5 text-sm text-[var(--foreground)] placeholder:text-[var(--foreground-muted)]/75 focus:outline-none focus:ring-2 focus:ring-[var(--ring)] focus:border-transparent disabled:opacity-50",
      className
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";

export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, ...props }, ref) => (
    <select
      ref={ref}
      className={cn(
        "h-10 w-full rounded-xl border-[1.5px] border-[var(--border)] bg-[var(--surface)] px-3 text-sm text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--ring)] disabled:opacity-50",
        className
      )}
      {...props}
    />
  )
);
Select.displayName = "Select";

export function Label({ className, ...props }: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return (
    <label
      className={cn("block text-xs font-semibold text-[var(--foreground)] mb-1.5", className)}
      {...props}
    />
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-2xl bg-[var(--surface-muted)]", className)} />;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <Card className="flex flex-col items-center justify-center p-10 text-center">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FFE07D] text-[#1F1F1F] border-[1.5px] border-[#1F1F1F]">
        {icon}
      </div>
      <h3 className="text-base font-bold text-[var(--foreground)]">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-[var(--foreground-muted)]">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </Card>
  );
}

export function statusBadgeVariant(status: string | null | undefined): "emerald" | "amber" | "red" | "neutral" {
  if (!status) return "neutral";
  if (status === "verified_correct" || status === "verified_clean" || status === "strong") return "emerald";
  if (status === "confirmed_calculation_error" || status === "potential_regulatory_violation" || status === "discrepancies_found" || status === "failed") return "red";
  if (status === "requires_additional_information" || status === "requires_professional_review" || status === "minor_review" || status === "partial" || status === "needs_review") return "amber";
  return "neutral";
}
