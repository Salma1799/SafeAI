import clsx from "clsx";
import type { ReactNode } from "react";
import type { Status } from "../lib/api";
import { STATUS } from "../lib/status";

export function PageHeader({ title, subtitle, actions }: { title: ReactNode; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="mt-1 text-[0.95rem] text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Card({ title, subtitle, actions, children, className, pad = true }: {
  title?: ReactNode; subtitle?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string; pad?: boolean;
}) {
  return (
    <section className={clsx("card", className)}>
      {(title || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1.5 px-5 pt-4">
          <div>
            {title && <h2 className="text-[1.02rem]">{title}</h2>}
            {subtitle && <p className="text-sm text-slate-500">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      <div className={clsx(pad && "p-5", title && pad && "pt-3")}>{children}</div>
    </section>
  );
}

export function StatCard({ label, value, unit, sub, icon, tone = "#2f528a", pct }: {
  label: string; value: ReactNode; unit?: string; sub?: ReactNode; icon: ReactNode; tone?: string; pct?: number;
}) {
  return (
    <div className="card p-4">
      <div className="flex items-center justify-between">
        <span className="text-[0.82rem] font-semibold text-slate-500">{label}</span>
        <span className="grid h-9 w-9 place-items-center rounded-xl" style={{ background: tone + "1a", color: tone }}>{icon}</span>
      </div>
      <div className="mt-2 font-display text-[1.9rem] font-bold leading-none text-slate-900">
        {value}
        {unit && <span className="ml-1 text-base font-medium text-slate-400">{unit}</span>}
      </div>
      {sub && <div className="mt-1.5 text-[0.82rem] text-slate-500">{sub}</div>}
      {pct != null && (
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-100">
          <div className="h-full rounded-full transition-all" style={{ width: `${Math.max(0, Math.min(100, pct))}%`, background: tone }} />
        </div>
      )}
    </div>
  );
}

export function StatusPill({ status, small }: { status: Status; small?: boolean }) {
  const s = STATUS[status];
  return (
    <span className={clsx("chip ring-1", s.bg, s.text, s.ring, small && "px-2 text-[0.7rem]")}>
      <span className="h-2 w-2 rounded-full" style={{ background: s.color }} />
      {s.label}
    </span>
  );
}

export function LevelBadge({ niveau }: { niveau: "urgent" | "attention" | "info" }) {
  const m = { urgent: "bg-red-50 text-red-700", attention: "bg-amber-50 text-amber-700", info: "bg-violet-50 text-violet-700" };
  const l = { urgent: "Urgent", attention: "Attention", info: "À vérifier" };
  return <span className={clsx("chip", m[niveau])}>{l[niveau]}</span>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">{children}</div>;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("animate-pulse rounded-xl bg-slate-200/70", className)} />;
}
