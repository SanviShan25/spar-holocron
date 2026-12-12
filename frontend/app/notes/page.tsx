"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { Empty, ErrorBox, Loading, PageHead } from "@/components/ui";
import { api } from "@/lib/api";
import { useHandle } from "@/lib/handle";
import { timeAgo, useSkillNames } from "@/lib/skills";
import type { Note } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";

export default function NotesPage() {
  return (
    <Suspense>
      <Notes />
    </Suspense>
  );
}

function Notes() {
  const { handle } = useHandle();
  const { skills, name } = useSkillNames();
  const params = useSearchParams();
  const router = useRouter();

  const [q, setQ] = useState("");
  const [skill, setSkill] = useState("");
  const [editing, setEditing] = useState<Note | null>(null);
  const [error, setError] = useState<string | null>(null);
  const drafted = useRef(false);

  const list = useLoad<Note[]>(() => api.notes(handle, skill || undefined, q || undefined), `${handle}|${skill}|${q}`);
  const notes = list.data;
  const load = list.reload;

  // coming from the Arena with ?draft=<problem>: draft a note from the code in the editor
  useEffect(() => {
    const pid = params.get("draft");
    if (!pid || drafted.current) return;
    drafted.current = true;
    const code = window.localStorage.getItem(`spar.code.${pid}`) || "";
    const rt = window.sessionStorage.getItem(`spar.redteam.${pid}`);
    if (!code.trim()) {
      router.replace("/notes");
      return;
    }
    api.draftNote(handle, pid, code, rt ? JSON.parse(rt) : null)
      .then((n) => {
        setEditing(n);
        router.replace("/notes");
      })
      .catch((e) => {
        setError(e.message);
        router.replace("/notes");
      });
  }, [params, handle, router]);

  // the ?draft param stays in the URL until the draft comes back
  const drafting = !!params.get("draft") && !editing && !error;

  const save = async (n: Note) => {
    try {
      await api.saveNote(handle, n);
      setEditing(null);
      load();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <>
      <PageHead kicker="Notes" title="Things you figured out">
        SPAR drafts a note when you beat a problem. You fix it up in your own words. Saved notes come back in
        your revision queue the next day.
      </PageHead>
      <div className="px-8 py-6">
        <ErrorBox error={error || list.error} />
        {drafting && <Loading text="drafting a note from your accepted code" />}
        {editing && <NoteEditor note={editing} onSave={save} onCancel={() => setEditing(null)} skillName={name} />}

        <div className="flex gap-3 mb-5">
          <input className="input flex-1 max-w-[380px]" placeholder="search notes" value={q} onChange={(e) => setQ(e.target.value)} />
          <select className="input" value={skill} onChange={(e) => setSkill(e.target.value)}>
            <option value="">all skills</option>
            {skills.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>

        {!notes && <Loading />}
        {notes && notes.length === 0 && (
          <Empty>No notes{q || skill ? " match that" : " yet. Solve something in the Arena and hit \"Write a note\""}.</Empty>
        )}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-x-10">
          {notes?.map((n) => (
            <article key={n.note_id} className="py-5 border-b border-paper-3">
              <div className="flex items-baseline gap-3">
                <h3 className="text-[17px] font-semibold flex-1">{n.title}</h3>
                {n.draft && <span className="tag tag-red">draft</span>}
                <button className="label link" onClick={() => setEditing(n)}>edit</button>
              </div>
              <div className="text-[12px] text-ink-3 mb-2">
                {n.problem_title ?? n.problem_id} &middot; {timeAgo(n.created_at)} &middot; {n.complexity}
              </div>
              <p className="mb-2">{n.key_observation}</p>
              {n.mistake_fixed && (
                <p className="text-[13px] text-ink-2 mb-2">
                  <span className="text-red">Mistake:</span> {n.mistake_fixed}
                </p>
              )}
              <p className="text-[13px] italic text-ink-2">Ask yourself: {n.revise_question}</p>
              <div className="flex gap-1 mt-2">
                {n.skills.map((s) => (
                  <button key={s} className="tag hover:border-ink" onClick={() => setSkill(s)}>{name(s)}</button>
                ))}
              </div>
            </article>
          ))}
        </div>
      </div>
    </>
  );
}

function NoteEditor({
  note, onSave, onCancel, skillName,
}: { note: Note; onSave: (n: Note) => void; onCancel: () => void; skillName: (s: string) => string }) {
  const [n, setN] = useState(note);
  const field = (k: keyof Note, label: string, rows = 2) => (
    <label className="block mb-3">
      <span className="label block mb-1">{label}</span>
      <textarea
        className="input w-full font-sans text-[14px]"
        rows={rows}
        value={String(n[k] ?? "")}
        onChange={(e) => setN({ ...n, [k]: e.target.value })}
      />
    </label>
  );
  return (
    <div className="box p-5 mb-8 max-w-[760px]">
      <div className="flex items-baseline justify-between mb-3">
        <div className="label">{note.draft ? "draft, edit it so it sounds like you" : "edit note"}</div>
        <div className="text-[12px] text-ink-3">{note.problem_title ?? note.problem_id}</div>
      </div>
      {field("title", "title", 1)}
      {field("key_observation", "key observation", 3)}
      {field("mistake_fixed", "mistake you made (or nearly made)")}
      {field("complexity", "complexity", 1)}
      {field("revise_question", "question to ask future you")}
      <div className="flex gap-1 mb-4">
        {n.skills.map((s) => <span key={s} className="tag">{skillName(s)}</span>)}
      </div>
      <div className="flex gap-2">
        <button className="btn" onClick={() => onSave(n)}>Save note</button>
        <button className="btn btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </div>
  );
}
