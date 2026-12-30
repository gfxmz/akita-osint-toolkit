"""`akita shell` — interaktywna konsola. Każda linia to polecenie CLI bez prefiksu `akita`."""
from __future__ import annotations

import cmd
import shlex

from . import __version__
from .core import AkitaError, Engine

HELP = """Polecenia (jak w CLI, bez słowa 'akita'):
  case new "tytuł" | case use <slug> | case list | case show
  evidence add <plik> [--source URL] | evidence list | evidence verify
  log list [-n 50] [--all] | log verify | log export
  note add "tekst" | note new "tytuł" [--body ...] | note list
  tool list | tool run <narzędzie> <wartość>
  --json <polecenie>   wynik w JSON
  exit / quit          wyjście"""


class Shell(cmd.Cmd):
    intro = f"AKITA {__version__} — konsola. 'help' wyświetla polecenia, 'exit' kończy."

    def __init__(self, eng: Engine):
        super().__init__()
        self.eng = eng
        self._prompt()

    def _prompt(self):
        c = self.eng.current_case(required=False)
        self.prompt = f"akita[{c or '-'}]> "

    def default(self, line: str):
        from .cli import build_parser, run
        try:
            argv = shlex.split(line, posix=True)
            if argv and argv[0] == "akita":
                argv = argv[1:]
            if argv and argv[0] in ("shell", "host"):
                print("To polecenie uruchom poza konsolą.")
                return
            run(build_parser().parse_args(argv), self.eng)
        except SystemExit:
            pass
        except AkitaError as e:
            print(f"akita: {e}")
        except ValueError as e:
            print(f"błąd składni: {e}")
        self._prompt()

    def do_help(self, arg):
        print(HELP)

    def do_exit(self, arg):
        return True

    do_quit = do_exit
    do_EOF = do_exit

    def emptyline(self):
        pass
