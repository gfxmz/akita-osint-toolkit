"""`akita shell` — interactive console. Every line is a CLI command without the `akita` prefix."""
from __future__ import annotations

import cmd
import shlex

from . import __version__
from .core import AkitaError, Engine

HELP = """Commands (as in the CLI, without the word 'akita'):
  case new "title" | case use <slug> | case list | case show
  evidence add <file> [--source URL] | evidence list | evidence verify
  log list [-n 50] [--all] | log verify | log export
  note add "text" | note new "title" [--body ...] | note list
  tool list | tool run <tool> <value>
  --json <command>     output as JSON
  exit / quit          leave"""


class Shell(cmd.Cmd):
    intro = f"AKITA {__version__} — console. 'help' lists commands, 'exit' quits."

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
                print("Run this command outside the console.")
                return
            run(build_parser().parse_args(argv), self.eng)
        except SystemExit:
            pass
        except AkitaError as e:
            print(f"akita: {e}")
        except ValueError as e:
            print(f"syntax error: {e}")
        self._prompt()

    def do_help(self, arg):
        print(HELP)

    def do_exit(self, arg):
        return True

    do_quit = do_exit
    do_EOF = do_exit

    def emptyline(self):
        pass
