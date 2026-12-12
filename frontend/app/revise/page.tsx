"use client";

import Link from "next/link";
import { useState } from "react";
import { Empty, ErrorBox, Loading, PageHead } from "@/components/ui";
import { api } from "@/lib/api";
import { useHandle } from "@/lib/handle";
import type { ReviewItem, Today } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";

// SM-2 grades behind friendlier words
const GRADES = [
  { g: 1, label: "Forgot", hint: "again tomorrow" },
  { g: 3, label: "Hard", hint: "" },
  { g: 4, label: "Got it", hint: "" },
  { g: 5, label: "Easy", hint: "" },
];

export default function RevisePage() {
  const { handle } = useHandle();
  const t = useLoad<Today>(() => api.today(handle), handle);
  const today = t.data;
  const [idx, setIdx] = useState(0);
  const [shown, setShown] = useState(false);
  const [gradeError, setError] = useState<string | null>(null);
  const error = t.error || gradeError;

  const load = () => {
    setIdx(0);
    setShown(false);
    setError(null);
    t.reload();
  };

  const grade = async (g: number, item: ReviewItem) => {
    try {
      await api.review(handle, item.item_id, g);
    } catch (e) {
      setError((e as Error).message);
      return;
    }
    setIdx((i) => i + 1);
    setShown(false);
  };

  const items = today?.items ?? [];
  const item = items[idx];

  return (
    <>
      <PageHead kicker="Revise" title="Today's cards">
        Spaced repetition over your own notes, quiz misses and problems you should solve again. Ten minutes a day.
      </PageHead>
      <div className="px-8 py-6 max-w-[720px]">
        <ErrorBox error={error} onRetry={load} />
        {!today && !error && <Loading />}
        {today && items.length > 0 && (
          <div className="flex gap-[3px] mb-6">
            {items.map((_, k) => (
              <div key={k} className={`flex-1 h-[5px] ${k < idx ? "bg-ink" : k === idx ? "bg-red" : "bg-paper-3"}`} />
            ))}
          </div>
        )}

        {item && (
          <div className="box p-6">
            <div className="flex items-baseline gap-3 mb-3">
              <span className="tag tag-ink">{item.type === "note" ? "note" : item.type === "quiz" ? "quiz miss" : "re-solve"}</span>
              <span className="text-[13px] text-ink-2 truncate">{item.title}</span>
              <span className="num text-[12px] text-ink-3 ml-auto">{idx + 1}/{items.length}</span>
            </div>

            <Card item={item} shown={shown} />

            {!shown ? (
              <button className="btn mt-6" onClick={() => setShown(true)}>
                {item.type === "resolve" ? "I've done it" : "Show answer"}
              </button>
            ) : (
              <div className="mt-6">
                <div className="label mb-2">how did that go?</div>
                <div className="flex gap-2">
                  {GRADES.map((x) => (
                    <button key={x.g} className={`btn ${x.g === 1 ? "btn-ghost" : ""}`} onClick={() => grade(x.g, item)}>
                      {x.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {today && !item && (
          <div>
            <Empty>
              {items.length ? "That's everything due today." : "Nothing due right now."}{" "}
              {today.next_due && <>Next card is due {new Date(today.next_due * 1000).toLocaleDateString(undefined, { weekday: "long" })}.</>}
            </Empty>
            <div className="flex gap-2">
              <Link className="btn" href="/quiz">Take a quiz</Link>
              <Link className="btn btn-ghost" href="/arena">Back to the arena</Link>
            </div>
          </div>
        )}
      </div>
    </>
  );
}

function Card({ item, shown }: { item: ReviewItem; shown: boolean }) {
  if (item.type === "quiz" && item.question) {
    const q = item.question;
    return (
      <div>
        {q.code && <pre className="io text-[13px] max-h-none mb-3">{q.code}</pre>}
        <p className="text-[17px] font-medium mb-3">{q.question}</p>
        <ol className="space-y-1">
          {q.options.map((o, k) => (
            <li key={k} className={`flex gap-3 ${shown && k === q.answer_index ? "text-green font-medium" : ""}`}>
              <span className="num text-ink-3">{"ABCD"[k]}</span>{o}
            </li>
          ))}
        </ol>
        {shown && <p className="text-ink-2 mt-3 text-[13px]">{q.explanation}</p>}
      </div>
    );
  }
  if (item.type === "resolve") {
    return (
      <div>
        <p className="text-[17px] font-medium">{item.prompt}</p>
        <p className="text-[13px] text-ink-2 mt-2">
          Problem {item.ref_id}. You fixed a bug on this one a few days ago. Can you get it right first try now?
        </p>
      </div>
    );
  }
  return (
    <div>
      <p className="text-[18px] font-medium leading-snug">{item.prompt ?? item.title}</p>
      {shown && item.answer && <p className="mt-4 border-l-[3px] border-ink pl-3 text-ink-2">{item.answer}</p>}
    </div>
  );
}
