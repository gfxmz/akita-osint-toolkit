// Typy protokołu silnika AKITA (native messaging com.akita.engine). Źródło prawdy: engine/akita/host.py.

export interface Ping { name: string; version: string; home: string; case: string | null }
export interface Case { slug: string; title: string; created: string; status: string; active?: boolean }
export interface CaseShow extends Case { evidence: number; notes: number; log_entries: number }
export interface Evidence { added: string; sha256: string; size: number; original_name: string; source: string | null }
export interface EvidenceAdd { sha256: string; name: string; case: string; duplicate: boolean; path: string }
export interface Verify { ok: boolean; problems: unknown[]; files?: number; entries?: number; head?: string }
export interface LogEntry {
  seq: number; ts: string; case_slug: string | null; actor: string; action: string; tool: string;
  tool_version: string; params: string; result_sha: string | null; prev: string; hash: string;
}
export interface Note { file: string; rel: string; size: number }
export interface NoteRead { rel: string; text: string }
export interface NoteNew { file: string; rel: string; sha256: string }

export type ParamKind = "value" | "list" | "lines" | "file" | "flag" | "run";
export type Route = "direct" | "proxy" | "tor" | "none";
export interface ToolParam {
  name: string; label?: string; kind?: ParamKind; pattern?: string; required?: boolean;
  default?: string | number; choices?: string[]; ext?: string[]; of?: string[]; max_items?: number;
}
export interface Tool {
  id: string; title: string; group: string; description: string; params: ToolParam[]; available: boolean;
  install: string | null; secrets: string[]; secret_group: string | null; routes: Route[];
  source: { repo: string; commit: string } | null; user: boolean;
}
export type JobStatus = "prepared" | "queued" | "running" | "done" | "failed" | "timeout" | "cancelled" | "cancelling";
export interface JobSummary {
  id: string; tool: string; title: string; case: string; status: JobStatus; created: string;
  ended?: string; exit?: number | null; files?: number; seconds?: number;
}
export interface Job extends JobSummary {
  out: string; stdout?: string; stderr?: string; error?: string; manifest_sha?: string; log_seq?: number;
}
export interface ResultTable { columns: string[]; rows: string[][]; total: number; summary: Record<string, string> }
export interface JobResult { files: { rel: string; size: number; meta: boolean }[]; file: string | null; table: ResultTable | null }
export interface CliExec { code: number; stdout: string; stderr: string }
export interface Stamp { target_sha: string; label: string; tsa: string; gen_time: string | null; tsr_sha: string; crypto_verified: boolean | null; log_seq?: number; seq?: number }
export interface Secret { group: string; name: string }
export interface FileB64 { name: string; data_b64: string }

/** Mapa metod RPC → [parametry, wynik]. Każde wywołanie rpc() jest sprawdzane przez kompilator. */
export interface Api {
  "ping": [Record<string, never>, Ping];
  "case.list": [Record<string, never>, Case[]];
  "case.new": [{ title: string }, Case];
  "case.use": [{ slug: string }, Case];
  "case.show": [Record<string, never>, CaseShow];
  "case.graph": [{ case?: string }, Graph];
  "evidence.list": [Record<string, never>, Evidence[]];
  "evidence.add": [{ name: string; source: string; data_b64: string }, EvidenceAdd];
  "evidence.verify": [Record<string, never>, Verify];
  "log.list": [{ all?: boolean; limit?: number }, LogEntry[]];
  "log.verify": [Record<string, never>, Verify];
  "note.list": [Record<string, never>, Note[]];
  "note.read": [{ rel: string }, NoteRead];
  "note.write": [{ rel: string; text: string }, { file: string; sha256: string }];
  "note.new": [{ title: string; body?: string }, NoteNew];
  "note.journal": [{ text: string; case?: string }, { file: string; sha256: string }];
  "tool.list": [Record<string, never>, Tool[]];
  "tool.start": [{ tool: string; input: Record<string, string | FileB64>; route?: Route; case?: string }, Job];
  "tool.status": [{ job: string; tail?: number }, Job];
  "tool.jobs": [{ limit?: number }, JobSummary[]];
  "tool.cancel": [{ job: string }, Job];
  "tool.install": [{ tool: string }, { tool: string; started: boolean; log: string }];
  "tool.result": [{ job: string; file?: string }, JobResult];
  "stamp.log": [{ tsa?: string }, Stamp];
  "stamp.list": [Record<string, never>, Stamp[]];
  "stamp.verify": [Record<string, never>, (Stamp & { ok: boolean; detail: string })[]];
  "secret.list": [Record<string, never>, Secret[]];
  "secret.set": [{ group: string; name: string; value: string }, Secret & { stored: boolean }];
  "cli.exec": [{ line: string }, CliExec];
  "board.get": [Record<string, never>, Board];
  "board.status": [Record<string, never>, BoardStatus];
  "task.add": [{ title: string; stage?: StageId; tool?: string; input?: Record<string, string>; note?: string; column?: Column }, Task];
  "task.update": [{ id: string; column?: Column; stage?: StageId; title?: string; note?: string; result?: string }, Task];
  "task.delete": [{ id: string }, { deleted: string }];
  "task.run": [{ id: string; route?: Route }, Task];
  "pin.add": [{ kind: PinKind; label: string; ref?: string }, Pin];
  "pin.delete": [{ id: string }, { deleted: string }];
  "plan.set": [{ pytania?: string[]; zakres?: string; ograniczenia?: string; hipoteza?: string }, Plan];
  "plan.hypothesis": [{ id: string; status: Hypothesis["status"] }, Hypothesis];
  "triage.add": [{ ref: string; label?: string; source?: string }, TriageItem];
  "triage.decide": [{ id: string; decision: "zbierz" | "odrzuć"; reason: string }, TriageItem];
  "verify.set": [{ sha: string; source?: string; info?: string; file?: string; content?: string; verdict?: Verdict; note?: string }, VerifyCard & { sha256: string }];
  "suggest": [{ value: string }, Suggest];
  "report.build": [Record<string, never>, { out: string; status: string }];
}
export type Method = keyof Api;

/** Wiadomości strona ↔ tło. */
export interface RpcRequest { type: "rpc"; method: Method; params: unknown; timeoutMs?: number }
export type RpcReply = { ok: true; result: unknown } | { ok: false; error: string };
export interface HostMessage { id: number | null; ok: boolean; result?: unknown; error?: string }

export function isRpcRequest(m: unknown): m is RpcRequest {
  if (typeof m !== "object" || m === null) return false;
  const r = m as Record<string, unknown>;
  return r.type === "rpc" && typeof r.method === "string";
}
export function isHostMessage(m: unknown): m is HostMessage {
  if (typeof m !== "object" || m === null) return false;
  const r = m as Record<string, unknown>;
  return typeof r.ok === "boolean" && (typeof r.id === "number" || r.id === null);
}

/** Katalog modułów (static/catalog.json, generowany przez tools/gen_catalog.py). */
export interface CatalogModule {
  key: string; label: string; name: string; group: string; description: string; folder?: string;
  status: "gotowe" | "częściowo" | "plan" | "poza"; akita: string; km: string;
  open: { tab: string } | { tool: string } | null;
}
export interface Catalog { source: string; groups: { key: string; label: string; hint: string }[]; modules: CatalogModule[] }

/** Graf powiązań sprawy (engine: akita.t.report.case_graph). */
export interface Graph { nodes: { id: string; stopień: number }[]; edges: { od: string; relacja: string; do: string; źródło: string }[] }
/** Katalog serwisów zewnętrznych (static/external.json, z C.A.T. 15_CAT_EXTERNAL). */
export interface ExternalGroup { t: string; d: string; i: string; items: [string, string, string][] }

/** Obserwacja: narzędzie uruchamiane cyklicznie w tle; nowe wiersze → powiadomienie i wpis w dzienniku sprawy. */
export interface Watch {
  id: string; title: string; tool: string; input: Record<string, string>; route?: Route; case: string; minutes: number;
  seen: string[]; created: string; lastRun: string; lastJob?: string; lastError: string; lastNew: number; totalNew: number; running: boolean;
}
export type WatchNew = Pick<Watch, "title" | "tool" | "input" | "route" | "case" | "minutes">;
export interface WatchMsg { type: "watch"; op: "list" | "add" | "remove" | "run"; id?: string; watch?: WatchNew }


// ---------------------------------------------------------------- proces dochodzenia (engine: akita.board)
export type StageId = "plan" | "rozpoznanie" | "ocena" | "zbieranie" | "zabezpieczenie" | "weryfikacja" | "analiza" | "raport";
export type Column = "todo" | "doing" | "done";
export type PinKind = "notatka" | "dowod" | "url" | "osoba" | "konto" | "domena" | "ip" | "miejsce" | "wynik" | "tekst";
export type Verdict = "w toku" | "zweryfikowany" | "odrzucony";
export interface Task { id: string; title: string; stage: StageId; column: Column; tool: string | null; input: Record<string, string>; job: string | null; note: string; result: string; created: string; updated: string }
export interface Pin { id: string; kind: PinKind; label: string; ref: string; created: string }
export interface Hypothesis { id: string; tekst: string; status: "otwarta" | "potwierdzona" | "obalona"; created: string }
export interface Plan { pytania: string[]; zakres: string; ograniczenia: string; hipotezy: Hypothesis[] }
export interface TriageItem { id: string; ref: string; label: string; source: string; status: "do oceny" | "zbierz" | "odrzucone"; reason: string; created: string; decided: string | null }
export interface VerifyCard { source: string; info: string; file: string; content: string; verdict: Verdict; note: string; updated?: string; name?: string }
export interface BoardStatus {
  case: string; title: string; stage: StageId; stages: { id: StageId; name: string; n: number }[];
  columns: Record<Column, number>; jobs: JobSummary[]; warnings: string[]; pins: number; log: LogEntry[];
}
export interface Board {
  plan: Plan; tasks: Task[]; pins: Pin[]; triage: TriageItem[]; verify: Record<string, VerifyCard>;
  status: BoardStatus; stages: { id: StageId; name: string }[]; columns: Record<Column, string>;
  grades: { source: Record<string, string>; info: Record<string, string> };
}
export interface Suggest { value: string; types: string[]; tools: { tool: string; title: string; type: string; input: Record<string, string>; available: boolean; group: string }[] }
