# Add a custom tool

Register your own command-line program in the Runner, with the same evidence handling as the built-in tools.

## When to use it

You have a script or program that takes parameters and writes results to files or to stdout.

## Prerequisites

The program works from the command line without interaction.

## Steps

1. Create `AKITA_HOME\user_tools.json` (on Windows `%LOCALAPPDATA%\AKITA\user_tools.json`) in the format of `engine/akita/tools.json`:

   ```json
   {
     "tools": {
       "wordcount": {
         "title": "WordCount — words in a text file",
         "group": "Custom",
         "description": "Counts words; an example of a custom tool.",
         "params": [{ "name": "file", "label": "Text file", "kind": "file", "required": true }],
         "argv": ["{python}", "C:\\tools\\wordcount.py", "{file}"],
         "stdout_file": "result.json",
         "network": "none",
         "routes": ["none"],
         "timeout": 60
       }
     }
   }
   ```

2. Parameter kinds:

   | kind | meaning |
   |---|---|
   | `value` | one value, validated by `pattern` or `choices` |
   | `list` | several arguments (comma-separated in the CLI) |
   | `lines` | a list written to a file; the argument receives the file path |
   | `file` | a file copied to `_input`; available as `{name}`, or its folder as `{name.dir}` |
   | `flag` | a boolean |
   | `run` | the id of an earlier run |

3. Placeholders in `argv`: `{python}`, `{venv_python}`, `{venv_bin}`, `{src}`, `{out}` (run folder), `{state}`, `{<param>}`, `{<param>.dir}`. An element `{"if": "param", "args": [...]}` is added only when the parameter is set.

4. Check and run:

   ```
   akita tool list
   akita tool info wordcount
   akita tool run wordcount -p file=C:\case\text.txt
   ```

## Expected result

The tool appears in the CLI and in the HUB Tools tab. Its runs get folders, manifests, evidence and LogVault entries like any other tool. Built-in tools have generated documentation pages; custom tools do not.

## When something fails

- Parameter refused: the value does not match `pattern` (an anchored regular expression).
- Nothing in the result table: write JSON with a `results` list, or CSV/JSONL files into `{out}`.

> **Warning:** the Runner never uses a shell; every value is a separate argument. A custom tool still runs with your user rights. Add only programs you trust, give each parameter a narrow `pattern`, and allow only the `routes` it needs.
