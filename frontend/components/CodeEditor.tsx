"use client";

import Editor, { loader, type OnMount } from "@monaco-editor/react";
import { useEffect, useRef } from "react";

loader.config({ paths: { vs: "/monaco/vs" } });

export type Mark = { line: number; kind: "assumption" | "divergence"; note?: string };

type Props = {
  value: string;
  onChange: (v: string) => void;
  marks?: Mark[];
  revealLine?: { line: number; n: number } | null; // n changes to re-trigger the same line
  height?: string;
};

type EditorApi = Parameters<OnMount>[0];
type MonacoApi = Parameters<OnMount>[1];

export default function CodeEditor({ value, onChange, marks = [], revealLine, height = "100%" }: Props) {
  const editorRef = useRef<EditorApi | null>(null);
  const monacoRef = useRef<MonacoApi | null>(null);
  const decoRef = useRef<ReturnType<EditorApi["createDecorationsCollection"]> | null>(null);

  const onMount: OnMount = (editor, monaco) => {
    editorRef.current = editor;
    monacoRef.current = monaco;
    monaco.editor.defineTheme("spar-paper", {
      base: "vs",
      inherit: true,
      rules: [
        { token: "comment", foreground: "8c8576", fontStyle: "italic" },
        { token: "keyword", foreground: "17140f", fontStyle: "bold" },
        { token: "number", foreground: "a86b12" },
        { token: "string", foreground: "2f6a3f" },
        { token: "type", foreground: "8a2a17" },
      ],
      colors: {
        "editor.background": "#fbf8f1",
        "editor.foreground": "#17140f",
        "editorLineNumber.foreground": "#b3ab9b",
        "editorLineNumber.activeForeground": "#17140f",
        "editor.lineHighlightBackground": "#f1ece0",
        "editor.selectionBackground": "#e0d8c7",
        "editorCursor.foreground": "#c4351f",
        "editorIndentGuide.background1": "#ebe5d8",
      },
    });
    monaco.editor.setTheme("spar-paper");
    decoRef.current = editor.createDecorationsCollection([]);
    applyMarks();
  };

  const applyMarks = () => {
    const monaco = monacoRef.current;
    const model = editorRef.current?.getModel();
    if (!monaco || !model || !decoRef.current) return;
    const max = model.getLineCount();
    decoRef.current.set(
      marks
        .filter((m) => m.line >= 1 && m.line <= max)
        .map((m) => ({
          range: new monaco.Range(m.line, 1, m.line, 1),
          options: {
            isWholeLine: true,
            className: m.kind === "divergence" ? "mark-divergence" : "mark-assumption",
            linesDecorationsClassName: m.kind === "divergence" ? "glyph-divergence" : "glyph-assumption",
            hoverMessage: m.note ? { value: m.note } : undefined,
          },
        })),
    );
  };

  useEffect(applyMarks, [marks, value]);

  useEffect(() => {
    if (!revealLine || !editorRef.current) return;
    editorRef.current.revealLineInCenter(revealLine.line);
    editorRef.current.setPosition({ lineNumber: revealLine.line, column: 1 });
    editorRef.current.focus();
  }, [revealLine]);

  return (
    <Editor
      height={height}
      language="cpp"
      value={value}
      onChange={(v) => onChange(v ?? "")}
      onMount={onMount}
      loading={<div className="label blink p-4">loading editor...</div>}
      options={{
        fontFamily: "'IBM Plex Mono', Menlo, monospace",
        fontSize: 13,
        lineHeight: 20,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        renderLineHighlight: "line",
        tabSize: 4,
        padding: { top: 10 },
        overviewRulerLanes: 0,
        scrollbar: { verticalScrollbarSize: 8, horizontalScrollbarSize: 8 },
      }}
    />
  );
}
