import { useState, useRef, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Download,
  Moon,
  Sun,
  CalendarDays,
  FolderGit2,
  Layers,
  ClipboardCheck,
  Database,
  ArrowUpRight,
  ArrowRight,
  ChartNoAxesColumn,
  Grid2X2,
  Lightbulb,
  FileText,
  GitFork,
  ChevronDown,
} from "lucide-react";
import logo from "./logo.svg";
import graph from "../data/samples/graph.json";
import "@fontsource-variable/inter/index.css";
import "@fontsource-variable/manrope/index.css";
import "./style.css";

const files = import.meta.glob("../data/processed/*.csv", {
  query: "?raw",
  import: "default",
  eager: true,
}) as Record<string, string>;
function read(name: string) {
  const [head, ...lines] = files["../data/processed/" + name + ".csv"]
    .trim()
    .split(/\r?\n/);
  return lines.map(
    (line) =>
      Object.fromEntries(
        line.split(",").map((value, i) => [head.split(",")[i], value]),
      ) as Record<string, string>,
  );
}
const sample = read("sample"),
  sim = read("simulation"),
  osv = read("osv")[0],
  fields = read("fields"),
  retention = read("retention");
const total = sample.reduce((s, r) => s + Number(r.requested), 0),
  found = sample.reduce((s, r) => s + Number(r.available), 0);
const pct = (n: number) => +n.toFixed(1) + "%";
const repo = "https://github.com/Ankit-builds1/supplylens";
const pages = ["Overview", "Inventory", "Simulator", "Methods"];
function Save({ name }: { name: string }) {
  return (
    <a
      className="icon"
      href={name + ".csv"}
      download
      title={"Download " + name + ".csv"}
      aria-label={"Download " + name + ".csv"}
    >
      <Download size={17} />
    </a>
  );
}
function Overview() {
  const [recent, setRecent] = useState(false),
    [heat, setHeat] = useState(false),
    [eco, setEco] = useState("Both");
  const source = recent ? "recent" : "checks";
  const checks = read(source);
  const labels = [...new Set(checks.map((r) => r.field))].sort(
    (a, b) => sum(a) - sum(b),
  );
  function sum(f: string) {
    return checks
      .filter((r) => r.field === f)
      .reduce((s, r) => s + Number(r.percent), 0);
  }
  const packs = checks.filter((r) => r.field === "Packaging");
  const stats = [
    {
      icon: FolderGit2,
      name: "Repositories",
      value: total,
      note: "50 npm · 50 PyPI",
    },
    {
      icon: ClipboardCheck,
      name: "Scorecard records",
      value: found,
      note: "6 unavailable",
    },
    {
      icon: Layers,
      name: "SBOM components",
      value: graph.packages.length,
      note: "2 sample applications",
    },
    {
      icon: Database,
      name: "OSV records",
      value: osv.returned,
      note: osv.valid + " passed validation",
    },
  ];
  return (
    <>
      <section className="stats">
        {stats.map(({ icon: Icon, name, value, note }) => (
          <div className="metric" key={name}>
            <div className="tile">
              <Icon size={22} />
            </div>
            <div>
              <span>{name}</span>
              <strong>{value}</strong>
              <small>{note}</small>
            </div>
          </div>
        ))}
      </section>
      <div className="layout">
        <article>
          <div className="row">
            <h2>Scorecard check coverage</h2>
            <div className="flex gap-2 items-center">
              <div className="toggle">
                {[ChartNoAxesColumn, Grid2X2].map((Icon, i) => (
                  <button
                    key={i}
                    aria-label={i ? "Heatmap" : "Bar chart"}
                    title={i ? "Heatmap" : "Bar chart"}
                    aria-pressed={heat === !!i}
                    onClick={() => setHeat(!!i)}
                  >
                    <Icon size={17} />
                  </button>
                ))}
              </div>
              <Save name={source} />
            </div>
          </div>
          <div className="row legend">
            <div className="flex gap-4">
              {["npm", "PyPI"].map((e) => (
                <button
                  key={e}
                  aria-pressed={eco === "Both" || e === eco}
                  onClick={() => setEco(eco === e ? "Both" : e)}
                  title={"Show only " + e + " or reset"}
                >
                  <i className={e} />
                  {e}
                </button>
              ))}
            </div>
            <label className="select">
              <select
                aria-label="Assessment age"
                value={+recent}
                onChange={(e) => setRecent(e.target.value === "1")}
              >
                <option value="0">All assessments</option>
                <option value="1">Last 90 days</option>
              </select>
              <ChevronDown size={14} />
            </label>
          </div>
          <div className={heat ? "heat" : "bars"}>
            {labels.map((f) => (
              <div className="pair" key={f}>
                <span>{f.replaceAll("-", " ")}</span>
                <div className="tracks">
                  {checks
                    .filter(
                      (r) =>
                        r.field === f &&
                        (eco === "Both" || eco === r.ecosystem),
                    )
                    .map((r) => {
                      const n = Number(r.percent),
                        count =
                          Number(r.measured) +
                          Number(r.unavailable) +
                          Number(r.absent);
                      const tip =
                        r.ecosystem +
                        " · " +
                        r.measured +
                        " of " +
                        count +
                        " measured · " +
                        r.unavailable +
                        " unavailable · " +
                        r.absent +
                        " absent";
                      return (
                        <div
                          className={"track " + r.ecosystem}
                          key={r.ecosystem}
                          tabIndex={0}
                          data-tip={tip}
                          aria-label={f + " " + tip}
                        >
                          <div
                            className="fill"
                            style={
                              heat
                                ? { opacity: 0.12 + (n * 0.38) / 100 }
                                : { width: n + "%" }
                            }
                          ></div>
                          <b style={heat ? {} : { left: n + "%" }}>
                            {heat ? r.ecosystem + "  " : ""}
                            {pct(n)}
                          </b>
                        </div>
                      );
                    })}
                </div>
              </div>
            ))}
          </div>
          <p className="caption">
            Share of returned records with a numeric result. A score of zero
            counts as measured.
          </p>
        </article>
        <article className="sample">
          <div className="row">
            <h2>Record availability</h2>
            <Save name="sample" />
          </div>
          <div className="donut">
            <svg viewBox="0 0 220 220" aria-hidden>
              <circle
                cx="110"
                cy="110"
                r="94"
                pathLength="100"
                stroke="var(--p)"
                strokeDasharray="93 7"
              />
              <circle
                cx="110"
                cy="110"
                r="94"
                pathLength="100"
                stroke="var(--faint)"
                strokeDasharray="5 95"
                strokeDashoffset="-94"
              />
            </svg>
            <div>
              <strong>{pct((100 * found) / total)}</strong>
              <span>Available</span>
            </div>
          </div>
          <div className="row key">
            <span>
              <i className="npm" />
              Available
            </span>
            <b>{found}</b>
          </div>
          <div className="row key">
            <span>
              <i className="missing" />
              Unavailable
            </span>
            <b>{total - found}</b>
          </div>
          <div className="breakdown">
            {sample.map((r) => (
              <div key={r.ecosystem}>
                <span>{r.ecosystem}</span>
                <strong>
                  {r.available} <small>/ {r.requested}</small>
                </strong>
              </div>
            ))}
          </div>
        </article>
      </div>
      <section className="insight">
        <Lightbulb size={22} />
        <div>
          <h3>Packaging has the largest coverage gap</h3>
          <p>
            Only {pct(+packs[0].percent)} of npm records and{" "}
            {pct(+packs[1].percent)} of PyPI records have a numeric Packaging
            result{recent ? " in the 90-day window" : ""}. This measures data
            availability, not project security.
          </p>
        </div>
        <a href="#methods">
          Methods <ArrowRight size={16} />
        </a>
      </section>
      <div className="layout lower">
        <article>
          <div className="row">
            <h2>OSV metadata validation</h2>
            <Save name="osv" />
          </div>
          <p>
            Of {osv.requested} fixed advisory IDs, {osv.returned} returned
            records. This sample is independent of the package inventory.
          </p>
          {[
            ["Schema valid", "valid"],
            ["Matching identifier", "matching_id"],
            ["Consistent dates", "chronological"],
          ].map(([label, k]) => (
            <div key={k} className="key row">
              {label}
              <b>
                {osv[k]} / {osv.returned}
              </b>
            </div>
          ))}
        </article>
        <article>
          <GitFork color="var(--p)" />
          <h2>Explore the inventory</h2>
          <p>
            Follow seven fictional packages from Syft inventories into the GUAC
            graph.
          </p>
          <a className="link" href="#inventory">
            View graph <ArrowRight size={16} />
          </a>
        </article>
      </div>
    </>
  );
}

function Inventory() {
  const [sel, set] = useState(graph.packages[2]);
  const split = (id: string) => id.split("/")[1].split("@")[0].slice(9);
  const next = graph.edges.filter(([a]) => a === sel).map((e) => e[1]);
  const prev = graph.edges.filter(([, b]) => b === sel).map((e) => e[0]);
  const coords = [
    [50, 20],
    [83, 20],
    [17, 36],
    [50, 51],
    [17, 84],
    [50, 84],
    [83, 84],
  ];
  return (
    <>
      <div className="layout">
        <article>
          <h2>GUAC dependency graph</h2>
          <p>
            Select a package to inspect its links. The top group uses npm. The
            bottom row shows the independent Python entries.
          </p>
          <div className="graph">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none">
              <defs>
                <marker
                  id="arrow"
                  markerWidth="4"
                  markerHeight="4"
                  refX="3"
                  refY="2"
                  orient="auto"
                >
                  <path d="M0 0L4 2L0 4Z" fill="var(--p)" />
                </marker>
              </defs>
              {graph.edges.map(([a, b]) => {
                const [x, y] = coords[graph.packages.indexOf(a)],
                  [u, v] = coords[graph.packages.indexOf(b)];
                return (
                  <line
                    key={b}
                    x1={x}
                    y1={y}
                    x2={u - 12}
                    y2={v - (v - y) * 0.36}
                    stroke="var(--p)"
                    strokeWidth=".55"
                    markerEnd="url(#arrow)"
                  />
                );
              })}
            </svg>
            {graph.packages.map((p, i) => (
              <button
                key={p}
                onClick={() => set(p)}
                aria-pressed={p === sel}
                style={{ left: coords[i][0] + "%", top: coords[i][1] + "%" }}
              >
                {split(p)}
                <small>{i < 4 ? "npm" : "PyPI"}</small>
              </button>
            ))}
          </div>
          <p className="caption">
            Arrows point from a package to its dependency. Names omit the shared
            sl-study- prefix.
          </p>
        </article>
        <article>
          <h2>Package details</h2>
          <p className="id">{sel}</p>
          <h3>Depends on</h3>
          {next.length ? (
            next.map((id) => (
              <button className="link block" key={id} onClick={() => set(id)}>
                {split(id)} <ArrowRight size={15} />
              </button>
            ))
          ) : (
            <p>No recorded dependencies</p>
          )}
          <h3>Required by</h3>
          {prev.length ? (
            prev.map((id) => (
              <button className="link block" key={id} onClick={() => set(id)}>
                {split(id)} <ArrowRight size={15} />
              </button>
            ))
          ) : (
            <p>No recorded parents</p>
          )}
        </article>
      </div>
      <div className="layout lower">
        <article>
          <div className="row">
            <h2>Syft field coverage</h2>
            <Save name="fields" />
          </div>
          <p>Only the JavaScript lockfile supplied license metadata.</p>
          <table>
            <thead>
              <tr>
                <th>Field</th>
                <th>JavaScript</th>
                <th>Python</th>
              </tr>
            </thead>
            <tbody>
              {fields.slice(0, 5).map((f) => (
                <tr key={f.field}>
                  <td>{f.field}</td>
                  {fields
                    .filter((q) => q.field === f.field)
                    .map((q) => (
                      <td key={q.fixture}>
                        {q.present} / {q.total}
                      </td>
                    ))}
                </tr>
              ))}
            </tbody>
          </table>
        </article>
        <article>
          <div className="row">
            <h2>Round trip</h2>
            <Save name="retention" />
          </div>
          <p>CycloneDX 1.5 · Syft 1.57.2 · GUAC 1.1.0</p>
          {retention.map((r) => (
            <div className="row key" key={r.stage + r.kind}>
              {r.stage} {r.kind}
              <b>
                {r.preserved} / {r.expected}
              </b>
            </div>
          ))}
        </article>
      </div>
    </>
  );
}
function Simulator({ dark }: { dark: boolean }) {
  const [step, set] = useState(4);
  const ref = useRef<HTMLDivElement>(null);
  const rates = sim.slice(0, 5).map((r) => +r.removed_pct);
  const rows = sim.filter((r) => +r.removed_pct === rates[step]);
  useEffect(() => {
    let cancelled = false;
    const el = ref.current!;
    const plot = import("plotly.js-basic-dist-min");
    plot.then(({ default: P }) => {
      if (cancelled) return;
      const css = getComputedStyle(el),
        ink = css.getPropertyValue("--text"),
        grid = css.getPropertyValue("--line");
      const traces = rows.map((r, i) => {
        const data = sim.filter((d) => d.mode === r.mode);
        return {
          x: rates,
          y: data.map((d) => +d.mean),
          name: r.mode,
          type: "scatter",
          mode: "lines+markers",
          marker: { size: rates.map((_, j) => (j === step ? 14 : 7)) },
          line: { width: 3, color: css.getPropertyValue(i ? "--t" : "--p") },
          hovertemplate:
            "%{x}% removed · %{y:.1f}% complete<extra>%{fullData.name}</extra>",
        };
      });
      P.react(
        el,
        traces,
        {
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          margin: { t: 20, l: 50, r: 20, b: 95 },
          font: { color: ink },
          legend: { orientation: "h", y: -0.25 },
          xaxis: {
            tickvals: rates,
            ticksuffix: "%",
            gridcolor: grid,
            title: { text: "Rows removed" },
          },
          yaxis: { range: [40, 85], ticksuffix: "%", gridcolor: grid },
        },
        { displayModeBar: false, responsive: true },
      );
    });
    return () => {
      cancelled = true;
      plot.then(({ default: P }) => P.purge(el));
    };
  }, [dark, step]);
  return (
    <>
      <div className="layout">
        <article>
          <div className="row">
            <h2>Mean completeness</h2>
            <Save name="simulation" />
          </div>
          <p>
            Each line starts with the same 1,100 synthetic records. Choose a
            deletion rate to compare the two samples.
          </p>
          <div ref={ref} className="plot" />
        </article>
        <article>
          <h2>Remove {rates[step]}% of rows</h2>
          <input
            type="range"
            min="0"
            max="4"
            value={step}
            aria-label="Rows removed"
            aria-valuetext={rates[step] + "%"}
            onChange={(e) => set(+e.target.value)}
          />
          <div className="row">
            {rates.map((r, i) => (
              <button className="link" key={r} onClick={() => set(i)}>
                {r}%
              </button>
            ))}
          </div>
          <p>{rows[0].n} rows retained · 95% bootstrap intervals</p>
          <div aria-live="polite">
            {rows.map((r, i) => (
              <div className="result" key={r.mode}>
                <i className={i ? "PyPI" : "npm"} />
                {r.mode}
                <strong>{pct(+r.mean)}</strong>
                <small>
                  {pct(+r.low)} – {pct(+r.high)}
                </small>
              </div>
            ))}
          </div>
        </article>
      </div>
      <article className="lower">
        <div className="row">
          <h2>Visibility by dependency depth</h2>
          <Save name="depth" />
        </div>
        <p>
          This separate synthetic graph deliberately hides more nodes at greater
          depths. Each node counts once, at its shortest distance from the root.
        </p>
        {read("depth").map((r) => (
          <div key={r.depth} className="key row">
            Depth {r.depth}
            <progress max={r.total} value={r.observed} />
            {r.observed} / {r.total}
          </div>
        ))}
      </article>
    </>
  );
}
function Methods() {
  return (
    <div className="layout">
      <article>
        {[
          [
            "Sample selection",
            "The study uses 50 hand-picked repositories associated with each ecosystem. Established projects dominate the sample. These findings describe the selected repositories only.",
          ],
          [
            "Coverage and age",
            "The denominator includes returned assessments with at least one check. Values from 0 to 10 count as measured. An unavailable result and an absent field both reduce coverage. The 90-day filter uses assessment dates relative to the snapshot.",
          ],
          [
            "Inventory and advisory data",
            "Syft exported two fictional manifests in CycloneDX 1.5. GUAC returned the package identities and directed relationships through GraphQL. OSV schema checks used a separate set of ten fixed IDs.",
          ],
          [
            "Missing rows",
            "The simulator uses five precomputed removal rates, seed 2027 and 2,000 bootstrap resamples. Intervals describe retained rows. They cannot correct the bias caused by selectively removing incomplete records.",
          ],
          [
            "Reproducibility",
            "A second collection returned 92 records. This dashboard uses the first saved snapshot of 94 records so you can reproduce the report.",
          ],
        ].map(([t, p]) => (
          <div key={t}>
            <h2>{t}</h2>
            <p>{p}</p>
          </div>
        ))}
        <a className="link" href={repo + "/blob/main/docs/methodology.md"}>
          Full methodology <ArrowUpRight size={16} />
        </a>
      </article>
      <article>
        <h2>Download data</h2>
        <p>Eight CSV tables and the three-page report.</p>
        {[
          "sample",
          "checks",
          "recent",
          "fields",
          "retention",
          "osv",
          "simulation",
          "depth",
        ].map((name, i) => (
          <a key={name} className="row key" href={name + ".csv"} download>
            {
              [
                "Sample counts",
                "Check coverage",
                "Last 90 days",
                "SBOM fields",
                "Graph retention",
                "OSV validation",
                "Missing rows",
                "Depth",
              ][i]
            }
            <Download size={16} />
          </a>
        ))}
        <a className="link" href="SupplyLens.pdf" download>
          <FileText size={17} /> Research report
        </a>
      </article>
    </div>
  );
}
function App() {
  const [dark, toggle] = useState(localStorage.theme === "dark");
  const current = () =>
    Math.max(
      0,
      pages.findIndex((t) => "#" + t.toLowerCase() === location.hash),
    );
  const [page, go] = useState(current);
  useEffect(() => {
    const sync = () => {
      go(current());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  useEffect(() => {
    localStorage.theme = dark ? "dark" : "light";
    document.documentElement.dataset.theme = localStorage.theme;
  }, [dark]);
  return (
    <>
      <header>
        <div className="wrap row">
          <a href="#overview" className="brand">
            <img src={logo} alt="" />
            SupplyLens
          </a>
          <nav>
            {pages.map((p, i) => (
              <a
                key={p}
                aria-current={i === page ? "page" : undefined}
                href={"#" + p.toLowerCase()}
              >
                {p}
              </a>
            ))}
          </nav>
          <div className="tools">
            <button
              aria-label={dark ? "Light mode" : "Dark mode"}
              onClick={() => toggle(!dark)}
            >
              {dark ? <Sun size={20} /> : <Moon size={20} />}
            </button>
            <a href={repo}>
              GitHub <ArrowUpRight size={16} />
            </a>
          </div>
        </div>
      </header>
      <main className="wrap">
        <section className="intro row">
          <div>
            <h1>
              {
                [
                  "Metadata coverage",
                  "Package inventory",
                  "Missing data simulator",
                  "Methods and data",
                ][page]
              }
            </h1>
            <p>
              {
                [
                  "A cross-ecosystem study of software supply chain data across npm and PyPI.",
                  "Trace the journey from two sample manifests to a GUAC graph.",
                  "See how selective deletion changes the observed mean.",
                  "Explore the study design, limitations and source tables.",
                ][page]
              }
            </p>
          </div>
          <div className="actions">
            <span>
              <CalendarDays size={16} />
              14 Dec 2026
            </span>
            <a className="primary" href="SupplyLens.pdf" download>
              <Download size={17} />
              Download report
            </a>
          </div>
        </section>
        {
          [<Overview />, <Inventory />, <Simulator dark={dark} />, <Methods />][
            page
          ]
        }
        <footer className="row">
          <span>SupplyLens · Ankit Dash</span>
          <a className="link" href={repo}>
            Source code <ArrowUpRight size={15} />
          </a>
        </footer>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

