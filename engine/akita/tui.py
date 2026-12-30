"""AKITA TUI – pełnoekranowy interfejs tekstowy (Textual, MIT). Uruchom: `akita tui`.

Ten sam model co HUB i CLI (akita.board). Szarości, bez kolorów statusu.
Pole poleceń (Ctrl+K):
  <trop>                        podpowiedzi narzędzi (Enter na wierszu = uruchom jako zadanie)
  zadanie <tytuł>               nowe zadanie (etap Rozpoznanie)
  ustalone <id> / toku <id>     przenieś zadanie
  uruchom <id>                  uruchom narzędzie zadania
  ocena <adres>                 dodaj do oceny wstępnej
  zbierz <id> <uzasadnienie>    decyzja oceny wstępnej (odrzuć <id> <uzasadnienie>)
  przypnij <tekst>              przypnij do tablicy
  hipoteza <tekst>              nowa hipoteza
  pytanie <tekst>               dopisz pytanie badawcze
  weryfikuj <sha> <A-F><1-6> [zweryfikowany|odrzucony]
  raport                        wygeneruj raport sprawy
"""
from __future__ import annotations

INSTALL_HINT = "Tryb TUI wymaga biblioteki Textual: python -m pip install \"akita-engine[tui]\" (albo: python -m pip install textual)"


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
    from textual.containers import Horizontal, Vertical
    from textual.widgets import DataTable, Footer, Header, Input, Static, TabbedContent, TabPane

    from .board import COLUMNS, STAGES, Board, suggest
    from .core import AkitaError, Engine

    class AkitaTUI(App):
        TITLE = "AKITA"
        SUB_TITLE = "Advanced Kit for Intelligence & Threat Analysis"
        CSS = """
        Screen { background: #0d0d0d; color: #e5e5e5; overflow: hidden; }
        TabbedContent { height: 1fr; }
        TabPane { height: 1fr; padding: 0; }
        #board { height: 1fr; }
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
            Binding("ctrl+k", "palette", "Polecenie / trop"),
            Binding("r", "refresh", "Odśwież"),
            Binding("1", "tab('tablica')", "Tablica"),
            Binding("2", "tab('ocena')", "Ocena"),
            Binding("3", "tab('weryfikacja')", "Weryfikacja"),
            Binding("4", "tab('dziennik')", "Dziennik"),
            Binding("q", "quit", "Wyjście"),
        ]

        def __init__(self) -> None:
            super().__init__()
            self.eng = Engine()
            self.sugg: list[dict] = []
            self.sugg_value = ""

        # -------------------------------------------------------- układ
        def compose(self) -> ComposeResult:
            yield Header(show_clock=True)
            yield Static(id="stages")
            yield Static(id="warn")
            with TabbedContent(initial="tablica"):
                with TabPane("Tablica", id="tablica"):
                    with Horizontal(id="board"):
                        for c, label in COLUMNS.items():
                            with Vertical(classes="col"):
                                yield Static(f" {label.upper()}", classes="ttl")
                                yield DataTable(id=f"col_{c}", cursor_type="row", zebra_stripes=False)
                        with Vertical(id="side"):
                            yield Static(" PRZYPIĘTE", classes="ttl")
                            yield DataTable(id="pins", cursor_type="row")
                            yield Static(" PLAN I HIPOTEZY", classes="ttl")
                            yield Static(id="plan")
                with TabPane("Podpowiedzi", id="podpowiedzi"):
                    yield DataTable(id="sugg", cursor_type="row")
                with TabPane("Ocena wstępna", id="ocena"):
                    yield DataTable(id="triage", cursor_type="row")
                with TabPane("Weryfikacja", id="weryfikacja"):
                    yield DataTable(id="verify", cursor_type="row")
                with TabPane("Dziennik", id="dziennik"):
                    yield DataTable(id="log", cursor_type="row")
            yield Input(placeholder="Ctrl+K: trop (e-mail, domena, login…) albo polecenie: zadanie / zbierz / przypnij / weryfikuj / raport …", id="cmd")
            yield Static(id="msg")
            yield Footer()

        def on_mount(self) -> None:
            from textual.theme import Theme
            self.register_theme(Theme(name="akita", primary="#bdbdbd", secondary="#8f8f8f", accent="#d4d4d4", foreground="#e5e5e5",
                                      background="#0d0d0d", surface="#171717", panel="#1f1f1f", warning="#d4d4d4", error="#bdbdbd",
                                      success="#f5f5f5", dark=True))
            self.theme = "akita"
            for c in COLUMNS:
                self.query_one(f"#col_{c}", DataTable).add_columns("id", "etap", "zadanie", "narzędzie")
            self.query_one("#pins", DataTable).add_columns("rodzaj", "etykieta")
            self.query_one("#sugg", DataTable).add_columns("nr", "narzędzie", "opis", "typ", "dostępne")
            self.query_one("#triage", DataTable).add_columns("id", "status", "znalezisko", "uzasadnienie")
            self.query_one("#verify", DataTable).add_columns("sha256", "plik", "ocena", "werdykt")
            self.query_one("#log", DataTable).add_columns("nr", "czas", "czynność", "etap", "narzędzie")
            self.action_refresh()
            self.set_interval(5, self.action_refresh)
            self.query_one("#col_todo", DataTable).focus()

        # -------------------------------------------------------- dane
        def board(self) -> Board:
            return Board(self.eng)

        def action_refresh(self) -> None:
            try:
                b = self.board()
                d = b.full()
            except AkitaError as e:
                self.query_one("#stages", Static).update(f"[b]{e}[/b]  – utwórz sprawę: akita case new \"tytuł\"")
                return
            from rich.markup import escape
            st = d["status"]
            self.sub_title = f"Sprawa: {st['title']} ({st['case']})"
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
                    t.add_row(task["id"], names[task["stage"]], task["title"] + (f"  → {task['result']}" if task.get("result") else ""),
                              task.get("tool") or "", key=task["id"])
            pins = self.query_one("#pins", DataTable)
            pins.clear()
            for p in d["pins"]:
                pins.add_row(p["kind"], p["label"], key=p["id"])
            pl = d["plan"]
            lines = [f"{i}. {q}" for i, q in enumerate(pl["pytania"], 1)] or ["(brak pytań badawczych)"]
            lines += [f"[{h['status']}] {h['tekst']}" for h in pl["hipotezy"]]
            from rich.markup import escape
            self.query_one("#plan", Static).update(escape("\n".join(lines)))
            tri = self.query_one("#triage", DataTable)
            tri.clear()
            for x in d["triage"]:
                tri.add_row(x["id"], x["status"], x["label"], x["reason"], key=x["id"])
            ver = self.query_one("#verify", DataTable)
            ver.clear()
            for e in self.eng.list_evidence(b.case):
                c = d["verify"].get(e["sha256"]) or {}
                ver.add_row(e["sha256"][:16], e.get("original_name", ""), (c.get("source", "") + c.get("info", "")) or "—",
                            c.get("verdict", "brak karty"), key=e["sha256"])
            log = self.query_one("#log", DataTable)
            log.clear()
            import json as _j
            for e in reversed(self.eng.log_entries(b.case, 200)):
                try:
                    etap = _j.loads(e["params"]).get("etap", "")
                except ValueError:
                    etap = ""
                log.add_row(str(e["seq"]), e["ts"][:19].replace("T", " "), e["action"], etap, e["tool"])

        # -------------------------------------------------------- akcje
        def action_palette(self) -> None:
            self.query_one("#cmd", Input).focus()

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
                self.say(f"Błąd: {e}")
            self.action_refresh()

        def execute(self, line: str) -> str:
            b = self.board()
            cmd, _, rest = line.partition(" ")
            cmd = cmd.lower()
            if cmd == "zadanie":
                return f"Dodano {b.task_add(rest, 'rozpoznanie')['id']}"
            if cmd in ("ustalone", "toku", "zrobienia"):
                col = {"ustalone": "done", "toku": "doing", "zrobienia": "todo"}[cmd]
                return f"{b.task_update(rest.strip(), column=col)['id']} → {COLUMNS[col]}"
            if cmd == "uruchom":
                return f"Przebieg {b.task_run(rest.strip())['job']}"
            if cmd == "ocena":
                return f"Do oceny: {b.triage_add(rest)['id']}"
            if cmd in ("zbierz", "odrzuć", "odrzuc"):
                iid, _, why = rest.partition(" ")
                return f"{iid} → {b.triage_decide(iid, cmd, why)['status']}"
            if cmd == "przypnij":
                return f"Przypięto {b.pin_add('tekst', rest)['id']}"
            if cmd == "hipoteza":
                b.plan_set(hipoteza=rest)
                return "Dodano hipotezę"
            if cmd == "pytanie":
                b.plan_set(pytania=b.load()["plan"]["pytania"] + [rest])
                return "Dodano pytanie badawcze"
            if cmd == "weryfikuj":
                parts = rest.split()
                grade = parts[1].upper() if len(parts) > 1 else ""
                verdict = parts[2] if len(parts) > 2 else None
                c = b.verify_set(parts[0], grade[:1] or None, grade[1:2] or None, verdict=verdict)
                return f"{c['sha256'][:12]}… ocena {c['source']}{c['info']} – {c['verdict']}"
            if cmd == "raport":
                from .cli_process import build_report
                return f"Raport: {build_report(self.eng, b.case).get('out')}"
            r = suggest(line)
            self.sugg, self.sugg_value = r["tools"], r["value"]
            t = self.query_one("#sugg", DataTable)
            t.clear()
            for i, s in enumerate(self.sugg, 1):
                t.add_row(str(i), s["tool"], s["title"], s["type"], "tak" if s["available"] else "wymaga instalacji", key=str(i))
            self.action_tab("podpowiedzi")
            t.focus()
            return f"Typ: {', '.join(r['types']) or 'nierozpoznany'} – Enter na wierszu uruchamia narzędzie jako zadanie"

        def on_data_table_row_selected(self, ev: DataTable.RowSelected) -> None:
            if ev.data_table.id != "sugg" or not self.sugg:
                return
            s = self.sugg[int(ev.row_key.value) - 1]
            try:
                b = self.board()
                task = b.task_add(f"{s['title'].split(' — ')[0]}: {self.sugg_value}", "rozpoznanie", s["tool"], s["input"])
                job = b.task_run(task["id"])["job"]
                self.say(f"Uruchomiono {s['tool']} (zadanie {task['id']}, przebieg {job})")
            except AkitaError as e:
                self.say(f"Błąd: {e}")
            self.action_tab("tablica")
            self.action_refresh()

        def on_unmount(self) -> None:
            self.eng.close()

    return AkitaTUI()
