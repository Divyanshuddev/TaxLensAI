"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { BarChart3 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { AnalyticsSummary, BillCategory } from "@/lib/types";
import { formatINR } from "@/lib/format";
import { Card, EmptyState, Input, Select, Skeleton } from "@/components/ui/primitives";

const COLORS = ["#0B1F3A", "#059669", "#1E4D8C", "#10B981", "#D97706", "#64748B", "#0F766E"];

export default function AnalyticsPage() {
  const [category, setCategory] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const { data: categories = [] } = useQuery<BillCategory[]>({
    queryKey: ["categories"],
    queryFn: () => apiFetch("/categories"),
  });

  const qs = new URLSearchParams();
  if (category) qs.set("category", category);
  if (dateFrom) qs.set("date_from", dateFrom);
  if (dateTo) qs.set("date_to", dateTo);

  const { data, isLoading } = useQuery<AnalyticsSummary>({
    queryKey: ["analytics", category, dateFrom, dateTo],
    queryFn: () => apiFetch(`/analytics/summary?${qs.toString()}`),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Analytics</h1>
        <p className="text-sm text-[var(--foreground-muted)]">Real database-aggregated metrics from your uploaded bills. No fabricated numbers.</p>
      </div>

      <Card className="p-4 grid sm:grid-cols-3 gap-3">
        <Select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.key} value={c.key}>{c.label_en}</option>)}
        </Select>
        <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} title="From date" />
        <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} title="To date" />
      </Card>

      {isLoading ? (
        <Skeleton className="h-80" />
      ) : !data || data.total_bills === 0 ? (
        <EmptyState
          icon={<BarChart3 className="h-6 w-6" />}
          title="No analytics data yet"
          description="Upload and analyze bills to populate spending trends, tax comparisons, and discrepancy charts."
        />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            {[
              ["Bills Scanned", String(data.total_bills)],
              ["Total Spending", formatINR(data.total_spending)],
              ["Verified Tax Paid", formatINR(data.total_tax_paid)],
              ["Confirmed Errors", formatINR(data.confirmed_discrepancies)],
              ["Complaints Drafted", String(data.complaints_count)],
            ].map(([lbl, val]) => (
              <Card key={lbl} className="p-4">
                <p className="text-xs text-[var(--foreground-muted)]">{lbl}</p>
                <p className="mt-1 text-lg font-bold font-mono tabular-nums">{val}</p>
              </Card>
            ))}
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <Card className="p-5">
              <h2 className="text-sm font-bold mb-4">Monthly Spending Trend</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.monthly_trends}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                    <XAxis dataKey="month" fontSize={11} />
                    <YAxis fontSize={11} />
                    <Tooltip formatter={(v) => formatINR(Number(v))} />
                    <Line type="monotone" dataKey="spending" stroke="#0B1F3A" strokeWidth={2.5} dot={{ r: 3 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-5">
              <h2 className="text-sm font-bold mb-4">Category Distribution</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={data.by_category} dataKey="amount" nameKey="category" innerRadius={55} outerRadius={90} paddingAngle={2}>
                      {data.by_category.map((_, idx) => <Cell key={idx} fill={COLORS[idx % COLORS.length]} />)}
                    </Pie>
                    <Tooltip formatter={(v) => formatINR(Number(v))} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-5">
              <h2 className="text-sm font-bold mb-4">Actual vs Expected Tax</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.monthly_trends}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                    <XAxis dataKey="month" fontSize={11} />
                    <YAxis fontSize={11} />
                    <Tooltip formatter={(v) => formatINR(Number(v))} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="actual_tax" name="Actual Tax" fill="#0B1F3A" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="expected_tax" name="Expected Tax" fill="#059669" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-5">
              <h2 className="text-sm font-bold mb-4">Top Merchants by Spend</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_merchant.slice(0, 6)} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                    <XAxis type="number" fontSize={11} />
                    <YAxis dataKey="merchant" type="category" width={110} fontSize={10} />
                    <Tooltip formatter={(v) => formatINR(Number(v))} />
                    <Bar dataKey="amount" fill="#059669" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
