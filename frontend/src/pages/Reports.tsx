import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import type { User } from "../api/auth";
import { completionReport, exportUrl, practiceReport, type Interval, type ReportQuery } from "../api/reports";
import { Layout } from "../components/Layout";
import { BarChart } from "../components/reports/BarChart";
import { RequireUser } from "../components/RequireUser";
import { addDays } from "../utils/calendar";
import { formatDate } from "../utils/datetime";
import { ConsoleLayout } from "./console/ConsoleLayout";

const SPANS: Record<Interval, number> = { day: 13, week: 83, month: 364 };

export function ReportsView({ user }: { user: User }) {
  const today = formatDate(new Date(), user.household_timezone);
  const [interval, setInterval] = useState<Interval>("week");
  const [groupBy, setGroupBy] = useState<"member" | "item">("member");
  const q: ReportQuery = { from: addDays(today, -SPANS[interval]), to: today, interval, group_by: groupBy };
  const completion = useQuery({ queryKey: ["report", "completion", q], queryFn: () => completionReport(q) });
  const practice = useQuery({
    queryKey: ["report", "practice", q.from, interval],
    queryFn: () => practiceReport(q),
  });
  return (
    <div className="stack">
      <div className="toolbar">
        <label>
          Every
          <select name="interval" value={interval} onChange={(e) => setInterval(e.target.value as Interval)}>
            <option value="day">day (2 weeks)</option>
            <option value="week">week (12 weeks)</option>
            <option value="month">month (a year)</option>
          </select>
        </label>
        <label>
          By
          <select
            name="group_by"
            value={groupBy}
            onChange={(e) => setGroupBy(e.target.value as "member" | "item")}
          >
            <option value="member">person</option>
            <option value="item">task</option>
          </select>
        </label>
        <a className="button" href={exportUrl("completion", q)} download>
          Completion CSV
        </a>
        <a className="button" href={exportUrl("practice", { ...q, group_by: undefined })} download>
          Practice CSV
        </a>
      </div>
      <h2>Tasks done</h2>
      {completion.isPending && <p className="muted">Loading…</p>}
      <div className="charts">
        {(completion.data?.series ?? []).map((s) => (
          <BarChart
            key={s.group.member_id ?? s.group.item_id ?? s.group.label}
            title={`${s.group.label}: % done`}
            unit="%"
            max={100}
            colour="#7c3aed"
            bars={s.buckets.map((b) => ({
              label: b.start,
              value: Math.round((b.completion_rate ?? 0) * 100),
            }))}
          />
        ))}
      </div>
      <h2>Practice</h2>
      <div className="charts">
        {(practice.data?.series ?? [])
          .filter((s) => s.buckets.some((b) => b.minutes > 0 || b.target_minutes > 0))
          .map((s) => (
            <BarChart
              key={s.group.member_id ?? s.group.label}
              title={`${s.group.label}: minutes (dashes: target)`}
              unit="min"
              colour="#0ea5e9"
              bars={s.buckets.map((b) => ({ label: b.start, value: b.minutes, target: b.target_minutes }))}
            />
          ))}
      </div>
    </div>
  );
}

/** REQ-021, REQ-022, REQ-024: trends for the people this user may see, with CSV downloads. */
export function Reports() {
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Reports" user={user}>
          <ReportsView user={user} />
        </Layout>
      )}
    </RequireUser>
  );
}

export function ConsoleReports() {
  return <ConsoleLayout title="Reports">{(user) => <ReportsView user={user} />}</ConsoleLayout>;
}
