// Edytor notatek: CodeMirror 6 z Markdown, motyw w odcieniach szarości, [[wikilinki]] wyróżnione.
import { markdown } from "@codemirror/lang-markdown";
import { yamlFrontmatter } from "@codemirror/lang-yaml";
import { HighlightStyle, syntaxHighlighting } from "@codemirror/language";
import { Compartment, EditorState } from "@codemirror/state";
import { Decoration, type DecorationSet, EditorView, MatchDecorator, ViewPlugin, type ViewUpdate, keymap } from "@codemirror/view";
import { tags as t } from "@lezer/highlight";
import { basicSetup } from "codemirror";

const theme = EditorView.theme({
  "&": { height: "100%", backgroundColor: "#0a0a0a", color: "#e5e5e5", fontSize: "14px" },
  ".cm-content": { fontFamily: "ui-monospace, Consolas, monospace", caretColor: "#f5f5f5", padding: "10px 0" },
  ".cm-gutters": { backgroundColor: "#121212", color: "#5c5c5c", border: "none", borderRight: "1px solid #2e2e2e" },
  ".cm-activeLine, .cm-activeLineGutter": { backgroundColor: "#171717" },
  "&.cm-focused .cm-selectionBackground, .cm-selectionBackground, ::selection": { backgroundColor: "#3a3a3a !important" },
  "&.cm-focused": { outline: "1px solid #474747" },
  ".cm-cursor": { borderLeftColor: "#f5f5f5" },
  ".cm-wikilink": { color: "#ffffff", textDecoration: "underline dotted #8f8f8f", cursor: "pointer" },
  ".cm-searchMatch": { backgroundColor: "#474747" },
  ".cm-panels": { backgroundColor: "#171717", color: "#e5e5e5" },
  ".cm-tooltip": { backgroundColor: "#171717", border: "1px solid #474747" },
}, { dark: true });

const hl = HighlightStyle.define([
  { tag: t.heading1, fontWeight: "700", fontSize: "1.3em", color: "#ffffff" },
  { tag: t.heading2, fontWeight: "700", fontSize: "1.15em", color: "#f5f5f5" },
  { tag: [t.heading3, t.heading4, t.heading5, t.heading6], fontWeight: "700", color: "#e5e5e5" },
  { tag: t.strong, fontWeight: "700", color: "#ffffff" },
  { tag: t.emphasis, fontStyle: "italic", color: "#d4d4d4" },
  { tag: [t.link, t.url], color: "#bdbdbd", textDecoration: "underline" },
  { tag: t.monospace, color: "#c8c8c8", backgroundColor: "#1c1c1c" },
  { tag: t.quote, color: "#a3a3a3", fontStyle: "italic" },
  { tag: [t.meta, t.punctuation, t.contentSeparator, t.processingInstruction], color: "#7a7a7a" },
  { tag: t.strikethrough, textDecoration: "line-through", color: "#8f8f8f" },
  { tag: [t.propertyName, t.definition(t.propertyName)], color: "#8f8f8f" },
  { tag: [t.string, t.atom, t.number, t.bool], color: "#bdbdbd" },
]);

const wiki = new MatchDecorator({ regexp: /\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]/g, decoration: (m) => Decoration.mark({ class: "cm-wikilink", attributes: { "data-note": m[1]!.trim() } }) });
const wikiPlugin = ViewPlugin.fromClass(class {
  decorations: DecorationSet;
  constructor(v: EditorView) { this.decorations = wiki.createDeco(v); }
  update(u: ViewUpdate) { this.decorations = wiki.updateDeco(u, this.decorations); }
}, { decorations: (v) => v.decorations });

export interface NoteEditor { get(): string; set(text: string): void; enable(on: boolean): void; focus(): void }

export function createEditor(parent: HTMLElement, opts: { onChange: (text: string) => void; onSave: () => void; onWikiLink: (name: string) => void }): NoteEditor {
  const editable = new Compartment();
  let silent = false;
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc: "",
      extensions: [
        basicSetup, yamlFrontmatter({ content: markdown() }), theme, syntaxHighlighting(hl), wikiPlugin, EditorView.lineWrapping,
        editable.of(EditorView.editable.of(false)),
        keymap.of([{ key: "Mod-s", preventDefault: true, run: () => { opts.onSave(); return true; } }]),
        EditorView.updateListener.of((u) => { if (u.docChanged && !silent) opts.onChange(u.state.doc.toString()); }),
        EditorView.domEventHandlers({
          mousedown: (e) => {
            const n = (e.target as HTMLElement).closest<HTMLElement>(".cm-wikilink")?.dataset.note;
            if (n && (e.ctrlKey || e.metaKey)) { e.preventDefault(); opts.onWikiLink(n); return true; }
            return false;
          },
        }),
      ],
    }),
  });
  return {
    get: () => view.state.doc.toString(),
    set: (text) => { silent = true; view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text }, selection: { anchor: 0 } }); silent = false; },
    enable: (on) => view.dispatch({ effects: editable.reconfigure(EditorView.editable.of(on)) }),
    focus: () => view.focus(),
  };
}
