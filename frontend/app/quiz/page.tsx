"use client";

import { useState } from "react";
import { ErrorBox, Loading, PageHead } from "@/components/ui";
import { api } from "@/lib/api";
import { useHandle } from "@/lib/handle";
import { useLoad } from "@/lib/useLoad";

export default function QuizPage() {
  const { handle } = useHandle();
  const quiz = useLoad(() => api.quiz(handle), handle);
  const qs = quiz.data?.questions ?? null;
  const source = quiz.data?.source;
  const error = quiz.error;
  const [i, setI] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const [score, setScore] = useState(0);

  const load = () => {
    setI(0);
    setPicked(null);
    setScore(0);
    quiz.reload();
  };

  const choose = (k: number) => {
    if (picked !== null || !qs) return;
    setPicked(k);
    const ok = k === qs[i].answer_index;
    if (ok) setScore((s) => s + 1);
    api.answerQuiz(handle, qs[i], ok).catch(() => {});
  };

  const done = qs && i >= qs.length;
  const q = qs && !done ? qs[i] : null;

  return (
    <>
      <PageHead kicker="Quiz" title="Five quick ones">
        Built from your bug genome, so the questions are about mistakes you actually make. Anything you get
        wrong goes into tomorrow&apos;s revision.
      </PageHead>
      <div className="px-8 py-6 max-w-[760px]">
        <ErrorBox error={error} onRetry={load} />
        {!qs && !error && <Loading text="picking questions" />}

        {q && qs && (
          <div>
            <div className="flex items-center gap-3 mb-4">
              <span className="num">{i + 1} / {qs.length}</span>
              <div className="flex gap-[3px]">
                {qs.map((_, k) => (
                  <div key={k} className={`w-6 h-[5px] ${k < i ? "bg-ink" : k === i ? "bg-red" : "bg-paper-3"}`} />
                ))}
              </div>
              {source && <span className="label ml-auto">{source === "ai" ? "written for you" : "from the question bank"}</span>}
            </div>

            {q.code && <pre className="io text-[13px] max-h-none mb-4 border-l-[3px] border-l-ink">{q.code}</pre>}
            <p className="text-[18px] font-medium leading-snug mb-4">{q.question}</p>

            <div className="space-y-2">
              {q.options.map((o, k) => {
                const right = picked !== null && k === q.answer_index;
                const wrong = picked === k && k !== q.answer_index;
                return (
                  <button
                    key={k}
                    onClick={() => choose(k)}
                    disabled={picked !== null}
                    className={`w-full text-left flex gap-3 px-4 py-3 border-[1.5px] ${
                      right ? "border-green bg-green-soft" : wrong ? "border-red bg-red-soft" : "border-ink hover:bg-paper-2"
                    } ${picked !== null && !right && !wrong ? "opacity-50" : ""}`}
                  >
                    <span className="num text-ink-3">{"ABCD"[k]}</span>
                    <span>{o}</span>
                  </button>
                );
              })}
            </div>

            {picked !== null && (
              <div className="mt-5">
                <p className="text-ink-2 mb-4">
                  <span className={picked === q.answer_index ? "text-green" : "text-red"}>
                    {picked === q.answer_index ? "Right. " : "Not quite. "}
                  </span>
                  {q.explanation}
                </p>
                <button className="btn" onClick={() => { setI(i + 1); setPicked(null); }}>
                  {i + 1 < qs.length ? "Next" : "Finish"}
                </button>
              </div>
            )}
          </div>
        )}

        {done && qs && (
          <div>
            <div className="num text-[56px] leading-none">{score}/{qs.length}</div>
            <p className="mt-3 mb-6 text-ink-2">
              {score === qs.length
                ? "Clean sweep. The genome will throw harder ones at you next time."
                : `${qs.length - score} went into your revision queue for tomorrow.`}
            </p>
            <button className="btn" onClick={load}>Another round</button>
          </div>
        )}
      </div>
    </>
  );
}
