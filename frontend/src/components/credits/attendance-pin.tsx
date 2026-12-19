"use client";

export function AttendancePin({ pin }: { pin: string }) {
  return (
    <div className="inline-flex flex-col items-center rounded-2xl border bg-[#F6F4EE] px-5 py-3">
      <span className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#3F5A0E]">
        Attendance PIN
      </span>
      <span className="mt-1 font-mono text-3xl font-bold tracking-[0.25em] text-[#111111] tabular-nums">
        {pin}
      </span>
    </div>
  );
}
