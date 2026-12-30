"""AKITA TUI – full-screen text interface (Textual, MIT). Run: `akita tui`.

Same model as the HUB and the CLI (akita.board). Grayscale, no status colours.
Command field (Ctrl+K):
  <lead>                        tool suggestions (Enter on a row = run as a task)
  task <title>                  new task (Reconnaissance stage)
  done <id> / doing <id> / todo <id>   move a task
  run <id>                      run the task's tool
  triage <url>                  add to triage
  collect <id> <reason>         triage decision (reject <id> <reason>)
  pin <text>                    pin to the board
  hypothesis <text>             new hypothesis
  question <text>               add a research question
  verify <sha> <A-F><1-6> [verified|rejected]
  report                        build the case report
"""
from __future__ import annotations

INSTALL_HINT = "The TUI needs the Textual library: python -m pip install \"akita-engine[tui]\" (or: python -m pip install textual)"


def run_tui() -> int:
    try:
        import textual  # noqa: F401
    except ImportError:
        print(INSTALL_HINT)
        return 2
    app = build_app()
    app.run()
    return 0


def build_app():
    from textual.app import App, ComposeResult
    from textual.binding import Binding
    from textual.containers import Horizontal, Vertical, VerticalScroll
    from textual.screen import ModalScreen
    from textual.widgets import DataTable, Footer, Header, Input, Static, TabbedContent, TabPane

    from .board import COLUMNS, STAGES, Board, suggest
    from .core import AkitaError, Engine

    from . import docs as _docs

    HELP_FOR_TAB = {"board": "getting-started/cli-quickstart", "suggestions": "process/recon", "triage": "process/triage",
                    "verification": "process/verification", "log": "process/preservation"}

    class HelpScreen(ModalScreen):
        """F1: documentation page for the current tab; the field opens a topic or searches (DOCUMENTATION_PLAN.md §5)."""
        BINDINGS = [Binding("escape", "app.pop_screen", "Close"), Binding("f1", "app.pop_screen", "Close")]
        CSS = """
        HelpScreen { align: center middle; }
        #helpbox { width: 90%; height: 90%; border: solid #8f8f8f; background: #171717; }
        #helpin { margin: 0 1; }
        """

        def __init__(self, topic: str) -> None:
            super().__init__()
            self.topic = topic

        def compose(self) -> ComposeResult:
            with Vertical(id="helpbox"):
                yield Input(placeholder="topic or search phrase, Enter (Esc closes)", id="helpin")
                with VerticalScroll():
                    yield Static(id="helptext")

        def on_mount(self) -> None:
            self.show(self.topic)

        def show(self, topic: str) -> None:
            box = self.query_one("#helptext", Static)
            try:
                d = _docs.read(topic)
                box.update(_docs.render_text(d["markdown"], 100) + f"\n[{d['path']}]")
            except AkitaError:
                r = _docs.search(topic, 15)
                box.update("\n".join(f"{x['path']}  —  {x['title']}\n    {x['fragment']}\n" for x in r) or "No results.")

        def on_input_submitted(self, ev: Input.Submitted) -> None:
            if ev.value.strip():
                self.show(ev.value.strip())

    class AkitaTUI(App):
        TITLE = "AKITA"
        SUB_TITLE = "Advanced Kit for Intelligence & Threat Analysis"
        CSS = """
        Screen { background: #0d0d0d; color: #e5e5e5; overflow: hidden; }
        TabbedContent { height: 1fr; }
        TabPane { height: 1fr; padding: 0; }
        #columns { height: 1fr; }
        .col DataTable, #side DataTable { height: 1fr; }
        .ttl { height: 1; color: #8f8f8f; text-style: bold; }
        #plan { height: auto; max-height: 12; }
        Header, Footer { background: #171717; color: #d4d4d4; }
        #stages { height: 3; padding: 0 1; background: #171717; border-bottom: solid #2e2e2e; }
        #warn { height: auto; padding: 0 1; color: #bdbdbd; }
        .col { width: 1fr; border: round #474747; height: 1fr; }
        .col:focus-within { border: round #d4d4d4; }
        #side { width: 44; border: round #474747; }
        DataTable { background: #0d0d0d; }
        DataTable > .datatable--header { background: #1f1f1f; color: #8f8f8f; }
        DataTable > .datatable--cursor { background: #3a3a3a; color: #f5f5f5; }
        TabbedContent ContentSwitcher { height: 1fr; }
        Tab.-active { color: #f5f5f5; }
        Input { border: tall #474747; background: #0a0a0a; }
        Input:focus { border: tall #d4d4d4; }
        #msg { height: 1; padding: 0 1; color: #8f8f8f; }
        """
        BINDINGS = [
            Binding("ctrl+k", "palette", "Command / lead"),
            Binding("f1", "help", "Help"),
            Binding("r", "refresh", "Refresh"),
            Binding("1", "tab('board')", "Board"),
            Binding("2", "tab('triage')", "Triage"),
            Binding("3", "tab('verification')", "Verification"),
            Binding("4", "tab('log')", "Log"),
            Binding("q", "quit", "Quit"),
        ]

        def __init__(self) -> None:
            super().__init__()
            self.eng = Engine()
            self.sugg: list[dict] = []
            self.sugg_value = ""

        # -------------------------------------------------------- layout
        def compose(self) -> ComposeResult:
            yield Header(show_clock=True)
            yield Static(id="stages")
            yield Static(id="warn")
            with TabbedContent(initial="board"):
                with TabPane("Board", id="board"):
                    with Horizontal(id="columns"):
                        for c, label in COLUMNS.items():
                            with Vertical(classes="col"):
                                yield Static(f" {label.upper()}", classes="ttl")
                                yield DataTable(id=f"col_{c}", cursor_type="row", zebra_stripes=False)
                        with Vertical(id="side"):
                            yield Static(" PINNED", classes="ttl")
                            yield DataTable(id="pins", cursor_type="row")
                            yield Static(" PLAN AND HYPOTHESES", classes="ttl")
                            yield Static(id="plan")
                with TabPane("Suggestions", id="suggestions"):
                    yield DataTable(id="sugg", cursor_type="row")
                with TabPane("Triage", id="triage"):
                    yield DataTable(id="triage_t", cursor_type="row")
                with TabPane("Verification", id="verification"):
                    yield DataTable(id="verify", cursor_type="row")
                with TabPane("Log", id="log"):
                    yield DataTable(id="log_t", cursor_type="row")
            yield Input(placeholder="Ctrl+K: lead (e-mail, domain, username…) or command: task / collect / pin / verify / report …", id="cmd")
            yield Static(id="msg")
            yield Footer()

        def on_mount(self) -> None:
            from textual.theme import Theme
            self.register_theme(Theme(name="akita", primary="#bdbdbd", secondary="#8f8f8f", accent="#d4d4d4", foreground="#e5e5e5",
                                      background="#0d0d0d", surface="#171717", panel="#1f1f1f", warning="#d4d4d4", error="#bdbdbd",
                                      success="#f5f5f5", dark=True))
            self.theme = "akita"
            for c in COLUMNS:
                self.query_one(f"#col_{c}", DataTable).add_columns("id", "stage", "task", "tool")
            self.query_one("#pins", DataTable).add_columns("kind", "label")
            self.query_one("#sugg", DataTable).add_columns("no.", "tool", "description", "type", "available")
            self.query_one("#triage_t", DataTable).add_columns("id", "status", "item", "justification")
            self.query_one("#verify", DataTable).add_columns("sha256", "file", "grade", "verdict")
            self.query_one("#log_t", DataTable).add_columns("no.", "time", "action", "stage", "tool")
            self.action_refresh()
            self.set_interval(5, self.action_refresh)
            self.query_one("#col_todo", DataTable).focus()

        # -------------------------------------------------------- data
        def board(self) -> Board:
            return Board(self.eng)

        def action_refresh(self) -> None:
            try:
                b = self.board()
                d = b.full()
            except AkitaError as e:
                self.query_one("#stages", Static).update(f"[b]{e}[/b]  – create a case: akita case new \"title\"")
                return
            from rich.markup import escape
            st = d["status"]
            self.sub_title = f"Case: {st['title']} ({st['case']})"
            cells = []
            for i, s in enumerate(st["stages"]):
                txt = f"{i} {s['name']} {s['n']}"
                cells.append(f"[reverse b] {txt} [/]" if s["id"] == st["stage"] else f" {txt} ")
            self.query_one("#stages", Static).update(" │".join(cells))
            self.query_one("#warn", Static).update(escape("\n".join(f"! {w}" for w in st["warnings"])))
            names = dict(STAGES)
            for c in COLUMNS:
                t = self.query_one(f"#col_{c}", DataTable)
                t.clear()
                for task in [x for x in d["tasks"] if x["column"] == c]:
                    t.add_row(task["id"], names.get(task["stage"], task["stage"]), task["title"] + (f"  → {task['result']}" if task.get("result") else ""),
                              task.get("tool") or "", key=task["id"])
            pins = self.query_one("#pins", DataTable)
            pins.clear()
            for p in d["pins"]:
                pins.add_row(p["kind"], p["label"], key=p["id"])
            pl = d["plan"]
            lines = [f"{i}. {q}" for i, q in enumerate(pl["questions"], 1)] or ["(no research questions)"]
            lines += [f"[{h['status']}] {h['text']}" for h in pl["hypotheses"]]
            self.query_one("#plan", Static).update(escape("\n".join(lines)))
            tri = self.query_one("#triage_t", DataTable)
            tri.clear()
            for x in d["triage"]:
                tri.add_row(x["id"], x["status"], x["label"], x["reason"], key=x["id"])
            ver = self.query_one("#verify", DataTable)
            ver.clear()
            for e in self.eng.list_evidence(b.case):
                c = d["verify"].get(e["sha256"]) or {}
                ver.add_row(e["sha256"][:16], e.get("original_name", ""), (c.get("source", "") + c.get("info", "")) or "—",
                            c.get("verdict", "no card"), key=e["sha256"])
            log = self.query_one("#log_t", DataTable)
            log.clear()
            import json as _j
            for e in reversed(self.eng.log_entries(b.case, 200)):
                try:
                    pp = _j.loads(e["params"])
                    stage = pp.get("stage") or pp.get("etap", "")
                except ValueError:
                    stage = ""
                log.add_row(str(e["seq"]), e["ts"][:19].replace("T", " "), e["action"], stage, e["tool"])

        # -------------------------------------------------------- actions
        def action_palette(self) -> None:
            self.query_one("#cmd", Input).focus()

        def action_help(self) -> None:
            tab = self.query_one(TabbedContent).active or "board"
            self.push_screen(HelpScreen(HELP_FOR_TAB.get(tab, "index")))

        def action_tab(self, tab: str) -> None:
            self.query_one(TabbedContent).active = tab

        def say(self, text: str) -> None:
            self.query_one("#msg", Static).update(text)

        def on_input_submitted(self, ev: Input.Submitted) -> None:
            line = ev.value.strip()
            ev.input.value = ""
            if not line:
                return
            try:
                self.say(self.execute(line))
            except (AkitaError, KeyError, ValueError, IndexError) as e:
                self.say(f"Error: {e}")
            self.action_refresh()

        def execute(self, line: str) -> str:
            b = self.board()
            cmd, _, rest = line.partition(" ")
            cmd = cmd.lower()
            if cmd == "task":
                return f"Added {b.task_add(rest, 'recon')['id']}"
            if cmd in ("done", "doing", "todo"):
                return f"{b.task_update(rest.strip(), column=cmd)['id']} → {COLUMNS[cmd]}"
            if cmd == "run":
                return f"Run {b.task_run(rest.strip())['job']}"
            if cmd == "triage":
                return f"Awaiting triage: {b.triage_add(rest)['id']}"
            if cmd in ("collect", "reject"):
                iid, _, why = rest.partition(" ")
                return f"{iid} → {b.triage_decide(iid, cmd, why)['status']}"
            if cmd == "pin":
                return f"Pinned {b.pin_add('text', rest)['id']}"
            if cmd == "hypothesis":
                b.plan_set(hypothesis=rest)
                return "Hypothesis added"
            if cmd == "question":
                b.plan_set(questions=b.load()["plan"]["questions"] + [rest])
                return "Research question added"
            if cmd == "verify":
                parts = rest.split()
                grade = parts[1].upper() if len(parts) > 1 else ""
                verdict = parts[2] if len(parts) > 2 else None
                c = b.verify_set(parts[0], grade[:1] or None, grade[1:2] or None, verdict=verdict)
                return f"{c['sha256'][:12]}… grade {c['source']}{c['info']} – {c['verdict']}"
            if cmd == "report":
                from .cli_process import build_report
                return f"Report: {build_report(self.eng, b.case).get('out')}"
            r = suggest(line)
            self.sugg, self.sugg_value = r["tools"], r["value"]
            t = self.query_one("#sugg", DataTable)
            t.clear()
            for i, s in enumerate(self.sugg, 1):
                t.add_row(str(i), s["tool"], s["title"], s["type"], "yes" if s["available"] else "needs installing", key=str(i))
            self.action_tab("suggestions")
            t.focus()
            return f"Type: {', '.join(r['types']) or 'not recognised'} – Enter on a row runs the tool as a task"

        def on_data_table_row_selected(self, ev: DataTable.RowSelected) -> None:
            if ev.data_table.id != "sugg" or not self.sugg:
                return
            s = self.sugg[int(ev.row_key.value) - 1]
            try:
                b = self.board()
                task = b.task_add(f"{s['title'].split(' — ')[0]}: {self.sugg_value}", "recon", s["tool"], s["input"])
                job = b.task_run(task["id"])["job"]
                self.say(f"Started {s['tool']} (task {task['id']}, run {job})")
            except AkitaError as e:
                self.say(f"Error: {e}")
            self.action_tab("board")
            self.action_refresh()

        def on_unmount(self) -> None:
            self.eng.close()

    return AkitaTUI()
