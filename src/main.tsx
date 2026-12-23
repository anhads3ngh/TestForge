import { createRoot } from "react-dom/client";
import { useState } from "react";
import {
  Layers,
  ArrowUpRight,
  Download,
  CircleCheck,
  CircleX,
  Timer,
  ListChecks,
  Search,
  Database,
  Monitor,
  Braces,
  ChevronRight,
  X,
  GitBranch,
  Bug,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import runs from "./runs.json";
import "./style.css";

const layers = ["api", "browser", "data"],
  labels = ["REST API", "Browser", "Database"],
  icons = [Braces, Monitor, Database];
const names = ["Balance limit", "Retry conflict", "Lost cent", "Baseline"];
const reasons = [
  "Transferring the entire balance returns HTTP 422. The comparison rejects an amount equal to available funds.",
  "Replaying an identical reference returns HTTP 409 instead of the original receipt.",
  "A fractional dollar transfer credits savings one cent less than the debit. Compare the wallet sum with the visible savings amount.",
  "All transfer checks passed without injected faults.",
];
const history = runs.map((r, i) => ({
  scenario: names[i],
  Passed: r.rows.filter((t) => !t.failed).length,
  Failed: r.rows.filter((t) => t.failed).length,
}));
const title = (s: string) =>
  s.replaceAll("_", " ").replace("[", " · ").replace("]", "");
type Row = (typeof runs)[number]["rows"][number];
function App() {
  const [idx, select] = useState(3),
    [query, search] = useState(""),
    [layer, filter] = useState(""),
    [status, setStatus] = useState(""),
    [detail, open] = useState<Row | null>(null);
  const [issues, setIssues] = useState<Record<string, string>>(() =>
    JSON.parse(localStorage.getItem("tf-issues") || "{}"),
  );
  const run = runs[idx],
    { rows } = run,
    { Passed, Failed } = history[idx];
  function choose(i: number) {
    select(i);
    search("");
    filter("");
    setStatus("");
    open(null);
  }
  const visible = rows
    .filter(
      (t) =>
        (!layer || layer === t.layer) &&
        title(t.name).includes(query.toLowerCase()) &&
        (!status || status === (t.failed ? "Failed" : "Passed")),
    )
    .sort((a, b) => Number(b.failed) - Number(a.failed));
  const exportData = [
    "Scenario,Layer,Test,Result,Milliseconds",
    ...visible.map((t) =>
      [run.mode, t.layer, t.name, t.failed ? "Failed" : "Passed", t.ms].join(
        ",",
      ),
    ),
  ].join("\n");
  return (
    <>
      <header>
        <nav>
          <strong>
            <Layers size={30} color="#6046e8" strokeWidth={2.6} />
            TestForge
          </strong>
          <span className="hidden sm:flex">/　 Banking QA</span>
          <a className="ml-auto" href="https://github.com/anhads3ngh/TestForge">
            <GitBranch size={16} />
            Repository <ArrowUpRight size={15} />
          </a>
        </nav>
      </header>
      <main>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <small>TRANSFER SERVICE　 /　 REGRESSION</small>
            <h1>Quality overview</h1>
          </div>
          <div className="flex gap-2">
            <select
              aria-label="Scenario"
              value={idx}
              onChange={(e) => choose(+e.target.value)}
            >
              {names.map((n, i) => (
                <option value={i} key={n}>
                  {n}
                </option>
              ))}
            </select>
            <a
              className="primary"
              download={"testforge-" + run.mode + ".csv"}
              href={
                "data:text/csv;charset=utf-8," + encodeURIComponent(exportData)
              }
            >
              <Download size={16} />
              Export CSV
            </a>
          </div>
        </div>
        <p className="mt-2">
          Recorded pytest results for a simulated bank. Select a scenario to
          inspect an injected fault.
        </p>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
          {[
            ["Test cases", rows.length, ListChecks, "#6546dd"],
            [
              "Pass rate",
              +((Passed / rows.length) * 100).toFixed(1) + "%",
              CircleCheck,
              "#078461",
            ],
            ["Failed tests", Failed, CircleX, "#ce4757"],
            ["Run time", run.seconds.toFixed(2) + "s", Timer, "#3573c8"],
          ].map(([label, val, Icon, color]: any) => (
            <section key={label}>
              <div className="flex justify-between items-center">
                <p>{label}</p>
                <Icon size={20} color={color} />
              </div>
              <h2>{val}</h2>
            </section>
          ))}
        </div>
        <div className="grid md:grid-cols-2 gap-4 mt-4">
          <section>
            <div className="flex justify-between items-center">
              <h3>Run comparison</h3>
              <span className="flex gap-3 text-xs">
                <b>● Passed</b>
                <em>● Failed</em>
              </span>
            </div>
            <div className="h-44 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={history}
                  margin={{ right: 5, top: 5 }}
                  onClick={(s) => {
                    if (s.activeTooltipIndex != null)
                      choose(+s.activeTooltipIndex);
                  }}
                  style={{ cursor: "pointer" }}
                >
                  <CartesianGrid vertical={false} strokeDasharray="4 4" />
                  <XAxis
                    dataKey="scenario"
                    axisLine={false}
                    tickLine={false}
                    fontSize={11}
                    interval={0}
                  />
                  <YAxis
                    width={25}
                    axisLine={false}
                    tickLine={false}
                    fontSize={11}
                    ticks={[0, 5, 10, 15, 20, 22]}
                    domain={[0, 22]}
                  />
                  <Tooltip cursor={{ fill: "#f6f5ff" }} />
                  <Bar
                    isAnimationActive={false}
                    dataKey="Passed"
                    stackId="a"
                    fill="#6954dd"
                    barSize={38}
                  />
                  <Bar
                    isAnimationActive={false}
                    dataKey="Failed"
                    stackId="a"
                    fill="#fb7d71"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
          <section>
            <h3>Results by layer</h3>
            {layers.map((l, i) => {
              const tests = rows.filter((r) => r.layer === l),
                pass = tests.filter((t) => !t.failed).length,
                Icon = icons[i];
              return (
                <button
                  key={l}
                  className="block w-full mt-5"
                  onClick={() => {
                    filter(l);
                    search("");
                    setStatus("");
                    document.querySelector("#results")?.scrollIntoView();
                  }}
                >
                  <div className="flex items-center gap-2">
                    <Icon size={16} />
                    {labels[i]}
                    <span className="ml-auto text-xs">
                      {pass} / {tests.length} passed
                    </span>
                    <ChevronRight size={14} />
                  </div>
                  <div className="track">
                    <div style={{ width: (100 * pass) / tests.length + "%" }} />
                  </div>
                </button>
              );
            })}
          </section>
        </div>
        {Failed > 0 && (
          <section className="mt-4 flex gap-4 items-center flex-wrap">
            <Bug color="#ca4656" />
            <div className="flex-1 min-w-48">
              <h3>
                {idx === 2 ? "Critical" : "High"} · {names[idx]}
              </h3>
              <p>{reasons[idx]}</p>
            </div>
            <select
              aria-label="Defect status"
              value={issues[run.mode] || "Open"}
              onChange={(e) => {
                const next = { ...issues, [run.mode]: e.target.value };
                localStorage.setItem("tf-issues", JSON.stringify(next));
                setIssues(next);
              }}
            >
              {["Open", "Investigating", "Reviewed"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
            <small>Saved locally</small>
          </section>
        )}
        <section id="results" className="mt-4">
          <div className="flex gap-2 items-center flex-wrap mb-4">
            <h3 className="mr-auto">Test results · {visible.length}</h3>
            <label>
              <Search size={15} />
              <input
                aria-label="Search tests"
                placeholder="Search tests"
                value={query}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            <select
              aria-label="Layer"
              value={layer}
              onChange={(e) => filter(e.target.value)}
            >
              <option value="">All layers</option>
              {layers.map((l, i) => (
                <option key={l} value={l}>
                  {labels[i]}
                </option>
              ))}
            </select>
            <select
              aria-label="Result"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            >
              <option value="">All results</option>
              <option>Failed</option>
              <option>Passed</option>
            </select>
          </div>
          <div className="row heading">
            <span>Test case</span>
            <span>Layer</span>
            <span>Result</span>
            <span>Time</span>
          </div>
          {visible.map((t) => (
            <button className="row" key={t.name} onClick={() => open(t)}>
              <span>{title(t.name)}</span>
              <span>{labels[layers.indexOf(t.layer)]}</span>
              <span className={t.failed ? "bad" : "ok"}>
                {t.failed ? "Failed" : "Passed"}
              </span>
              <span>{t.ms} ms</span>
              <ChevronRight size={15} />
            </button>
          ))}
          {!visible.length && (
            <p className="py-6">
              No matching tests.{" "}
              <button onClick={() => choose(idx)}>Clear filters</button>
            </p>
          )}
        </section>
        <footer>
          TestForge　 /　 FastAPI · PostgreSQL · Playwright　 /　 Synthetic
          accounts only
        </footer>
      </main>
      {detail && (
        <dialog
          ref={(el) => {
            if (el && !el.open) el.showModal();
          }}
          onClose={() => open(null)}
        >
          <button
            className="float-right"
            aria-label="Close"
            onClick={() => open(null)}
          >
            <X />
          </button>
          <small>
            {names[idx]} · {detail.ms} ms
          </small>
          <h3 className="my-4">{title(detail.name)}</h3>
          <p>
            {detail.failed
              ? reasons[idx]
              : "Passed all assertions for this case."}
          </p>
          <a
            className="mt-5"
            href={
              "https://github.com/anhads3ngh/TestForge/blob/main/tests/test_" +
              detail.layer +
              ".py"
            }
          >
            View test source <ArrowUpRight size={16} />
          </a>
        </dialog>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
